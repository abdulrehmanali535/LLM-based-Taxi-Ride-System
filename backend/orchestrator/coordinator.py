import traceback
from datetime import datetime
from agents.passenger_agent.agent_logic import summarize_request
from agents.driver_agent.agent_logic import driver_decide_accept, assign_ride, add_earnings
from agents.billing_agent.agent_logic import calculate_fare
from agents.dispatch_agent.agent_logic import (
    find_available_drivers_in_city,
    confirm_driver_assignment,
)
# List Available Drivers
def handle_ride_request(passenger_name: str, pickup: str, dropoff: str) -> dict:
    try:
        print(f"\n[ORCHESTRATOR] New ride request: {passenger_name} ({pickup} → {dropoff})")
        dispatch_result = find_available_drivers_in_city(pickup)
        if not dispatch_result or "error" in dispatch_result:
            print(" Dispatch returned an error:", dispatch_result)
            return {
                "status": "failed",
                "message": "No available drivers at the moment.",
                "available_drivers": [],
            }
        available_drivers = dispatch_result.get("available_drivers", [])
        ai_comment = dispatch_result.get("ai_comment", "AI Dispatch reasoning complete.")
        print(f"{len(available_drivers)} drivers found near {pickup}")
        print(f"AI Comment: {ai_comment[:150]}...")
        return {
            "status": "awaiting_selection",
            "message": f"{len(available_drivers)} drivers available near {pickup}.",
            "available_drivers": available_drivers,
            "ai_comment": ai_comment,
        }
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": str(e)}
def calculate_fare_and_details(passenger_name: str, pickup: str, dropoff: str, driver_id: int) -> dict:
    try:
        print(f"\n [ORCHESTRATOR] STEP 1: Calculating fare for driver {driver_id}...")
        assign_result = confirm_driver_assignment(driver_id, pickup, dropoff)
        if "error" in assign_result:
            print(" Dispatch assignment failed:", assign_result)
            return {"status": "failed", "message": assign_result["error"]}
        driver_name = assign_result.get("driver_name", "Unknown")
        billing_info = calculate_fare(pickup, dropoff)
        if not isinstance(billing_info, dict):
            return {"status": "failed", "message": "Invalid response from Billing Agent"}
        if "error" in billing_info or billing_info.get("status") in ("failed", "error", "rejected"):
            return {"status": "failed", "message": billing_info.get("error", "Billing Agent failed.")}
        total_fare = billing_info.get("total_fare")
        distance_km = billing_info.get("distance_km")
        if not isinstance(distance_km, (int, float)) or distance_km <= 0:
            from common.llm_agent_factory import create_llm_agent
            import re, random
            llm = create_llm_agent("fare_estimator")
            prompt = f"Estimate distance in kilometers between '{pickup}' and '{dropoff}' in Pakistan. Return only number (e.g. 245.3)"
            llm_response = llm.run(prompt)
            match = re.search(r"(\d+(\.\d+)?)", llm_response or "")
            distance_km = float(match.group(1)) if match else random.uniform(3, 30)
            print(f"LLM-estimated distance: {distance_km:.2f} km")
        if not isinstance(total_fare, (int, float)) or total_fare <= 0:
            fare_rate = 120  
            total_fare = round(distance_km * fare_rate, 2)
            print(f"Recalculated fallback fare: {total_fare} PKR")
        print(f"Fare calculated: {total_fare} PKR for {distance_km:.2f} km (Driver: {driver_name})")
        return {
            "status": "awaiting_fare_acceptance",
            "message": "Fare calculated successfully. Awaiting passenger confirmation.",
            "driver_name": driver_name,
            "driver_id": driver_id,
            "fare_details": {
                "pickup": pickup,
                "dropoff": dropoff,
                "distance_km": round(distance_km, 2),
                "total_fare": round(total_fare, 2),
                "fare_rate": billing_info.get("fare_rate", 120),
            },
            "ai_confirmation": assign_result.get("message", "Driver confirmed."),
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"status": "error", "message": f"Orchestrator Internal Error: {str(e)}"}
    # Driver Acceptance 
def confirm_ride_final(passenger_name: str, pickup: str, dropoff: str, driver_id: int, billing_info: dict) -> dict:
    try:
        driver_name = billing_info.get("driver_name", "Unknown") 
        total_fare = billing_info.get("fare_details", {}).get("total_fare", 0.0)
        print(f"\n [ORCHESTRATOR] STEP 2: Passenger accepted fare. Sending to driver {driver_id}...")
        decision = driver_decide_accept(driver_id, billing_info)
        if decision.get("decision", "").upper() != "ACCEPT":
            print(f" {driver_name} rejected the ride.")
            return {
                "status": "rejected",
                "message": f"Driver {driver_name} declined the ride (final step).",
                "reason": decision.get("reason", "No reason provided"),
            }
        # Assign ride  + credit earnings 
        assign_ride(driver_id, {"pickup": pickup, "dropoff": dropoff})
        add_earnings(driver_id, total_fare)
        # PassengerAgent 
        summary = summarize_request({
            "fare": total_fare,
            "currency": billing_info.get("currency", "PKR"),
        })
        return {
            "status": "confirmed",
            "message": " Ride confirmed successfully",
            "summary": summary,
        }
    except Exception as e:
        traceback.print_exc()
        return {"status": "error", "message": f"Orchestrator Internal Error during finalization: {str(e)}"}