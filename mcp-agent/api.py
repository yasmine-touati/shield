import sys
sys.path.append("/framework")

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from access_control.auth import role_from_authorization
import agent

app = FastAPI()


class ChatRequest(BaseModel):
    message: str


class ApprovalRequest(BaseModel):
    thread_id: str
    approve: bool


@app.post("/chat")
async def chat(req: ChatRequest, authorization: str | None = Header(default=None)):
    role, authenticated = role_from_authorization(authorization)
    print(f"[AUTH] role={role} (authenticated={authenticated}) mode={agent.MODE}")
    return await agent.start(req.message, role)


@app.post("/approve")
async def approve(req: ApprovalRequest, authorization: str | None = Header(default=None)):
    """The signed-in user approves or rejects the write their agent wants to make."""
    role, _ = role_from_authorization(authorization)
    thread = agent._threads.get(req.thread_id)
    if thread is None or thread[1] != role:
        raise HTTPException(status_code=404, detail="No pending request.")
    return await agent.resume(req.thread_id, req.approve)
