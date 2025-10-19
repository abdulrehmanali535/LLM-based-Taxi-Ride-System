from flask import Blueprint, request, jsonify
from models import db, User, Ride
from common.auth import require_auth
from datetime import datetime
import threading, time, traceback
from gateway.socket_utils import broadcast_ride_update
driver_bp = Blueprint("driver", __name__, url_prefix="/driver")
# Get Driver Profile
@driver_bp.route("/<int:driver_id>", methods=["GET"])
@require_auth("driver")
def get_driver(driver_id):
    """Return driver profile details."""
    driver = User.query.get(driver_id)
    if not driver:
        return jsonify({"error": f"No user found with id={driver_id}"}), 404
    if driver.role != "driver":
        return jsonify({"error": "This user is not a driver"}), 404

    return jsonify(driver.to_dict()), 200
@driver_bp.route("/<int:driver_id>/name", methods=["POST"])
@require_auth("driver")
def update_driver_name(driver_id):
    data = request.get_json() or {}
    new_name = (data.get("name") or "").strip()
    if not new_name:
        return jsonify({"error": "name is required"}), 400

    driver = User.query.get(driver_id)
    if not driver or driver.role != "driver":
        return jsonify({"error": "Driver not found"}), 404

    driver.name = new_name
    db.session.commit()
    return jsonify({"message": f"Driver name updated to {new_name}", "name": new_name}), 200
# Set Driver Availability
@driver_bp.route("/<int:driver_id>/availability", methods=["POST"])
@require_auth("driver")
def set_availability(driver_id):
    data = request.get_json() or {}
    available = bool(data.get("available", False))
    driver = User.query.get(driver_id)
    if not driver or driver.role != "driver":
        return jsonify({"error": "Driver not found"}), 404
    driver.is_available = available
    db.session.commit()
    return jsonify({"message": f"Driver availability set to {available}"}), 200
# Update Fare Rate per KM
@driver_bp.route("/<int:driver_id>/fare", methods=["POST"])
@require_auth("driver")
def update_fare_rate(driver_id):
    data = request.get_json() or {}
    fare_rate = data.get("fare_rate")
    if fare_rate is None:
        return jsonify({"error": "fare_rate is required"}), 400
    driver = User.query.get(driver_id)
    if not driver or driver.role != "driver":
        return jsonify({"error": "Driver not found"}), 404
    driver.fare_rate = float(fare_rate)
    db.session.commit()
    return jsonify({"message": f"Fare rate updated to {fare_rate} PKR/km"}), 200
# Update Driver Location
@driver_bp.route("/<int:driver_id>/location", methods=["POST"])
@require_auth("driver")
def update_location(driver_id):
    data = request.get_json() or {}
    city = data.get("city")
    if not city:
        return jsonify({"error": "city is required"}), 400
    driver = User.query.get(driver_id)
    if not driver or driver.role != "driver":
        return jsonify({"error": "Driver not found"}), 404
    driver.current_city = city
    db.session.commit()
    return jsonify({"message": f"Driver location updated to {city}"}), 200
