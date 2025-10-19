import os
from flask import Blueprint, request, jsonify
from models import db, User
from common.auth import hash_password, verify_password, create_jwt, require_auth
auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")
    name = data.get("name")
    role = data.get("role", "passenger")
    if not username or not password:
        return jsonify({"error": "Username and password are required."}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({"error": "Username already exists."}), 400
    try:
        hashed_pw = hash_password(password)
        new_user = User(
            username=username,
            password=hashed_pw,
            name=name,
            role=role,
            is_available=(role == "driver"),
            fare_rate=0.0,
            total_earnings=0.0,
        )
        db.session.add(new_user)
        db.session.flush()
        # generate driver_code
        if new_user.role == "driver":
            new_user.driver_code = f"driver_{new_user.id}_{os.urandom(4).hex()}"
        db.session.commit()
        token = create_jwt({"id": new_user.id, "username": new_user.username, "role": new_user.role})
        return jsonify({
            "message": f"{role.capitalize()} registered successfully!",
            "token": token,
            "role": new_user.role,
            "user": {
                "id": new_user.id,
                "username": new_user.username,
                "name": new_user.name,
                "role": new_user.role,
                "driver_code": new_user.driver_code
            }
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": f"Registration failed: {str(e)}"}), 500
@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")
    if not username or not password:
        return jsonify({"error": "Missing username or password."}), 400
    user = User.query.filter_by(username=username).first()
    if not user or not verify_password(password, user.password):
        return jsonify({"error": "Invalid username or password."}), 401
    token = create_jwt({"id": user.id, "username": user.username, "role": user.role})
    return jsonify({
        "message": f"Welcome back, {user.name or user.username}!",
        "token": token,
        "role": user.role,
        "user": {
            "id": user.id,
            "username": user.username,
            "name": user.name,
            "role": user.role,
            "driver_code": user.driver_code
        }
    }), 200
@auth_bp.route("/me", methods=["GET"])
@require_auth()
def me():
    return jsonify({"user": request.user}), 200
@auth_bp.route("/drivers", methods=["GET"])
@require_auth("passenger")
def get_drivers():
    try:
        drivers = User.query.filter_by(role="driver", is_available=True).all()
        result = []
        for d in drivers:
            result.append({
                "id": d.id,
                "name": d.name,
                "username": d.username,
                "current_city": d.current_city,
                "fare_rate": d.fare_rate,
                "driver_code": d.driver_code
            })
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500
