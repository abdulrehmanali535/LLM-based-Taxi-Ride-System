import random
import datetime
from common.llm_agent_factory import create_autogen_agent
from models import User  
from sqlalchemy import func
from models import db
DISPATCH_LOGS = []

dispatch_brain = create_autogen_agent(
    name="DispatchAgent",
    system_prompt=(
        "You are an intelligent taxi dispatch system. "
        "You receive a passenger’s pickup and dropoff locations and a list of real drivers from the database. "
        "Your job is to recommend the most suitable drivers (preferably same city) "
        "and then confirm one for dispatch. "
        "Keep responses bit long then short, factual, and helpful."
    ),
)
def log_dispatch(event: str, data: dict):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    DISPATCH_LOGS.append({
        "time": timestamp,
        "event": event,
        "details": data,
    })
def get_dispatch_logs():
    return DISPATCH_LOGS[-25:]
# Available Drivers from Db
def find_available_drivers_in_city(pickup_city: str):
    try:
        print(f" Fetching drivers near {pickup_city}...")
        drivers = (
            User.query
            .filter_by(role="driver", is_available=True)
            .filter(func.lower(User.current_city) == pickup_city.lower())
            .all()
        )
        if not drivers:
            log_dispatch("no_drivers", {"pickup": pickup_city})
            return {"status": "failed", "message": "No available drivers found.", "available_drivers": []}
        #  driver list 
        driver_data = [
            {"id": d.id, "name": d.name, "city": d.current_city, "fare_rate": d.fare_rate}
            for d in drivers
        ]
        # Gemini comment
        ai_comment = dispatch_brain.generate_reply(
            f"Passenger is in {pickup_city}. Available drivers from DB: {driver_data}. "
            "Which of these should be recommended for dispatch and why?"
        )
        log_dispatch("drivers_listed", {"pickup": pickup_city, "drivers": driver_data})
        print(f"Found {len(driver_data)} available drivers near {pickup_city}")
        return {
            "status": "awaiting_selection",
            "available_drivers": driver_data,
            "ai_comment": ai_comment,
        }
    except Exception as e:
        print(" Error in find_available_drivers_in_city:", e)
        return {"status": "error", "message": str(e)}
#  Confirm Driver
def confirm_driver_assignment(driver_id: int, pickup: str, dropoff: str):
    try:
        driver = User.query.filter_by(id=driver_id, role="driver").first()
        if not driver:
            return {"error": "Driver not found in database."}
        if not driver.is_available:
            return {"error": f"Driver {driver.name} is currently busy."}      
        driver.is_available = False
        db.session.commit()      
        ai_msg = dispatch_brain.generate_reply(
            f"Confirm assigning driver {driver.name} for a ride from {pickup} to {dropoff}. "
            "Generate a short confirmation message for the passenger."
        )
        log_dispatch("driver_assigned", {
            "driver_id": driver.id,
            "driver": driver.name,
            "pickup": pickup,
            "dropoff": dropoff,
        })
        print(f" Assigned driver: {driver.name} ({driver.id}) for {pickup} → {dropoff}")
        return {
            "status": "confirmed",
            "driver_id": driver.id,
            "driver_name": driver.name,
            "message": ai_msg,
        }
    except Exception as e:
        db.session.rollback()
        print(" Error in confirm_driver_assignment:", e)
        return {"error": str(e)}