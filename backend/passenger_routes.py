import os, traceback
from gateway.socket_utils import broadcast_ride_update
from flask import Blueprint, request, jsonify
from models import db, Ride, User
from common.auth import require_auth
from orchestrator.coordinator import handle_ride_request, calculate_fare_and_details
from datetime import datetime
from flask_cors import cross_origin
from driver_routes import auto_reject_ride_later
passenger_bp = Blueprint("passenger", __name__, url_prefix="/passenger")
# Passenger Requests
@passenger_bp.route("/request_ride", methods=["POST"])
@require_auth("passenger")
def request_ride():
    try:
        data = request.get_json() or {}
        passenger_name = data.get("name") or data.get("passenger")
        pickup = data.get("pickup")
        dropoff = data.get("dropoff")
        if not all([passenger_name, pickup, dropoff]):
            return jsonify({"error": "Missing required fields"}), 400
        #  Call Agent-caller available drivers with DispatchAgent
        result = handle_ride_request(passenger_name, pickup, dropoff)
        if result.get("status") in ("failed", "error"):
            return jsonify(result), 400
        return jsonify(result), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500
#  Calculate Fare for Selected Driver
@passenger_bp.route("/calculate_fare", methods=["POST"])
@cross_origin()
def calculate_fare():
    try:
        data = request.get_json() or {}
        pickup = data.get("pickup")
        dropoff = data.get("dropoff")
        driver_id = data.get("driver_id")
        if not all([pickup, dropoff, driver_id]):
            return jsonify({"status": "error", "message": "Missing required fields"}), 400
        # Find driver and their rate
        driver = User.query.get(driver_id)
        if not driver:
            return jsonify({"status": "error", "message": "Driver not found"}), 404
        driver_rate = float(driver.fare_rate or 120.0)
        # Estimate distance
        from agents.billing_agent.agent_logic import estimate_distance
        distance = estimate_distance(pickup, dropoff)
        # Calculate fare
        company_commission = 100.0
        base_fare = driver_rate * distance
        total_fare = base_fare + company_commission
        print(
            f"Fare Calculation → {pickup} → {dropoff} | "
            f"Distance: {distance:.1f} km | Rate: {driver_rate:.1f} | "
            f"Total: {total_fare:.2f} PKR"
        )
        # Return structure React 
        return jsonify({
            "status": "success",
            "fare_details": {
                "driver_rate": driver_rate,
                "fare_rate": driver_rate,
                "distance_km": round(distance, 1),
                "base_fare": round(base_fare, 2),
                "company_commission": company_commission,
                "total_fare": round(total_fare, 2),
                "currency": "PKR"
            }
        }), 200
    except Exception as e:
        print(" Fare calculation error:", e)
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500
@passenger_bp.route("/confirm_ride", methods=["POST"])
@require_auth("passenger")
def confirm_ride():
    try:
        data = request.get_json() or {}
        passenger_name = data.get("name")
        pickup = data.get("pickup")
        dropoff = data.get("dropoff")
        driver_id = data.get("driver_id")
        fare_details = data.get("fare_details", {})
        if not all([passenger_name, pickup, dropoff, driver_id]):
            return jsonify({"error": "Missing required fields"}), 400
        # Run AI orchestration
        orchestration_result = handle_ride_request(passenger_name, pickup, dropoff)
        # Create the pending ride
        ride = Ride(
            passenger_name=passenger_name,
            pickup=pickup,
            dropoff=dropoff,
            driver_id=driver_id,
            fare=fare_details.get("total_fare", orchestration_result.get("fare", 0)),
            status="pending",
            created_at=datetime.utcnow(),
        )
        db.session.add(ride)
        db.session.commit()
        # Start 10s auto-reject timer
        auto_reject_ride_later(ride.ride_id)
        # Broadcast new ride status to both dashboards
        broadcast_ride_update(ride.ride_id, "pending")
        print(f"New ride {ride.ride_id} created (pending) for {passenger_name}")
        return jsonify({
            "message": "Ride created successfully",
            "ride_id": ride.ride_id,
            "status": "pending",
            "fare": ride.fare,
        }), 200
    except Exception as e:
        print(" Error in confirm_ride:", e)
        db.session.rollback()
        return jsonify({"error": str(e)}), 500
# Passenger Polls for Driver Decision
@passenger_bp.route("/rides/<ride_id>", methods=["GET"])
@require_auth("passenger")
def get_ride_status(ride_id):
    try:
        ride = Ride.query.filter_by(ride_id=ride_id).first() 
        if not ride:
            return jsonify({"error": "Ride not found"}), 404
        return jsonify({
            "ride_id": ride.ride_id,
            "status": ride.status, 
            "driver_id": ride.driver_id,
            "fare": ride.fare,
            "pickup": ride.pickup,
            "dropoff": ride.dropoff
        }), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500
# Passenger marks ride as complete
@passenger_bp.route("/rides/<ride_id>/complete", methods=["POST"])
@require_auth("passenger")
def passenger_complete_ride(ride_id):
    ride = Ride.query.filter_by(ride_id=ride_id).first()
    if not ride:
        return jsonify({"error": "Ride not found"}), 404
    if ride.status in ["completed", "paid"]:
        return jsonify({"error": "Ride already completed"}), 400
    ride.status = "passenger_completed"
    ride.completed_at = datetime.utcnow()
    db.session.commit()
    broadcast_ride_update(ride_id, "passenger_completed")
    print(f" Passenger marked ride {ride_id} complete")
    return jsonify({"message": "Ride marked as complete", "ride_id": ride_id}), 200
# Passenger cancels the ride
@passenger_bp.route("/rides/<ride_id>/cancel", methods=["POST"])
@require_auth("passenger")
def passenger_cancel_ride(ride_id):
    ride = Ride.query.filter_by(ride_id=ride_id).first()
    if not ride:
        return jsonify({"error": "Ride not found"}), 404
    if ride.status in ["completed", "paid"]:
        return jsonify({"error": "Cannot cancel a completed ride"}), 400
    ride.status = "cancelled_by_passenger"
    ride.cancelled_at = datetime.utcnow()
    db.session.commit()
    broadcast_ride_update(ride_id, "cancelled_by_passenger")
    print(f" Passenger cancelled ride {ride_id}")
    return jsonify({"message": "Ride cancelled", "ride_id": ride_id}), 200
