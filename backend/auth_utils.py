from flask import request
import jwt
from datetime import datetime, timedelta
import os
SECRET_KEY = os.getenv("JWT_SECRET", "supersecretkey")  
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
EXPIRATION_TIME = int(os.getenv("JWT_EXP_SECONDS", "86400"))  
def get_auth_token():
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header.split(" ")[1]
    return None
# Encode token used at login
def create_jwt(payload, expires_in=EXPIRATION_TIME):
    payload["exp"] = datetime.utcnow() + timedelta(seconds=expires_in)
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
# Decode token used in decorator
def decode_jwt(token):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        return {"error": "Token has expired"}
    except jwt.InvalidTokenError:
        return {"error": "Invalid token"}
    except Exception as e:
        return {"error": str(e)}

