import sys, os
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_PATH = os.path.abspath(os.path.join(CURRENT_DIR, os.pardir, os.pardir))
if BACKEND_PATH not in sys.path:
    sys.path.append(BACKEND_PATH)
from flask import Flask, jsonify, request
from flask_cors import CORS
from common.auth import require_auth
from models import db, User
import os
import uuid
import traceback
import time
from agent_logic import (
    list_available_drivers,
    driver_decide_accept,
    set_availability,
    update_location,
    update_fare_rate,
    add_earnings,
    assign_ride,
    cancel_ride,
    get_active_rides,
    get_driver_by_code,
)
app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "http://localhost:5173"}})
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
DB_PATH = os.path.join(BASE_DIR, "instance", "database.db")
app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql+psycopg2://postgres:123@localhost:5432/taxi_system"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db.init_app(app)
ACTIVE_RIDES = {}
# Safe DB commit with retry
def safe_commit(max_retries=3, wait=1.0):
    for i in range(max_retries):
        try:
            db.session.commit()
            return True
        except Exception as e:
            db.session.rollback()
            if "database is locked" in str(e).lower():
                print(f"⚠️ DB locked, retrying {i+1}/{max_retries}...")
                time.sleep(wait)
                continue
            print(" Commit failed:", e)
            traceback.print_exc()
            return False
    print(" Failed to commit after retries.")
    return False
def safe_response(data, code=200):
    return jsonify(data), code
@app.route("/drivers/available", methods=["GET"])
def available_drivers():
    #Return list of currently available drivers
    return safe_response(list_available_drivers())
@app.route("/drivers/<driver_code>/assign", methods=["POST"])
def assign_driver(driver_code):
    #Assign a ride request to a driver
    ride = request.get_json() or {}
    print(f" Assigning ride to {driver_code}: {ride}")
    decision = driver_decide_accept(driver_code, ride)
    print(f" Gemini decision for {driver_code}: {decision}")
    ride_id = ride.get("ride_id", str(uuid.uuid4()))
    ACTIVE_RIDES[driver_code] = {
        "ride_id": ride_id,
        "driver_code": driver_code,
        "ride": ride,
        "decision": decision.get("decision", "PENDING"),
    }
    if decision["decision"] == "REJECT":
        set_availability(driver_code, True)
        return safe_response({"status": "rejected", "driver_id": driver_code})
    assign_ride(driver_code, ride)
    return safe_response({"status": "accepted", "driver_id": driver_code, "ride_id": ride_id})
@app.route("/drivers/<driver_code>/decision", methods=["POST"])
@require_auth("driver")
def manual_decision(driver_code):
    #Manual decision override from dashboard
    data = request.get_json() or {}
    decision = data.get("decision", "REJECT").upper()
    driver = get_driver_by_code(driver_code)
    if not driver:
        return safe_response({"error": "driver_not_found"}, 404)
    if decision == "ACCEPT":
        assign_ride(driver_code, ACTIVE_RIDES.get(driver_code, {}))
        return safe_response({"status": "accepted"})
    cancel_ride(driver_code, ACTIVE_RIDES.get(driver_code, {}).get("ride_id"))
    return safe_response({"status": "rejected"})
@app.route("/drivers/<driver_code>/availability", methods=["POST"])
@require_auth("driver")
def change_availability(driver_code):
    #Toggle driver availability
    data = request.get_json() or {}
    available = data.get("available", True)
    if not set_availability(driver_code, available):
        return safe_response({"error": "driver_not_found"}, 404)
    safe_commit()
    return safe_response({
        "driver_code": driver_code,
        "available": available,
        "message": "Availability updated successfully."
    })
@app.route("/drivers/<driver_code>/location", methods=["POST"])
@require_auth("driver")
def update_driver_city(driver_code):
    """Update driver’s current city."""
    data = request.get_json() or {}
    city = data.get("city")
    if not city:
        return safe_response({"error": "city_required"}, 400)
    if not update_location(driver_code, city):
        return safe_response({"error": "driver_not_found"}, 404)
    safe_commit()
    return safe_response({"message": f"Driver location updated to {city}"})
@app.route("/drivers/<driver_code>/fare", methods=["POST"])
@require_auth("driver")
def update_driver_fare(driver_code):
    """Update fare per km."""
    data = request.get_json() or {}
    new_rate = data.get("fare_rate")
    if new_rate is None:
        return safe_response({"error": "fare_rate_required"}, 400)
    if not update_fare_rate(driver_code, float(new_rate)):
        return safe_response({"error": "driver_not_found"}, 404)
    safe_commit()
    return safe_response({"message": f"Fare rate updated to {new_rate} PKR/km"})
@app.route("/drivers/<driver_code>/earnings", methods=["POST"])
def add_driver_earnings(driver_code):
    """Add ride earnings to driver account."""
    data = request.get_json() or {}
    fare = data.get("fare", 0.0)
    if not add_earnings(driver_code, float(fare)):
        return safe_response({"error": "driver_not_found"}, 404)
    safe_commit()
    return safe_response({"message": f"Added {fare} PKR to total earnings"})
@app.route("/drivers/<driver_code>", methods=["GET"])
@require_auth("driver")
def get_driver_info(driver_code):
    """Return driver’s full profile."""
    driver = get_driver_by_code(driver_code)
    if not driver:
        return safe_response({"error": "driver_not_found"}, 404)
    return safe_response(driver.to_dict())
@app.route("/drivers/active", methods=["GET"])
@require_auth("driver")
def list_active_rides():
    """List active rides (for debugging / UI)."""
    return safe_response(get_active_rides())
@app.route("/", methods=["GET"])
def index():
    return safe_response({"message": "🚖 Driver Agent (DB + Safe Commit)"})
# Initialize DB and Run
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    print(f" Using database: {DB_PATH}")
    app.run(port=5101, debug=True)