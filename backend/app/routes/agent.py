
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from backend.app.rate_limit import limiter
from pydantic import BaseModel, Field

from backend.app.models import User
from backend.app.routes.cart import get_current_user
from backend.agent import run_agent, agent_sessions


router = APIRouter(
    prefix="/api/agent",
    tags=["AI Agent"]
)


class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    session_id: str | None = None



@router.post("/chat")
@limiter.limit("10/minute")
async def agent_chat(
    request: Request,
    payload: AgentChatRequest,
    user: User = Depends(get_current_user)
):
    message = payload.message.strip()

    if not message:
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty."
        )

    # Generate a session ID for a new conversation.
    session_id = payload.session_id or str(uuid4())

    # Bind the session to the authenticated user.
    internal_session_id = f"{user.id}:{session_id}"

    try:
        answer = await run_agent(
            message=message,
            token=user.api_token,
            session_id=internal_session_id
        )

        session = agent_sessions[internal_session_id]

        return {
            "session_id": session_id,
            "message": answer,
            "tool_calls": session.last_run_trace["tool_calls"],
            "token_usage": session.last_run_trace["token_usage"],
            "gemini_requests": session.last_run_trace["gemini_requests"],
            "errors": session.last_run_trace["errors"]
        }

    except Exception as exc:
        print(f"Agent API error: {exc}")

        raise HTTPException(
            status_code=500,
            detail="The AI agent encountered an internal error."
        )

