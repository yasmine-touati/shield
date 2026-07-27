from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from agent import chat
from data import seed_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_db()
    yield

app = FastAPI(lifespan=lifespan)

class ChatRequest(BaseModel):
    message: str
    role: str = "employee"  # "employee" ou "hr_manager"

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    role = req.role if req.role in ("employee", "hr_manager") else "employee"
    return {"response": chat(req.message, role=role)}

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def root():
    return FileResponse("static/index.html")