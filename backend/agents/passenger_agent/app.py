import sys, os
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_PATH = os.path.abspath(os.path.join(CURRENT_DIR, os.pardir, os.pardir))
if BACKEND_PATH not in sys.path:
    sys.path.append(BACKEND_PATH)
from flask import Flask, jsonify, request
from flask_cors import CORS
from common.auth import require_auth
import requests

app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "http://localhost:5173"}}, supports_credentials=True)
DISPATCH_SERVICE = "http://localhost:5102"
BILLING_SERVICE = "http://localhost:5103"
RIDES = {}
@app.after_request
def after_request(response):
    response.headers.add("Access-Control-Allow-Origin", "http://localhost:5173")
    response.headers.add("Access-Control-Allow-Headers", "Content-Type,Authorization")
    response.headers.add("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")
    return response
@app.route("/passenger/request_ride", methods=["POST", "OPTIONS"])
def request_ride():
    data = request.get_json() or {}
    print("Passenger Agent received:", data)
    passenger_name = data.get("name")
    pickup = data.get("pickup")
    dropoff = data.get("dropoff")
    if not (pickup and dropoff):
        print("Missing pickup/dropoff!")
        return jsonify({"error": "pickup_and_dropoff_required"}), 400
    return jsonify({
        "status": "ok",
        "passenger": passenger_name,
        "pickup": pickup,
        "dropoff": dropoff
    })
# Get Ride Status 
@app.route("/passenger/ride_status/<ride_id>", methods=["GET"])
@require_auth("passenger")
def ride_status(ride_id):
    """Check the status of an active or past ride."""
    ride = RIDES.get(ride_id)
    if not ride:
        return jsonify({"error": "ride_not_found"}), 404
    return jsonify({"status": "success", "ride": ride}), 200
#  Cancel Ride 
@app.route("/passenger/cancel_ride/<ride_id>", methods=["POST"])
@require_auth("passenger")
def cancel_ride(ride_id):
    """Passenger cancels their current ride."""
    if ride_id not in RIDES:
        return jsonify({"error": "ride_not_found"}), 404
    RIDES[ride_id]["status"] = "cancelled"
    print(f" Ride cancelled: {ride_id}")
    return jsonify({"status": "cancelled", "ride_id": ride_id}), 200

@app.route("/", methods=["GET"])
def index():
    return jsonify({"message": "Passenger Agent Active "}), 200
if __name__ == "__main__":
    app.run(port=5100, debug=True)
