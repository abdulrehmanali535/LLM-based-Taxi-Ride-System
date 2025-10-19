import React, { useState } from "react";
import axios from "axios";
import { motion, AnimatePresence } from "framer-motion";

const API = "http://127.0.0.1:5000/api";

export default function AuthPanel({ onAuthenticated, compact = false }) {
  const [mode, setMode] = useState("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("passenger");
  const [name, setName] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setMessage("");

    try {
      const endpoint = mode === "login" ? "/auth/login" : "/auth/register";
      const payload =
        mode === "login"
          ? { username, password }
          : { username, password, name, role };

      const res = await axios.post(`${API}${endpoint}`, payload);

      // If Register — go back to login screen after success
      if (mode === "register") {
        setMessage("✅ Registration successful! Please log in.");
        setMode("login");
        setLoading(false);
        return;
      }

      //  If Login — handle token + user data
      const token = res.data.token;
      const userData = res.data.user || {
        id: res.data.id,
        username: res.data.username,
        name: res.data.name,
        role: res.data.role,
      };

      if (!token || !userData) {
        setMessage("⚠️ Invalid response from server. Try again.");
        setLoading(false);
        return;
      }

      localStorage.setItem("auth_token", token);
      localStorage.setItem("auth_user", JSON.stringify(userData));

      setMessage("✅ Logged in successfully!");
      setTimeout(() => {
        if (onAuthenticated) onAuthenticated(res.data);

        // ✅ Redirect + reload once to sync WebSocket session
        const userRole = userData.role;
        if (userRole === "driver") {
          window.location.href = "/driver-dashboard";
        } else {
          window.location.href = "/passenger-dashboard";
        }
        // Force reload after redirect (gives socket.io fresh session)
        setTimeout(() => window.location.reload(), 800);
      }, 800);
    } catch (err) {
      console.error(" Auth error:", err);
      setMessage(err.response?.data?.error || "❌ Authentication failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <motion.div
      className={`${
        compact ? "w-full" : "min-h-screen flex items-center justify-center"
      } bg-gradient-to-br from-slate-900 to-slate-800`}
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      transition={{ duration: 0.6 }}
    >
      <motion.form
        onSubmit={handleSubmit}
        className="bg-white/10 backdrop-blur-xl p-8 rounded-3xl shadow-2xl w-full max-w-md text-white"
        initial={{ scale: 0.9, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{ type: 'spring', stiffness: 120, damping: 12 }}
      >
        <h2 className="text-3xl font-bold mb-6 text-center">
          {mode === "login" ? "Driver / Passenger Login" : "Create an Account"}
        </h2>

        {/* Username */}
        <label className="block text-sm font-medium">Username</label>
        <input
          type="text"
          required
          className="w-full p-2 rounded-lg mt-1 mb-4 text-black focus:ring-2 focus:ring-cyan-400 outline-none"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
        />

        {/* Password */}
        <label className="block text-sm font-medium">Password</label>
        <input
          type="password"
          required
          className="w-full p-2 rounded-lg mt-1 mb-4 text-black focus:ring-2 focus:ring-cyan-400 outline-none"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />

        {/* Register-only fields */}
        <AnimatePresence>
          {mode === "register" && (
            <motion.div
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 10 }}
              transition={{ duration: 0.3 }}
            >
              <label className="block text-sm font-medium">Full Name</label>
              <input
                type="text"
                className="w-full p-2 rounded-lg mt-1 mb-4 text-black focus:ring-2 focus:ring-cyan-400 outline-none"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />

              <label className="block text-sm font-medium">Role</label>
              <select
                className="w-full p-2 rounded-lg mt-1 mb-4 text-black"
                value={role}
                onChange={(e) => setRole(e.target.value)}
              >
                <option value="passenger">Passenger</option>
                <option value="driver">Driver</option>
              </select>
            </motion.div>
          )}
        </AnimatePresence>

        {/* Submit button */}
        <button
          disabled={loading}
          type="submit"
          className="w-full py-2 rounded-xl bg-cyan-500 font-semibold text-lg hover:bg-cyan-600 transition-all"
        >
          {loading ? "Processing..." : mode === "login" ? "Login" : "Register"}
        </button>

        {/* Toggle login/register */}
        <div className="mt-4 text-center">
          <button
            type="button"
            onClick={() => setMode(mode === "login" ? "register" : "login")}
            className="text-cyan-300 underline hover:text-cyan-100 text-sm"
          >
            {mode === "login"
              ? "Need an account? Register here"
              : "Already have an account? Login"}
          </button>
        </div>

        {/* Status message */}
        {message && (
          <motion.div
            className="mt-4 text-center text-sm text-yellow-300"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
          >
            {message}
          </motion.div>
        )}
      </motion.form>
    </motion.div>
  );
}
