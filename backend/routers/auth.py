from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel
import bcrypt
from database import get_db

router = APIRouter()

def require_auth(request: Request):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user

class LoginRequest(BaseModel):
    username: str
    password: str

@router.post("/login")
def login(login_req: LoginRequest, request: Request):
    if not login_req.username or not login_req.password:
        raise HTTPException(status_code=400, detail="Username and password required")
    
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (login_req.username,))
    user = cursor.fetchone()
    conn.close()
    
    if not user or not bcrypt.checkpw(login_req.password.encode('utf-8'), user['password_hash'].encode('utf-8')):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    user_data = {
        "id": user["id"],
        "username": user["username"],
        "full_name": user["full_name"],
        "role": user["role"],
        "email": user["email"]
    }
    request.session["user"] = user_data
    return {"success": True, "user": user_data}

@router.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"success": True}

@router.get("/me")
def get_me(request: Request):
    user = request.session.get("user")
    if user:
        return {"user": user}
    raise HTTPException(status_code=401, detail="Not authenticated")
