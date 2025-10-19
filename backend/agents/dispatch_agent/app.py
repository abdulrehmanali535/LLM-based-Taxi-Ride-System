import os
import sys
import traceback
from flask import Flask, request, jsonify
from flask_cors import CORS
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_PATH = os.path.abspath(os.path.join(CURRENT_DIR, os.pardir, os.pardir))
if BACKEND_PATH not in sys.path:
    sys.path.append(BACKEND_PATH)
from agents.dispatch_agent.agent_logic import (
    find_available_drivers_in_city,
    confirm_driver_assignment,
    get_dispatch_logs,
)
app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "http://localhost:5173"}})

def safe_json(data, status=200):
    return jsonify(data), status
#Available Drivers
@app.route("/dispatch/find_drivers", methods=["POST"])
def find_drivers():
    try:
        data = request.get_json() or {}
        pickup = data.get("pickup")
        dropoff = data.get("dropoff")
        if not pickup:
            return safe_json({"error": "pickup is required"}, 400)
        print(f"\n [DISPATCH] Passenger requesting ride: {pickup} → {dropoff}")
        result = find_available_drivers_in_city(pickup)
        return safe_json(result)
    except Exception as e:
        traceback.print_exc()
        return safe_json({"error": str(e)}, 500)
# Confirm Driver
@app.route("/dispatch/confirm", methods=["POST"])
def confirm_driver():
    try:
        data = request.get_json() or {}
        driver_id = data.get("driver_id")
        pickup = data.get("pickup")
        dropoff = data.get("dropoff")
        if not all([driver_id, pickup, dropoff]):
            return safe_json({"error": "driver_id, pickup, and dropoff are required"}, 400)
        print(f"\n [DISPATCH] Confirming driver {driver_id} for {pickup} → {dropoff}")
        result = confirm_driver_assignment(driver_id, pickup, dropoff)
        return safe_json(result)
    except Exception as e:
        traceback.print_exc()
        return safe_json({"error": str(e)}, 500)

@app.route("/dispatch/logs", methods=["GET"])
def logs():
    return safe_json(get_dispatch_logs())
@app.route("/", methods=["GET"])
def index():
    return safe_json({"message": "🚦 AI Dispatch Agent is running"})
if __name__ == "__main__":
    app.run(port=5102, debug=True)