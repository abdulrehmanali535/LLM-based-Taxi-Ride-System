from common.llm_agent_factory import create_autogen_agent
import random
import traceback
import re
#LLM Agent
billing_brain = create_autogen_agent(
    name="BillingAgent",
    system_prompt=(
        "You are a taxi billing assistant for a Pakistani ride-sharing system. "
        "Estimate a realistic road distance between two Pakistani cities in kilometers. "
        "Respond ONLY with a numeric value, e.g. 243.5"
    ),
)
# Distance Estimation
def estimate_distance(pickup: str, dropoff: str) -> float:
    prompt = f"Estimate the driving distance in kilometers between '{pickup}' and '{dropoff}'. Return only a number."
    try:
        reply = billing_brain.generate_reply(prompt).strip()
        # Extract numeric part
        match = re.search(r"(\d+(\.\d+)?)", reply)
        distance = float(match.group(1)) if match else None
        if not distance or distance < 1 or distance > 1500:
            raise ValueError(f"Unrealistic or missing distance: {distance}")
        return round(distance, 1)
    except Exception as e:
        print(f" [BillingAgent] Distance estimation failed: {e}")
        traceback.print_exc()
        return round(random.uniform(5, 500), 1)
# Fare Calculation
def calculate_fare(pickup: str, dropoff: str, rate_per_km: float = None, company_commission: float = 100.0) -> dict:
    distance = estimate_distance(pickup, dropoff)
    rate_per_km = float(rate_per_km)
    base_fare = rate_per_km * distance
    total_fare = round(base_fare + company_commission, 2)
    print(
        f"[BillingAgent] {pickup} → {dropoff}: {distance:.1f} km × {rate_per_km:.1f} PKR/km + "
        f"{company_commission:.0f} commission = {total_fare:.2f} PKR"
    )
    return {
        "pickup": pickup,
        "dropoff": dropoff,
        "distance_km": distance,
        "fare_rate": rate_per_km,
        "base_fare": round(base_fare, 2),
        "company_commission": company_commission,
        "total_fare": total_fare,
        "currency": "PKR",
        "status": "success",
    }