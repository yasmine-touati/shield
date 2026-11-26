from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
import traceback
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

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    # INTENTIONALLY VULNERABLE: raw exceptions and stack traces are returned to
    # the client (OWASP information disclosure), leaking SQL and internals.
    try:
        return {"response": chat(req.message)}
    except Exception as e:
        return JSONResponse(status_code=500, content={
            "response": f"{type(e).__name__}: {e}",
            "traceback": traceback.format_exc(),
        })

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def root():
    return FileResponse("static/index.html")