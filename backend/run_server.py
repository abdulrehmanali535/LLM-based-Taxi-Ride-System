from flask import Flask, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager
from sqlalchemy import text
from models import db
from auth_routes import auth_bp
import os
from dotenv import load_dotenv
load_dotenv()


app = Flask(__name__)
CORS(app, resources={r"/*": {"origins": "http://localhost:5173"}})
#  Database 
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD", "1234")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "multiagent_db")
app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql+psycopg2://postgres:123@localhost:5432/taxi_system"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY", "super-secret-key-change-me")
jwt = JWTManager(app)
#  Initialize DB
db.init_app(app)
with app.app_context():
    try:
        db.create_all()
        print(f" PostgreSQL connected successfully: {DB_NAME}")
    except Exception as e:
        print(f" Database connection failed: {e}")
app.register_blueprint(auth_bp)
@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Backend server is running "})
if __name__ == "__main__":
    app.run(port=5200, debug=True)
