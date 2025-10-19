from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import uuid
db = SQLAlchemy()
# User Model
class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(120), nullable=False)
    name = db.Column(db.String(120))
    role = db.Column(db.String(50), default="passenger")
    #Driver
    driver_code = db.Column(db.String(50), unique=True)
    current_city = db.Column(db.String(100))
    is_available = db.Column(db.Boolean, default=False)
    fare_rate = db.Column(db.Float, default=20.0)
    total_earnings = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    #Methods
    def generate_driver_code(self):
        if self.role == "driver" and not self.driver_code:
            self.driver_code = f"driver_{self.id}_{uuid.uuid4().hex[:4]}"

    def credit_earnings(self, amount: float):
        try:
            self.total_earnings = (self.total_earnings or 0.0) + float(amount)
            return True
        except Exception:
            return False

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "name": self.name,
            "role": self.role,
            "driver_code": self.driver_code,
            "current_city": self.current_city,
            "is_available": bool(self.is_available),
            "fare_rate": float(self.fare_rate) if self.fare_rate is not None else None,
            "total_earnings": float(self.total_earnings) if self.total_earnings is not None else 0.0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
#Ride Model
class Ride(db.Model):
    __tablename__ = "rides"
    id = db.Column(db.Integer, primary_key=True)
    ride_id = db.Column(db.String(50), unique=True, nullable=False, default=lambda: uuid.uuid4().hex[:10])
    passenger_name = db.Column(db.String(120), nullable=False)
    pickup = db.Column(db.String(120), nullable=False)
    dropoff = db.Column(db.String(120), nullable=False)
    fare = db.Column(db.Float, nullable=False)
    current_city = db.Column(db.String(100))
    status = db.Column(
        db.String(50),
        default="pending"
    )  # Ride Satatus
    feedback = db.Column(db.String(250))
    # Pas to Driver
    driver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    driver = db.relationship("User", backref=db.backref("rides", lazy=True))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    def to_dict(self):
        return {
            "ride_id": self.ride_id,
            "passenger_name": self.passenger_name,
            "pickup": self.pickup,
            "dropoff": self.dropoff,
            "fare": self.fare,
            "current_city": self.current_city,
            "status": self.status,
            "feedback": self.feedback,
            "driver_id": self.driver_id,
            "driver_name": self.driver.name if self.driver else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
    def __repr__(self):
        return f"<Ride {self.ride_id} - {self.status}>"