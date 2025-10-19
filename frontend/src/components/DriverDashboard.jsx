import React, { useState, useEffect } from "react";
import axios from "axios";
import { io } from "socket.io-client";
import ChatBox from "./ChatBox";
const API_BASE = "http://127.0.0.1:5000/api";
const POLLING_INTERVAL = 5000;
const socket = io("http://127.0.0.1:5000", {
  transports: ["websocket", "polling"],
});
export default function DriverDashboard() {
  const [driver, setDriver] = useState(null);
  const [rides, setRides] = useState([]);
  const [fareRate, setFareRate] = useState("");
  const [city, setCity] = useState("");
  const [name, setName] = useState("");
  const [available, setAvailable] = useState(false);
  const [message, setMessage] = useState("");
  const [toast, setToast] = useState(null);
  const [loading, setLoading] = useState(true);
  const token = localStorage.getItem("auth_token");
  const storedUser = JSON.parse(localStorage.getItem("auth_user") || "{}");
  const driverId = storedUser?.id || storedUser?.user?.id;
  const axiosAuth = axios.create({
    baseURL: `${API_BASE}`,
    headers: { Authorization: `Bearer ${token}` },
  });
  // Toast utility
  const showToast = (text, type = "info") => {
    setToast({ text, type });
    setTimeout(() => setToast(null), 3500);
  };
  // WebSocket
  useEffect(() => {
    socket.on("connect", () => console.log("Connected to WebSocket server"));
    socket.on("ride_status_update", (data) => {
      console.log("📡 WS update:", data);
      setRides((prev) =>
        prev.map((r) =>
          r.ride_id === data.ride_id ? { ...r, status: data.status } : r
        )
      );
      if (data.status === "passenger_completed")
        showToast(`✅ Passenger completed ride ${data.ride_id}`, "success");
      else if (data.status === "cancelled_by_passenger")
        showToast(`❌ Passenger cancelled ride ${data.ride_id}`, "error");
      else if (data.status === "paid")
        showToast(`💰 Payment confirmed for ride ${data.ride_id}`, "success");
    });

    socket.on("disconnect", () => console.log("WebSocket disconnected"));
    return () => {
      socket.off("connect");
      socket.off("ride_status_update");
      socket.off("disconnect");
    };
  }, []);
  // Fetch driver info
  const fetchDriver = async () => {
    try {
      const res = await axiosAuth.get(`/${driverId}`);
      setDriver(res.data);
      setName(res.data.name || "");
      setFareRate(res.data.fare_rate || "");
      setCity(res.data.current_city || "");
      setAvailable(res.data.is_available);
    } catch (err) {
      console.error("Driver fetch error:", err);
      setMessage("⚠️ Driver not found. Please log in again.");
    } finally {
      setLoading(false);
    }
  };
  //  Fetch rides (with lock preservation)
  const fetchRides = async () => {
    try {
      const res = await axiosAuth.get(`/${driverId}/rides`);
      setRides((prev) => {
        const locked = prev.filter((r) => r._locked);
        const fresh = res.data.filter(
          (r) => !locked.find((l) => l.ride_id === r.ride_id)
        );
        return [...locked, ...fresh];
      });
    } catch (err) {
      console.error("Ride fetch error:", err);
    }
  };
  useEffect(() => {
    if (!driverId) {
      setMessage("⚠️ Please log in as a driver.");
      setLoading(false);
      return;
    }
    fetchDriver();
    fetchRides();
    const interval = setInterval(fetchRides, POLLING_INTERVAL);
    return () => clearInterval(interval);
  }, [driverId]);
  // Toggle availability
  const toggleAvailability = async () => {
    try {
      await axiosAuth.post(`/${driverId}/availability`, {
        available: !available,
      });
      setAvailable(!available);
      setDriver((prev) => ({ ...prev, is_available: !available }));
      showToast(!available ? "🟢 Online" : "🔴 Offline", "info");
    } catch {
      showToast("Error updating availability", "error");
    }
  };
  // Update name
  const updateName = async () => {
    try {
      await axiosAuth.post(`/${driverId}/name`, { name });
      showToast("✅ Name updated", "success");
      fetchDriver();
    } catch {
      showToast("Failed to update name", "error");
    }
  };
  // Update fare rate
  const updateFare = async () => {
    try {
      await axiosAuth.post(`/${driverId}/fare`, {
        fare_rate: parseFloat(fareRate),
      });
      showToast("✅ Fare rate updated", "success");
      fetchDriver();
    } catch {
      showToast("Failed to update fare", "error");
    }
  };
  //  Update city
  const updateCity = async () => {
    try {
      await axiosAuth.post(`/${driverId}/location`, { city });
      showToast("✅ Location updated", "success");
      fetchDriver();
    } catch {
      showToast("Failed to update location", "error");
    }
  };
  //  Handle ride actions
  const handleRideAction = async (rideId, action) => {
    try {
      const res = await axiosAuth.post(`/${driverId}/rides/${rideId}/${action}`);
      showToast(res.data.message || `${action} success`, "success");
      setRides((prev) =>
        prev.map((r) => {
          if (r.ride_id !== rideId) return r;
          if (action === "complete") {
            return {
              ...r,
              status: "completed",
              _locked: true,
              buttonLabel: "Passenger Completed — Get Paid 💰",
              buttonColor: "bg-green-600",
            };
          }
          if (action === "paid") return { ...r, status: "paid", _locked: false };
          return { ...r, status: action };
        })
      );
      if (action === "complete") {
        setDriver((prev) => ({
          ...prev,
          total_earnings: (prev.total_earnings || 0) + res.data.fare,
        }));
      }
      fetchRides();
      fetchDriver();
    } catch (err) {
      console.error("Ride action failed:", err);
      showToast(err.response?.data?.error || "Ride action failed", "error");
    }
  };
  // Auto-reject pending rides
  useEffect(() => {
    rides.forEach((r) => {
      if (r.status === "pending" && !r.timeoutSet) {
        const timeout = setTimeout(() => {
          handleRideAction(r.ride_id, "reject");
          console.log(`⏰ Auto-rejected ride ${r.ride_id} after 10s`);
        }, 10000);
        r.timeoutSet = true;
        r.timeoutRef = timeout;
      }
    });
    return () => {
      rides.forEach((r) => r.timeoutRef && clearTimeout(r.timeoutRef));
    };
  }, [rides]);
  const statusColor = {
    pending: "text-yellow-600",
    active: "text-blue-600",
    passenger_completed: "text-green-500",
    completed: "text-green-700",
    paid: "text-indigo-600",
    rejected: "text-red-600",
    cancelled_by_passenger: "text-red-500",
    cancelled_by_driver: "text-red-500",
  };
  if (loading)
    return (
      <div className="flex justify-center items-center h-screen text-lg font-semibold">
        Loading driver info...
      </div>
    );
  if (!driver)
    return (
      <div className="p-6 text-center text-red-600">
        Driver not found. Please log in again.
      </div>
    );
  return (
    <div className="relative max-w-3xl mx-auto p-6 bg-gray-100 min-h-screen space-y-5 rounded-lg shadow">
      {/* Toast */}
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
      <h1 className="text-2xl font-bold text-center">🚖 Driver Dashboard</h1>
      {message && <div className="text-center text-blue-600">{message}</div>}
      {/*  Driver Info */}
      <div className="bg-white p-4 rounded shadow space-y-3">
        <p><strong>Name:</strong> {driver.name}</p>
        <p><strong>City:</strong> {driver.current_city || "—"}</p>
        <p><strong>Fare:</strong> {driver.fare_rate} PKR/km</p>
        <p><strong>Status:</strong> {available ? "🟢 Online" : "🔴 Offline"}</p>
        <p><strong>Total Earnings:</strong> {driver.total_earnings?.toFixed(2) || "0.00"} PKR</p>
        <button
          onClick={toggleAvailability}
          className={`w-full py-2 rounded text-white ${
            available ? "bg-red-500" : "bg-green-500"
          }`}
        >
          {available ? "Go Offline" : "Go Online"}
        </button>
        {/*  Update Section */}
        <div className="mt-4 border-t border-gray-200 pt-3 space-y-3">
          <h3 className="font-semibold text-gray-800">Update Info</h3>
          <div>
            <label className="font-semibold block">Driver Name</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full p-2 border rounded"
            />
            <button
              onClick={updateName}
              className="w-full mt-2 bg-blue-600 text-white py-2 rounded"
            >
              Update Name
            </button>
          </div>
          <div>
            <label className="font-semibold block">Fare Rate</label>
            <input
              type="number"
              value={fareRate}
              onChange={(e) => setFareRate(e.target.value)}
              className="w-full p-2 border rounded"
            />
            <button
              onClick={updateFare}
              className="w-full mt-2 bg-blue-600 text-white py-2 rounded"
            >
              Update Fare
            </button>
          </div>
          <div>
            <label className="font-semibold block">City</label>
            <input
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="w-full p-2 border rounded"
            />
            <button
              onClick={updateCity}
              className="w-full mt-2 bg-indigo-600 text-white py-2 rounded"
            >
              Update City
            </button>
          </div>
        </div>
      </div>
      {/*  Ride List */}
      <div className="bg-white p-4 rounded shadow space-y-3">
        <h2 className="text-xl font-semibold">🧾 Rides ({rides.length})</h2>
        {rides.length === 0 ? (
          <p className="text-gray-500">No rides currently.</p>
        ) : (
          rides.map((r) => (
            <div
              key={r.ride_id}
              className="border border-gray-300 p-3 rounded-lg bg-gray-50 shadow-sm"
            >
              <p className="text-lg font-semibold">{r.passenger_name}</p>
              <div className="text-sm text-gray-700">
                <p><strong>Pickup:</strong> {r.pickup}</p>
                <p><strong>Dropoff:</strong> {r.dropoff}</p>
                <p><strong>Fare:</strong> {r.fare} PKR</p>
                <p>
                  <strong>Status:</strong>{" "}
                  <span className={`font-bold ${statusColor[r.status] || ""}`}>
                    {r.status}
                  </span>
                </p>
              </div>
              {/* Buttons */}
              <div className="mt-4 pt-3 border-t border-gray-200 flex flex-wrap gap-2">
                {r.status === "pending" && (
                  <>
                    <button
                      onClick={() => handleRideAction(r.ride_id, "accept")}
                      className="flex-1 bg-green-600 text-white py-2 rounded"
                    >
                      Accept
                    </button>
                    <button
                      onClick={() => handleRideAction(r.ride_id, "reject")}
                      className="flex-1 bg-red-600 text-white py-2 rounded"
                    >
                      Reject
                    </button>
                  </>
                )}
                {r.status === "active" && (
                  <>
                    <button
                      onClick={() => handleRideAction(r.ride_id, "cancel")}
                      className="w-full bg-red-600 text-white py-2 rounded"
                    >
                      Cancel Ride
                    </button>
                  </>
                )}
                {r.status === "passenger_completed" && (
                  <button
                    onClick={() => handleRideAction(r.ride_id, "complete")}
                    className="w-full bg-blue-600 text-white py-2 rounded"
                  >
                    Complete Ride (Confirm)
                  </button>
                )}
                {r.status === "completed" && (
                  <button
                    onClick={() => handleRideAction(r.ride_id, "paid")}
                    className="w-full bg-green-600 text-white py-2 rounded font-semibold hover:bg-green-700 transition"
                  >
                    Get Paid 💰
                  </button>
                )}
              </div>
               {r.status === "active" && (
                  <>                  
                    {/* Chat only active ride */}
                    <ChatBox rideId={r.ride_id} user={driver.name || "Driver"} />
                  </>
                )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}