import React from "react";
export default function RideStatusCard({ title, status = "idle", detail = "" }) {
  const statusColor = {
    idle: "bg-gray-100 text-gray-700",
    pending: "bg-yellow-50 text-yellow-800",
    done: "bg-green-50 text-green-800",
    error: "bg-red-50 text-red-800",
  }[status || "idle"];

  const statusLabel = {
    idle: "Idle",
    pending: "In progress",
    done: "Done",
    error: "Error",
  }[status || "idle"];

  return (
    <div className={`p-3 rounded border ${status === "error" ? "border-red-200" : "border-gray-100"} ${statusColor}`}>
      <div className="flex justify-between items-center">
        <div className="font-semibold">{title}</div>
        <div className="text-sm">{statusLabel}</div>
      </div>
      {detail && <div className="mt-2 text-sm text-gray-700">{detail}</div>}
    </div>
  );
}
