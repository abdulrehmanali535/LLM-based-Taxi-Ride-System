from models import db, User
import traceback, time, random
from sqlalchemy.exc import OperationalError
#Safe commit helper (prevents "database is locked")
def safe_commit(max_retries=5, wait=1.0):
    for attempt in range(max_retries):
        try:
            db.session.commit()
            return True
        except OperationalError as e:
            db.session.rollback()
            if "locked" in str(e).lower():
                print(f" SQLite locked, retrying {attempt + 1}/{max_retries}...")
                time.sleep(wait)
                continue
            print("DB commit failed:", e)
            traceback.print_exc()
            return False
        except Exception as e:
            db.session.rollback()
            print("Unexpected DB error:", e)
            traceback.print_exc()
            return False
    print("Failed to commit after retries.")
    return False
# Driver data operations
def get_driver_by_id(driver_id: int):
    # This correctly compares an integer ID with the integer users.id column
    return User.query.filter_by(id=driver_id, role="driver").first()
def get_driver_by_code(driver_code):
    return User.query.filter_by(driver_code=driver_code, role="driver").first()
def list_available_drivers():
    try:
        drivers = User.query.filter_by(role="driver", is_available=True).all()
        return [d.to_dict() for d in drivers]
    except Exception as e:
        print("Error listing drivers:", e)
        return []
def set_availability(driver_code, available=True):
    driver = get_driver_by_code(driver_code)
    if not driver:
        return False
    driver.is_available = available
    db.session.add(driver)
    return safe_commit()
def update_location(driver_code, city):
    driver = get_driver_by_code(driver_code)
    if not driver:
        return False
    driver.current_city = city
    db.session.add(driver)
    return safe_commit()
def update_fare_rate(driver_code, rate):
    driver = get_driver_by_code(driver_code)
    if not driver:
        return False
    driver.fare_rate = rate
    db.session.add(driver)
    return safe_commit()
# driver_by_id for the integer ID passed by the orchestrator
def add_earnings(driver_id: int, fare):
    # driver_id integer ID
    driver = get_driver_by_id(driver_id) 
    if not driver:
        return False
    driver.total_earnings = (driver.total_earnings or 0) + fare
    db.session.add(driver)
    return safe_commit()
# Update signature to match orchestrator
def assign_ride(driver_id: int, ride):
    print(f"Assigned ride to driver ID {driver_id}: {ride}")
    return True
def cancel_ride(driver_code, ride_id):
    print(f" Ride {ride_id} canceled for {driver_code}")
    return True
def get_active_rides():
    return []
def driver_decide_accept(driver_id: int, ride_info: dict):
    """
     Simulate AI decision to accept/reject ride based on driver profile and fare.
    """
    driver = get_driver_by_id(driver_id)    
    if not driver:
        return {"decision": "REJECT", "reason": "Driver not found in system."}
    total_fare = ride_info.get("total_fare", 0)
    driver_rate = driver.fare_rate if driver.fare_rate is not None else 20.0    
    print(f"Simulating AI decision for Driver {driver.name} (Rate: {driver_rate}) on ride: {total_fare} PKR")   
    # #Dynamic Simulation Logic: 
    # if total_fare < (driver_rate * 50):
    #     print(f"Driver {driver.name} rejected: Fare {total_fare} too low.")
    #     return {"decision": "REJECT", "reason": "The calculated fare is insufficient for the distance/time required."}
    # # 20% random chance of rejection
    # if random.random() < 0.2: 
    #     print(f"Driver {driver.name} rejected: Randomly unavailable.")
    #     return {"decision": "REJECT", "reason": "Driver is currently handling a high-priority task and cannot accept this ride."}
    # # Default to ACCEPT
    # print(f" Driver {driver.name} accepted the ride. Great fare!")
    # return {"decision": "ACCEPT", "reason": f"Excellent fare ({total_fare} PKR) relative to driver's rate of {driver_rate}. Request accepted."}