import os
import sys
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_PATH = os.path.abspath(os.path.join(CURRENT_DIR, os.pardir, os.pardir))
if BACKEND_PATH not in sys.path:
    sys.path.append(BACKEND_PATH)
from flask import Flask, request, jsonify
import requests
from flask_cors import CORS
from sqlalchemy import text
from models import db
from auth_routes import auth_bp
# initialize Flask App
app = Flask(__name__)
CORS(app)
# PostgreSQL
app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql+psycopg2://postgres:123@localhost:5432/taxi_system"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SECRET_KEY"] = "supersecretkey"
# Initialize
db.init_app(app)
with app.app_context():
    try:
        db.session.execute(text("SELECT 1"))
        print("Connected to PostgreSQL successfully!")
        db.create_all()
        print("Tables created successfully (if not already).")
    except Exception as e:
        print(f"Database connection failed: {e}")
app.register_blueprint(auth_bp, url_prefix="/auth")
PASSENGER_AGENT_URL = "http://localhost:5100"
DRIVER_AGENT_URL = "http://localhost:5101"
DISPATCH_AGENT_URL = "http://localhost:5102"
BILLING_AGENT_URL = "http://localhost:5103"
@app.route("/")
def home():
    return jsonify({"message": " API Gateway running with PostgreSQL backend"})
# Fare calculation
@app.route("/api/calculate_fare", methods=["POST"])
def api_calculate_fare():
    try:
        payload = request.get_json()
        resp = requests.post(f"{BILLING_AGENT_URL}/billing/calculate_fare", json=payload, timeout=10)
        return jsonify(resp.json()), resp.status_code
    except Exception as e:
        return jsonify({"error": str(e)}), 500
#Main ride request route
@app.route("/api/request_ride", methods=["POST"])
def request_ride():
    try:
        payload = request.get_json() or {}
        print(" Ride request received at API Gateway:", payload)
        name = payload.get("name")
        pickup = payload.get("pickup")
        dropoff = payload.get("dropoff")
        if not all([name, pickup, dropoff]):
            return jsonify({"error": "missing required fields"}), 400
        #Get available drivers
        dispatch_resp = requests.get(f"{DISPATCH_AGENT_URL}/drivers/available", timeout=10)
        drivers = dispatch_resp.json()
        if not drivers:
            return jsonify({"error": "no drivers available"}), 404
        # Pick first available driver
        driver = next((d for d in drivers if d.get("available")), None)
        if not driver:
            return jsonify({"error": "no available driver"}), 404
        # Calculate fare from Billing Agent
        billing_resp = requests.post(
            f"{BILLING_AGENT_URL}/billing/calculate_fare",
            json={"pickup": pickup, "dropoff": dropoff},
            timeout=10
        )
        fare_data = billing_resp.json()
        ride = {
            "ride_id": os.urandom(8).hex(),
            "passenger": name,
            "pickup": pickup,
            "dropoff": dropoff,
            "driver": driver,
            "fare": fare_data.get("fare"),
            "distance_km": fare_data.get("distance_km"),
            "status": "ride confirmed"
        }
        print("Ride created successfully!")
        return jsonify(ride), 200
    except Exception as e:
        print("Error in /api/request_ride:", str(e))
        return jsonify({"error": str(e)}), 500
if __name__ == "__main__":
    app.run(port=5103, debug=True)
