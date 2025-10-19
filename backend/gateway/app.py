import sys
import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from sqlalchemy import text
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, os.pardir))
if BACKEND_ROOT not in sys.path:
    sys.path.append(BACKEND_ROOT)
from models import db
from datetime import datetime
from flask_socketio import join_room, leave_room, emit
from auth_routes import auth_bp
from driver_routes import driver_bp
from passenger_routes import passenger_bp
from orchestrator.coordinator import handle_ride_request
from gateway.socket_utils import socketio, broadcast_ride_update
from common.auth import hash_password, verify_password, create_jwt, require_auth
app = Flask(__name__)
CORS(app, resources={
    r"/api/*": {
        "origins": ["http://localhost:5173", "http://127.0.0.1:5173"],
        "supports_credentials": True,
        "methods": ["GET", "POST", "OPTIONS"],
        "allow_headers": ["Content-Type", "Authorization"]
    }
})
socketio.init_app(app, cors_allowed_origins="*")
app.register_blueprint(auth_bp, url_prefix="/api/auth")
app.register_blueprint(driver_bp, url_prefix="/api")
app.register_blueprint(passenger_bp, url_prefix="/api/passenger")
# DB
app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql+psycopg2://postgres:123@localhost:5432/taxi_system"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "supersecretkey")
db.init_app(app)
#  Verify DB
with app.app_context():
    try:
        db.session.execute(text("SELECT 1"))
        print("Connected to PostgreSQL successfully!")
        db.create_all()
        print("Tables created successfully (if not already).")
    except Exception as e:
        print("Database connection failed:", e)
# Preflight Passing
@app.before_request
def log_preflight():
    if request.method == "OPTIONS":
        print("🔹 Preflight CORS:", request.path)
        response = jsonify({"status": "ok"})
        response.headers.add("Access-Control-Allow-Origin", request.headers.get("Origin", "*"))
        response.headers.add("Access-Control-Allow-Headers", "Content-Type, Authorization")
        response.headers.add("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        response.headers.add("Access-Control-Allow-Credentials", "true")
        return response, 200
# Ride Request 
@app.route("/request_ride", methods=["POST"])
@require_auth("passenger")
def api_request_ride():
    try:
        data = request.get_json() or {}
        passenger_name = data.get("passenger") or data.get("name")
        pickup = data.get("pickup")
        dropoff = data.get("dropoff")
        if not all([passenger_name, pickup, dropoff]):
            return jsonify({"error": "Missing required fields"}), 400
        print(f"[AI Orchestrator Triggered]")
        print(f"   Passenger: {passenger_name}")
        print(f"   Pickup: {pickup}")
        print(f"   Dropoff: {dropoff}")
        result = handle_ride_request(passenger_name, pickup, dropoff)
        return jsonify(result), 200
    except Exception as e:
        print("Error in /api/request_ride:", e)
        return jsonify({"error": str(e)}), 500
@app.route("/calculate_fare", methods=["POST"])
def api_calculate_fare():
    try:
        data = request.get_json()
        from agents.billing_agent.agent_logic import calculate_fare
        result = calculate_fare(data.get("pickup"), data.get("dropoff"))
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
# WebSocket 
@socketio.on("connect")
def handle_connect():
    print(" A client connected via WebSocket")
    socketio.emit("server_message", {"msg": "Connected to Taxi System WebSocket"})
@socketio.on("disconnect")
def handle_disconnect():
    print("A client disconnected")
#  RIDE ROOM JOIN EVENT 
@socketio.on("join_chat")
def handle_join_chat(data):
    try:
        ride_id = data.get("ride_id")
        user = data.get("user")
        if not ride_id or not user:
            return
        room = f"ride_{ride_id}"
        join_room(room)
        print(f"{user} joined chat room: {room}")
        emit(
            "chat_info",
            {"msg": f"{user} joined the chat."},
            room=room
        )
    except Exception as e:
        print("Error in join_chat:", e)
# CHAT MESSAGE EVENT
@socketio.on("send_message")
def handle_send_message(data):
    try:
        ride_id = data.get("ride_id")
        user = data.get("user")
        text = data.get("text")

        if not all([ride_id, user, text]):
            print("Missing message data.")
            return
        room = f"ride_{ride_id}"
        message = {
            "user": user,
            "text": text,
            "timestamp": datetime.now().strftime("%H:%M"),
        }
        # Broadcast
        emit("receive_message", message, room=room)
        print(f"[{room}] {user}: {text}")
    except Exception as e:
        print("Error sending message:", e)
#Leaving room
@socketio.on("leave_chat")
def handle_leave_chat(data):
    try:
        ride_id = data.get("ride_id")
        user = data.get("user")
        room = f"ride_{ride_id}"
        leave_room(room)
        emit("chat_info", {"msg": f"{user} left the chat."}, room=room)
        print(f"{user} left {room}")
    except Exception as e:
        print("Error leaving chat:", e)







if __name__ == "__main__":
    print("WebSocket server running on http://127.0.0.1:5000")
    socketio.run(app, host="127.0.0.1", port=5000, debug=True)

