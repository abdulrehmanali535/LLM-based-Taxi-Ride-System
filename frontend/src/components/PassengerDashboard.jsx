import React, { useState, useEffect } from "react";
import axios from "axios";
import { io } from "socket.io-client";
import ChatBox from "./ChatBox";
const API_BASE = "http://127.0.0.1:5000/api";
const socket = io("http://127.0.0.1:5000", { transports: ["websocket", "polling"] });
const RideStatusCard = ({ title, status, detail }) => {
  const colorMap = {
    idle: "text-gray-400",
    pending: "text-blue-600",
    done: "text-green-600",
    error: "text-red-600",
  };
  const icons = {
    idle: "•",
    pending: "⏳",
    done: "✅",
    error: "❌",
  };
  return (
    <div className="flex items-start space-x-3 mb-2">
      <span className={`text-lg ${colorMap[status]}`}>{icons[status]}</span>
      <div>
        <h4 className={`font-semibold ${colorMap[status]}`}>{title}</h4>
        <p className="text-sm text-gray-500">{detail}</p>
      </div>
    </div>
  );
};
export default function PassengerDashboard() {
  const [name, setName] = useState("");
  const [pickup, setPickup] = useState("");
  const [dropoff, setDropoff] = useState("");
  const [availableDrivers, setAvailableDrivers] = useState([]);
  const [selectedDriver, setSelectedDriver] = useState(null);
  const [fareDetails, setFareDetails] = useState(null);
  const [rideResult, setRideResult] = useState(null);
  const [steps, setSteps] = useState([]);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [toast, setToast] = useState(null);
  const showToast = (text, type = "info") => {
    setToast({ text, type });
    setTimeout(() => setToast(null), 3500);
  };
  //  WebSocket Updates
  useEffect(() => {
    socket.on("connect", () => console.log("Connected to WebSocket"));
    socket.on("ride_status_update", (data) => {
      console.log("📡 Ride update:", data);
      if (data.status === "active") {
        showToast("Driver accepted your ride 🚕", "success");
        setRideResult((prev) => ({ ...prev, status: "active" }));
        setMessage("Ride is now active.");
      } else if (data.status === "rejected") {
        showToast("Driver rejected your ride ❌", "error");
        setRideResult((prev) => ({ ...prev, status: "rejected" }));
      } else if (data.status === "completed") {
        showToast("Ride completed 🎉", "success");
        setRideResult((prev) => ({ ...prev, status: "completed" }));
      } else if (data.status === "paid") {
        showToast("Payment confirmed 💰", "success");
      } else if (data.status === "cancelled_by_driver") {
        showToast("Driver cancelled the ride ❌", "error");
        setRideResult((prev) => ({ ...prev, status: "cancelled_by_driver" }));
      }
    });
    return () => socket.off();
  }, []);
  // Reset flow
  const resetFlow = () => {
    setAvailableDrivers([]);
    setSelectedDriver(null);
    setFareDetails(null);
    setRideResult(null);
    setSteps([]);
    setMessage("");
  };

  // Request Ride
  async function requestRide(e) {
    e.preventDefault();
    resetFlow();
    setLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/passenger/request_ride`, {
        name,
        pickup,
        dropoff,
      });
      setAvailableDrivers(res.data.available_drivers || []);
      showToast("Drivers found ✅", "success");
      setMessage("Select a driver below.");
    } catch (err) {
      console.error(err);
      showToast("Failed to request ride ❌", "error");
    } finally {
      setLoading(false);
    }
  }
  // Calculate Fare
  async function calculateFare(driver) {
    setSelectedDriver(driver);
    setLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/passenger/calculate_fare`, {
        name,
        pickup,
        dropoff,
        driver_id: driver.id,
      });
      if (!res.data?.fare_details) {
        throw new Error("Invalid fare response");
      }
      setFareDetails(res.data);
      setAvailableDrivers([]);
      showToast("Fare calculated 💸", "info");
      setMessage("Review fare and confirm ride.");
    } catch (err) {
      console.error("❌ Fare calculation failed:", err);
      showToast("Fare calculation failed ❌", "error");
    } finally {
      setLoading(false);
    }
  }
  // Confirm Ride
  async function confirmRide() {
    if (!fareDetails || !selectedDriver) return;
    setLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/passenger/confirm_ride`, {
        name,
        pickup,
        dropoff,
        driver_id: selectedDriver.id,
        fare_details: fareDetails.fare_details,
      });
      setRideResult(res.data);
      setMessage("Waiting for driver confirmation...");
      showToast("Ride sent to driver 🚗", "info");
      setFareDetails(null);
    } catch {
      showToast("Failed to confirm ride ❌", "error");
    } finally {
      setLoading(false);
    }
  }
  //  Cancel Ride
  async function cancelRide() {
    if (!rideResult?.ride_id) return;
    try {
      await axios.post(`${API_BASE}/passenger/rides/${rideResult.ride_id}/cancel`);
      showToast("Ride cancelled ❌", "error");
      setRideResult({ ...rideResult, status: "cancelled_by_passenger" });
    } catch {
      showToast("Failed to cancel ride ❌", "error");
    }
  }
  //  Complete Ride
  async function completeRide() {
    if (!rideResult?.ride_id) return;
    try {
      await axios.post(`${API_BASE}/passenger/rides/${rideResult.ride_id}/complete`);
      showToast("Ride marked complete ✅", "success");
      setRideResult({ ...rideResult, status: "passenger_completed" });
    } catch {
      showToast("Failed to complete ride ❌", "error");
    }
  }
  return (
    <div className="relative max-w-4xl mx-auto p-6 bg-gray-50 min-h-screen space-y-6">
      {toast && (
        <div
          className={`fixed bottom-5 right-5 px-4 py-2 rounded-lg text-white shadow-lg ${
            toast.type === "success"
              ? "bg-green-600"
              : toast.type === "error"
              ? "bg-red-600"
              : "bg-blue-600"
          }`}
        >
          {toast.text}
        </div>
      )}
      <header className="text-center border-b pb-2">
        <h1 className="text-3xl font-extrabold text-cyan-700">🚕 Multi-Agent Taxi System</h1>
        <p className="text-gray-500 text-sm">Passenger Ride Portal</p>
      </header>
      {/* Request Ride */}
      <div className="bg-white p-5 rounded-lg shadow">
        <h2 className="font-bold text-xl mb-3">Request a Ride</h2>
        <form onSubmit={requestRide} className="space-y-3">
          <div className="grid grid-cols-3 gap-3">
            <input placeholder="Name" value={name} onChange={(e) => setName(e.target.value)} required className="border p-2 rounded" />
            <input placeholder="Pickup" value={pickup} onChange={(e) => setPickup(e.target.value)} required className="border p-2 rounded" />
            <input placeholder="Dropoff" value={dropoff} onChange={(e) => setDropoff(e.target.value)} required className="border p-2 rounded" />
          </div>
          <button type="submit" disabled={loading} className="w-full bg-cyan-600 text-white rounded py-2 mt-2">
            {loading ? "Loading..." : "Request Ride"}
          </button>
        </form>
      </div>
      {/* Available Drivers */}
      {availableDrivers.length > 0 && (
        <div className="bg-white p-4 rounded shadow space-y-2">
          <h3 className="font-semibold">Available Drivers</h3>
          {availableDrivers.map((d) => (
            <div key={d.id} className="flex justify-between border p-3 rounded">
              <div>
                <p className="font-bold">{d.name}</p>
                <p className="text-xs text-gray-500">
                  {d.current_city} • {d.fare_rate} PKR/km
                </p>
              </div>
              <button onClick={() => calculateFare(d)} className="bg-cyan-600 text-white px-3 py-1 rounded">
                Select
              </button>
            </div>
          ))}
        </div>
      )}
      {/* Fare Review */}
      {fareDetails && (
        <div className="bg-yellow-50 p-4 rounded-lg shadow-md border border-yellow-300">
          <h3 className="font-bold text-yellow-800 mb-3 text-lg flex items-center gap-2">💰 Fare Summary</h3>
          <div className="space-y-1 text-gray-700">
            <p>
              <strong>Rate:</strong> {fareDetails.fare_details?.fare_rate} PKR/km
            </p>
            <p>
              <strong>Total Fare:</strong>{" "}
              <span className="text-green-700 font-semibold">
                PKR {fareDetails.fare_details?.total_fare}
              </span>{" "}
              <span className="text-gray-500 text-sm">(includes 100 PKR company commission)</span>
            </p>
          </div>
          <button
            onClick={confirmRide}
            className="mt-4 bg-green-600 hover:bg-green-700 text-white w-full py-2 rounded-lg transition"
          >
            Confirm & Send to Driver
          </button>
        </div>
      )}
      {/* Ride Status */}
      {rideResult && (
        <div className="bg-white p-4 rounded shadow space-y-2">
          <h3 className="font-bold">Ride Status</h3>
          <p>{rideResult.status}</p>
          {rideResult.status === "active" && (
            <div className="flex gap-2">
              <button onClick={completeRide} className="flex-1 bg-green-600 text-white py-2 rounded">
                Mark Complete
              </button>
              <button onClick={cancelRide} className="flex-1 bg-red-600 text-white py-2 rounded">
                Cancel Ride
              </button>
            </div>
          )}
        </div>
      )}
      {rideResult?.status === "active" && (
        <ChatBox rideId={rideResult.ride_id} user={name || "Passenger"} />
      )}
    </div>
  );
}
