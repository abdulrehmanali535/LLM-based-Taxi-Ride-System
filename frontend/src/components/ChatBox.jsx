import React, { useState, useEffect } from "react";
import { io } from "socket.io-client";
const socket = io("http://127.0.0.1:5000");
export default function ChatBox({ rideId, user }) {
  const [message, setMessage] = useState("");
  const [chat, setChat] = useState([]);
  useEffect(() => {
    if (!rideId) return;
    socket.emit("join_chat", { ride_id: rideId, user });
    socket.on("receive_message", (data) => {
      setChat((prev) => [...prev, data]);
    });
    socket.on("chat_info", (data) => {
      setChat((prev) => [...prev, { user: "System", text: data.msg }]);
    });
    return () => {
      socket.off("receive_message");
      socket.off("chat_info");
    };
  }, [rideId]);
  const sendMessage = () => {
    if (!message.trim()) return;
    socket.emit("send_message", { ride_id: rideId, user, text: message });
    setMessage("");
  };
  return (
    <div className="bg-white border rounded-lg shadow-md p-3 mt-4">
      <h3 className="font-bold mb-2">💬 Passenger-Driver Chat</h3>
      <div className="h-48 overflow-y-auto border p-2 rounded bg-gray-50">
        {chat.map((m, i) => (
          <div
            key={i}
            className={`mb-1 ${
              m.user === user ? "text-right" : "text-left"
            }`}
          >
            <span className="text-xs text-gray-500">{m.user}</span>
            <div
              className={`inline-block px-3 py-1 rounded-lg ${
                m.user === user ? "bg-cyan-100" : "bg-gray-200"
              }`}
            >
              {m.text}
            </div>
          </div>
        ))}
      </div>
      <div className="flex mt-2">
        <input
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          placeholder="Type message..."
          className="flex-1 border p-2 rounded-l"
        />
        <button
          onClick={sendMessage}
          className="bg-cyan-600 text-white px-4 rounded-r"
        >
          Send
        </button>
      </div>
    </div>
  );
}
