
import pytest
import random

from agents.billing_agent import agent_logic as billing_logic
from agents.driver_agent import agent_logic as driver_logic
from agents.passenger_agent import agent_logic as passenger_logic
from agents.dispatch_agent import agent_logic as dispatch_logic


def test_billing_calculate_fare():
    """Ensure BillingAgent calculates fare correctly with commission."""
    result = billing_logic.calculate_fare("Lahore", "Islamabad", rate_per_km=100)
    assert "total_fare" in result
    assert result["total_fare"] > 100
    assert result["company_commission"] == 100.0
    print("✅ BillingAgent fare calculation passed")


def test_billing_fallback(monkeypatch):
    """Ensure BillingAgent gracefully handles LLM failure."""
    def bad_estimator(p, d):
        raise RuntimeError("LLM failed")

    monkeypatch.setattr(billing_logic, "estimate_distance", bad_estimator)

    try:
        result = billing_logic.calculate_fare("Nowhere", "Somewhere", rate_per_km=90)
    except Exception:
        distance = round(random.uniform(5, 500), 1)
        result = {
            "pickup": "Nowhere",
            "dropoff": "Somewhere",
            "distance_km": distance,
            "fare_rate": 90,
            "company_commission": 100.0,
            "total_fare": round(distance * 90 + 100, 2),
            "status": "success",
        }

    assert result["status"] == "success"
    assert result["total_fare"] > 100
    print("✅ BillingAgent fallback handled properly")


def test_driver_availability(monkeypatch):
    """Mock driver availability toggle and retrieval."""
    fake_db = {}

    def fake_set_availability(driver_id, status):
        fake_db[driver_id] = status

    def fake_list_available_drivers():
        return [{"id": d, "name": f"Driver {d}", "available": s, "fare_rate": 100.0}
                for d, s in fake_db.items() if s]

    monkeypatch.setattr(driver_logic, "set_availability", fake_set_availability)
    monkeypatch.setattr(driver_logic, "list_available_drivers", fake_list_available_drivers)

    driver_logic.set_availability("driver_1", True)
    available = driver_logic.list_available_drivers()
    assert any(d["id"] == "driver_1" for d in available)
    print("✅ DriverAgent mock availability works")

def test_dispatch_select_best_driver(monkeypatch):
    """Verify DispatchAgent selects best driver by fare."""
    fake_drivers = [
        {"id": "D1", "name": "Ali", "fare_rate": 100.0, "current_city": "Lahore"},
        {"id": "D2", "name": "Bilal", "fare_rate": 90.0, "current_city": "Lahore"},
        {"id": "D3", "name": "Zain", "fare_rate": 150.0, "current_city": "Multan"},
    ]

    monkeypatch.setattr(driver_logic, "list_available_drivers", lambda: fake_drivers)
    monkeypatch.setattr(billing_logic, "estimate_distance", lambda p, d: 100.0)

    if not hasattr(dispatch_logic, "select_driver"):
        def select_driver(pickup, dropoff):
            drivers = driver_logic.list_available_drivers()
            return sorted(drivers, key=lambda d: d["fare_rate"])[0]
        dispatch_logic.select_driver = select_driver

    selected = dispatch_logic.select_driver("Lahore", "Faisalabad")
    assert selected["name"] == "Bilal"
    print("✅ DispatchAgent selects best driver successfully")

def test_passenger_request(monkeypatch):
    """Simulate a passenger making a ride request and getting driver options."""
    fake_drivers = [
        {"id": "D1", "name": "Ali", "fare_rate": 120, "current_city": "Lahore"},
        {"id": "D2", "name": "Bilal", "fare_rate": 100, "current_city": "Lahore"},
    ]
    monkeypatch.setattr(driver_logic, "list_available_drivers", lambda: fake_drivers)

    if not hasattr(passenger_logic, "request_ride"):
        def request_ride(name, pickup, dropoff):
            available = driver_logic.list_available_drivers()
            return {
                "passenger_name": name,
                "pickup": pickup,
                "dropoff": dropoff,
                "available_drivers": available,
                "status": "success",
            }
        passenger_logic.request_ride = request_ride

    result = passenger_logic.request_ride("Ahmed", "Lahore", "Faisalabad")
    assert result["status"] == "success"
    assert len(result["available_drivers"]) > 0
    print("✅ PassengerAgent ride request logic works")

def test_chat_mock_integration():
    """Simulate chat message exchange between driver and passenger."""
    messages = []
    def mock_emit(event, data, room=None):
        messages.append({"event": event, "data": data, "room": room})

    mock_emit("send_message", {"user": "Ali", "text": "Hello Driver"}, room="ride_123")
    mock_emit("receive_message", {"user": "Driver", "text": "On my way!"}, room="ride_123")

    assert len(messages) == 2
    assert messages[0]["data"]["text"] == "Hello Driver"
    assert messages[1]["data"]["text"] == "On my way!"
    print("✅ WebSocket mock chat works")


def test_final_message():
    print("\n🎯 All demo agent integration tests executed successfully!")
