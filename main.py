from fastapi import FastAPI, HTTPException, Request, Body
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.middleware.sessions import SessionMiddleware
from urllib.parse import unquote
from jinja2 import Template
import uvicorn
import secrets
import os
import string

app = FastAPI(title="ez_ssti")
random_key = secrets.token_urlsafe(32)
app.add_middleware(SessionMiddleware, secret_key=random_key)
random_password = secrets.token_urlsafe(32)

users = {
    "admin": {
        "password": random_password, 
        "money": 10
    }
}

class LoginRequest(BaseModel):
    username: str
    password: str

class RegisterRequest(BaseModel):
    username: str
    password: str

class SstiRequest(BaseModel):
    payload: str

class GiveMoneyRequest(BaseModel):
    username: str
    money: int

class ResetPasswordRequest(BaseModel):
    username: str
    old_password: str
    new_password: str


@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/login")
async def login(request: Request, data: LoginRequest):
    if data.username not in users:
        raise HTTPException(status_code=404, detail="User not found")
    if users[data.username]["password"] != data.password:
        raise HTTPException(status_code=401, detail="Incorrect password")
    
    request.session["user"] = data.username
    return {"message": "Login successful", "user": data.username}

@app.post("/register")
async def register(data: RegisterRequest):
    if data.username in users:
        raise HTTPException(status_code=400, detail="User already exists")
    users[data.username] = {"password": data.password, "money": 5}
    return {"message": "Registration successful"}

@app.post("/ssti")
async def ssti(request: Request, data: SstiRequest):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=403, detail="Not authenticated")
    
    if user != "admin" and users[user]["money"] > 100000:
        base_forbidden = {"{","}","\"", "'", "_", "[", "]", "g", "l", "o", "i", "p", "k", "m", "n", "y", "z", ".", "/", "<", ">", ",", "&", "-", "#", "$", "~", "+", "*"}   
        uppercase_letters = set(string.ascii_uppercase)
        forbidden = base_forbidden.union(uppercase_letters)
        
        for char in data.payload:
            if char in forbidden:
                return JSONResponse(status_code=403, content={"detail": f"Character '{char}' is forbidden!"})
            
        try:
            decoded_payload = unquote(data.payload)
            template = Template(decoded_payload)
            rendered = template.render(request=request)
            return {"result": rendered}
        except Exception as e:
            return {"error": str(e)}
            
    return JSONResponse(status_code=403, content={"detail": "You are not rich enough or you are admin (admin knows nothing about ssti)"})

@app.post("/give_money")
async def give_money(request: Request, data: GiveMoneyRequest):
    current_user = request.session.get("user")
    
    if not current_user:
        raise HTTPException(status_code=403, detail="Not authenticated")
    if data.username == current_user:
        raise HTTPException(status_code=403, detail="Cannot give money to yourself")
    if data.username not in users:
        raise HTTPException(status_code=404, detail="Target user not found")
    
    if data.money <= 0:
        raise HTTPException(status_code=400, detail="Money must be positive")
    
    if data.money > 10000:
        raise HTTPException(status_code=400, detail="Maximum transfer amount is 10000")
    
    if current_user != "admin" and users[current_user]["money"] < data.money:
        raise HTTPException(status_code=400, detail="Not enough money")
    
    if current_user != "admin":
        users[current_user]["money"] -= data.money

    users[data.username]["money"] += data.money
    return {"message": "Money given successfully", "current_balance": users[current_user]["money"]}

@app.post("/reset_password")
async def reset_password(data: ResetPasswordRequest):
    if data.username not in users:
        raise HTTPException(status_code=404, detail="User not found")

    real_password_hash = hash(users[data.username]["password"])
    target_value = real_password_hash & 0xfff
    
    try:
        input_bytes = data.old_password.encode('latin-1')[-3:].rjust(3, b'\x00')
        input_value = int.from_bytes(input_bytes, 'big')
    except:
        input_value = -1

    if data.old_password == users[data.username]["password"] or input_value == target_value:
        users[data.username]["password"] = data.new_password
        return {"message": "Password reset successful"}

    raise HTTPException(status_code=401, detail="Incorrect old password hash prefix")

@app.get("/user")
async def get_user(request: Request):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=403, detail="Not authenticated")
    user_data = users.get(user)
    if not user_data:
        raise HTTPException(status_code=404, detail="User data corrupted")

    return {
        "username": user,
        "money": user_data["money"]
    }

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000)