#  Get Active / Pending Rides for Driver
@driver_bp.route("/<int:driver_id>/rides", methods=["GET"])
@require_auth("driver")
def get_driver_rides(driver_id):
    rides = (
        Ride.query.filter_by(driver_id=driver_id)
        .filter(Ride.status.in_(["pending", "active", "confirmed", "in_progress", "passenger_completed"]))
        .order_by(Ride.created_at.desc())
        .all()
    )
    return jsonify([
        {
            "ride_id": r.ride_id,
            "pickup": r.pickup,
            "dropoff": r.dropoff,
            "fare": r.fare,
            "status": r.status,
            "passenger_name": r.passenger_name,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rides
    ]), 200
#  Auto Reject Timer (10s)
def auto_reject_ride_later(ride_id, delay=10):
    """Auto reject a pending ride after 10 seconds if not accepted."""
    def reject_later():
        time.sleep(delay)
        ride = Ride.query.get(ride_id)
        if ride and ride.status == "pending":
            ride.status = "rejected"
            db.session.commit()
            broadcast_ride_update(ride_id, "rejected")
            print(f" Ride {ride_id} auto-rejected (driver didn’t respond).")
    threading.Thread(target=reject_later, daemon=True).start()
# Accept Ride
@driver_bp.route("/<int:driver_id>/rides/<ride_id>/accept", methods=["POST"])
@require_auth("driver")
def accept_ride(driver_id, ride_id):
    ride = Ride.query.filter_by(ride_id=ride_id, driver_id=driver_id).first()
    if not ride:
        return jsonify({"error": "Ride not found"}), 404
    ride.status = "active"
    db.session.commit()
    broadcast_ride_update(ride_id, "active")
    print(f" Ride {ride_id} accepted by driver {driver_id}")
    return jsonify({"message": "Ride accepted", "ride_id": ride_id}), 200
#Reject Ride
@driver_bp.route("/<int:driver_id>/rides/<ride_id>/reject", methods=["POST"])
@require_auth("driver")
def reject_ride(driver_id, ride_id):
    ride = Ride.query.filter_by(ride_id=ride_id, driver_id=driver_id).first()
    if not ride:
        return jsonify({"error": "Ride not found"}), 404
    ride.status = "rejected"
    db.session.commit()
    broadcast_ride_update(ride_id, "rejected")
    print(f" Ride {ride_id} rejected by driver {driver_id}")
    return jsonify({"message": "Ride rejected", "ride_id": ride_id}), 200
# Complete Ride
@driver_bp.route("/<int:driver_id>/rides/<ride_id>/complete", methods=["POST"])
@require_auth("driver")
def complete_ride(driver_id, ride_id):
    ride = Ride.query.filter_by(ride_id=ride_id, driver_id=driver_id).first()
    if not ride:
        return jsonify({"error": "Ride not found"}), 404
    if ride.status != "passenger_completed":
        return jsonify({"error": "Passenger has not completed ride yet"}), 400
    ride.status = "completed"
    db.session.commit()
    from gateway.socket_utils import broadcast_ride_update
    broadcast_ride_update(ride_id, "completed")
    return jsonify({"message": "Ride completed successfully", "ride_id": ride_id})
# Mark as Paid (after billing)
@driver_bp.route("/<int:driver_id>/rides/<ride_id>/paid", methods=["POST"])
@require_auth("driver")
def mark_ride_paid(driver_id, ride_id):
    try:
        # Find ride by ride_id string
        ride = Ride.query.filter_by(ride_id=ride_id, driver_id=driver_id).first()
        if not ride:
            return jsonify({"error": "Ride not found"}), 404
        if ride.status != "completed":
            return jsonify({"error": "Ride not eligible for payment"}), 400
        #  Get driver record
        driver = User.query.get(driver_id)
        if not driver:
            return jsonify({"error": "Driver not found"}), 404
        #  Add fare to driver's earnings
        driver.total_earnings = (driver.total_earnings or 0) + (ride.fare or 0)
        ride.status = "paid"
        db.session.commit()
        broadcast_ride_update(ride_id, "paid")
        return jsonify({
            "message": f"Fare {ride.fare} added to driver {driver.name}",
            "fare": ride.fare,
            "new_balance": driver.total_earnings
        }), 200
    except Exception as e:
        db.session.rollback()
        print(" Error in mark_ride_paid:", e)
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500
# Cancel Ride by Driver
@driver_bp.route("/<int:driver_id>/rides/<ride_id>/cancel", methods=["POST"])
@require_auth("driver")
def cancel_ride(driver_id, ride_id):
    ride = Ride.query.filter_by(ride_id=ride_id, driver_id=driver_id).first()
    if not ride:
        return jsonify({"error": "Ride not found"}), 404
    if ride.status not in ["pending", "active", "confirmed"]:
        return jsonify({"error": f"Cannot cancel ride with status {ride.status}"}), 400
    ride.status = "cancelled_by_driver"
    ride.cancelled_at = datetime.utcnow()
    driver = User.query.get(driver_id)
    if driver:
        driver.is_available = True
    db.session.commit()
    broadcast_ride_update(ride_id, "cancelled_by_driver")
    print(f" Driver {driver_id} cancelled ride {ride_id}")
    return jsonify({"message": "Ride cancelled by driver", "ride_id": ride_id}), 200