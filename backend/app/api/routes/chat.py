"""Conversational AI routes — RAG-powered chat."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.db.session import get_db
from app.models.chat import ChatMessage, ChatSession, MessageRole
from app.models.experiment import Experiment
from app.models.project import Project
from app.models.user import User
from app.schemas.chat import ChatMessageCreate, ChatResponse, ChatSessionResponse
from app.core.logging import get_logger

router = APIRouter(prefix="/projects/{project_id}/chat", tags=["chat"])
logger = get_logger(__name__)


@router.post("/sessions", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ChatSession:
    proj = await db.execute(select(Project).where(Project.id == project_id, Project.owner_id == current_user.id))
    if not proj.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    session = ChatSession(project_id=project_id, user_id=current_user.id, title="New Chat")
    db.add(session)
    await db.flush()
    await db.refresh(session)
    return session


@router.get("/sessions", response_model=list[ChatSessionResponse])
async def list_sessions(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> list[ChatSession]:
    result = await db.execute(
        select(ChatSession).where(ChatSession.project_id == project_id, ChatSession.user_id == current_user.id)
        .order_by(ChatSession.created_at.desc())
    )
    return list(result.scalars().all())


@router.post("/sessions/{session_id}/messages", response_model=ChatResponse)
async def send_message(
    project_id: uuid.UUID,
    session_id: uuid.UUID,
    body: ChatMessageCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    # Verify session
    sess_result = await db.execute(select(ChatSession).where(
        ChatSession.id == session_id,
        ChatSession.project_id == project_id,
        ChatSession.user_id == current_user.id,
    ))
    session = sess_result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found")

    # Save user message
    user_msg = ChatMessage(session_id=session_id, role=MessageRole.user, content=body.content)
    db.add(user_msg)
    await db.flush()

    # Get pipeline state from latest experiment
    pipeline_state = None
    exp_result = await db.execute(
        select(Experiment).where(Experiment.project_id == project_id).order_by(Experiment.updated_at.desc()).limit(1)
    )
    exp = exp_result.scalar_one_or_none()
    if exp and exp.pipeline_state:
        pipeline_state = exp.pipeline_state

    # Build conversation history
    history = [{"role": m.role, "content": m.content} for m in session.messages if m.id != user_msg.id]

    # Call conversational agent
    try:
        from app.agents.conversational.agent import ConversationalAgent
        agent = ConversationalAgent()
        response = agent.chat(str(project_id), body.content, history, pipeline_state)
        answer = response["answer"]
        sources = response.get("sources", [])
    except Exception as exc:
        logger.error("chat_agent_failed", error=str(exc))
        answer = "I encountered an error processing your request. Please try again."
        sources = []

    # Save assistant message
    assistant_msg = ChatMessage(
        session_id=session_id,
        role=MessageRole.assistant,
        content=answer,
        context_used=sources,
    )
    db.add(assistant_msg)
    await db.flush()
    await db.refresh(assistant_msg)

    return ChatResponse(message=assistant_msg, session_id=session_id, sources=sources)
