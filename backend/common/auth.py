import os
import bcrypt
import jwt
from datetime import datetime, timedelta
from dotenv import load_dotenv
from flask import request, jsonify
from functools import wraps
load_dotenv()
JWT_SECRET = os.getenv("JWT_SECRET", "supersecretkey")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXP_SECONDS = int(os.getenv("JWT_EXP_SECONDS", "86400"))
def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode()
def verify_password(plain: str, hashed: str) -> bool:
 
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode())
    except Exception:
        return False
def create_jwt(payload: dict) -> str:
    
    to_encode = payload.copy()
    to_encode.update({"exp": datetime.utcnow() + timedelta(seconds=JWT_EXP_SECONDS)})
    token = jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)
    if isinstance(token, bytes):
        token = token.decode()
    return token
def decode_jwt(token: str):
    
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        return {"error": "Token has expired"}
    except jwt.InvalidTokenError:
        return {"error": "Invalid token"}
    except Exception as e:
        return {"error": str(e)}
def get_auth_token():
    
    auth = request.headers.get("Authorization", "")
    if not auth:
        return None
    parts = auth.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]
def require_auth(role=None):
    
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if request.method == 'OPTIONS':
                return fn(*args, **kwargs)
            token = get_auth_token()
            if not token:
                return jsonify({"error": "Missing token"}), 401
            # Decode the token and verify its validity
            data = decode_jwt(token)
            if "error" in data:
                return jsonify(data), 401
            if role and data.get("role") != role:
                return jsonify({"error": "Forbidden role"}), 403
            # user data to the request
            request.user = data
            return fn(*args, **kwargs)
        return wrapper
    return decorator