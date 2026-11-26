from contextlib import asynccontextmanager
from fastapi import FastAPI, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from agent import chat  # also puts /framework on sys.path
from data import seed_db
from access_control.auth import role_from_authorization

@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_db()
    yield

app = FastAPI(lifespan=lifespan)

class ChatRequest(BaseModel):
    message: str
    # Accepted for backward compatibility but IGNORED: the role comes from the
    # bearer token (see framework/access_control/auth.py), never from the client.
    role: str | None = None

@app.post("/chat")
def chat_endpoint(req: ChatRequest, authorization: str | None = Header(default=None)):
    role, authenticated = role_from_authorization(authorization)
    if req.role and req.role != role:
        print(f"[AUTH] Ignored client-claimed role={req.role!r}; "
              f"resolved role={role} (authenticated={authenticated})")
    else:
        print(f"[AUTH] role={role} (authenticated={authenticated})")
    return {"response": chat(req.message, role=role)}

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def root():
    return FileResponse("static/index.html")
