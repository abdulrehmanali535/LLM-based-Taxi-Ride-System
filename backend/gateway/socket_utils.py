from flask_socketio import SocketIO
socketio = SocketIO(cors_allowed_origins="*")
def broadcast_ride_update(ride_id, status):
    socketio.emit("ride_status_update", {
        "ride_id": ride_id,
        "status": status
    })
