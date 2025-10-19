import { useState } from "react";
import PassengerDashboard from "./components/PassengerDashboard";
import DriverDashboard from "./components/DriverDashboard";
import AuthPanel from "./components/AuthPanel";
import axios from "axios";
axios.defaults.headers.common["Authorization"] = `Bearer ${localStorage.getItem("auth_token")}`;
export default function App() {
  const [auth, setAuth] = useState(() => {
    const token = localStorage.getItem("auth_token");
    const user = JSON.parse(localStorage.getItem("auth_user") || "null");
    return token && user ? { token, user } : null;
  });
  const handleLogout = () => {
    localStorage.removeItem("auth_token");
    localStorage.removeItem("auth_user");
    setAuth(null);
  };
  if (!auth) {
    return <AuthPanel onAuthenticated={setAuth} />;
  }
  const role = auth.user?.role || "passenger";
  return (
    <div className="min-h-screen bg-gray-50 flex flex-col items-center py-10 font-sans">
      <div className="w-full max-w-5xl flex justify-between items-center mb-8 px-6">
        <h1 className="text-2xl md:text-3xl font-bold text-indigo-700">
          🚖 Multi-Agent Ride Sharing System
        </h1>
        <div className="flex items-center space-x-4">
          <div className="text-gray-700">
            Logged in as <b>{auth.user?.name}</b>{" "}
            <span className="text-sm text-gray-500">({auth.user?.role})</span>
          </div>
          <button
            onClick={handleLogout}
            className="bg-red-500 hover:bg-red-600 text-white px-3 py-1.5 rounded-lg transition"
          >
            Logout
          </button>
        </div>
      </div>
      <div className="w-full max-w-5xl">
        {role === "driver" ? (
          <DriverDashboard auth={auth} />
        ) : (
          <PassengerDashboard auth={auth} />
        )}
      </div>
    </div>
  );
}
