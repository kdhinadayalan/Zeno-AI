import asyncio
import json
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.audit import record_audit_log
from app.core.deps import get_current_user
from app.database.base import get_db
from app.models.entities import Conversation, Message, User
from app.orchestration.manager import orchestrate_request
from app.schemas.modules import (
    ChatTurnResponse,
    ConversationCreate,
    ConversationOut,
    MessageCreate,
    MessageOut,
)

router = APIRouter(tags=["Conversations & AI Chat"])


@router.post("/conversations", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = Conversation(
        user_id=current_user.id,
        organization_id=payload.organization_id,
        title=payload.title.strip(),
        mode=payload.mode,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return conv


@router.get("/conversations", response_model=List[ConversationOut])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )


@router.get("/conversations/{conv_id}/messages", response_model=List[MessageOut])
def get_messages(
    conv_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.get(Conversation, conv_id)
    if not conv or conv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    return (
        db.query(Message)
        .filter(Message.conversation_id == conv_id)
        .order_by(Message.created_at.asc())
        .all()
    )


@router.post("/conversations/{conv_id}/messages", response_model=ChatTurnResponse)
async def send_message(
    conv_id: str,
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.get(Conversation, conv_id)
    if not conv or conv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=payload.content.strip(),
        metadata_json={"language": payload.language},
    )
    db.add(user_msg)
    if conv.title == "New Conversation":
        conv.title = payload.content.strip()[:60]
    db.flush()

    orch = await orchestrate_request(
        db,
        user_id=current_user.id,
        conversation_id=conv.id,
        prompt=payload.content.strip(),
        language=payload.language,
        document_id=payload.document_id,
        recording_id=payload.recording_id,
        organization_id=conv.organization_id,
    )

    assistant_msg = Message(
        conversation_id=conv.id,
        role="assistant",
        content=orch["response_text"],
        metadata_json={
            "execution_id": orch["execution_id"],
            "intent": orch["intent"],
            "selected_agents": orch["selected_agents"],
            "citations": orch["citations"],
            "approval_id": orch["approval_id"],
            "provider": orch["provider"],
            "model": orch["model"],
            "used_fallback": orch["used_fallback"],
        },
    )
    db.add(assistant_msg)
    record_audit_log(
        db,
        actor_id=current_user.id,
        action="assistant.turn",
        target_type="conversation",
        target_id=conv.id,
        details={"intent": orch["intent"], "agents": orch["selected_agents"]},
    )
    db.commit()
    db.refresh(user_msg)
    db.refresh(assistant_msg)

    return ChatTurnResponse(
        user_message=user_msg,
        assistant_message=assistant_msg,
        execution_id=orch["execution_id"],
        intent=orch["intent"],
        selected_agents=orch["selected_agents"],
        citations=orch["citations"],
        approval_id=orch["approval_id"],
    )


@router.post("/conversations/{conv_id}/messages/stream")
async def send_message_stream(
    conv_id: str,
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.get(Conversation, conv_id)
    if not conv or conv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    user_msg = Message(
        conversation_id=conv.id,
        role="user",
        content=payload.content.strip(),
        metadata_json={"language": payload.language},
    )
    db.add(user_msg)
    if conv.title == "New Conversation":
        conv.title = payload.content.strip()[:60]
    db.flush()

    queue: asyncio.Queue = asyncio.Queue()

    async def on_event(ev: dict):
        await queue.put(ev)

    async def event_generator():
        task = asyncio.create_task(
            orchestrate_request(
                db,
                user_id=current_user.id,
                conversation_id=conv.id,
                prompt=payload.content.strip(),
                language=payload.language,
                document_id=payload.document_id,
                recording_id=payload.recording_id,
                organization_id=conv.organization_id,
                on_event=on_event,
            )
        )
        while not task.done() or not queue.empty():
            try:
                ev = await asyncio.wait_for(queue.get(), timeout=0.15)
                yield f"data: {json.dumps(ev)}\n\n"
            except asyncio.TimeoutError:
                continue

        orch = await task
        assistant_msg = Message(
            conversation_id=conv.id,
            role="assistant",
            content=orch["response_text"],
            metadata_json={
                "execution_id": orch["execution_id"],
                "intent": orch["intent"],
                "selected_agents": orch["selected_agents"],
                "citations": orch["citations"],
                "approval_id": orch["approval_id"],
                "provider": orch["provider"],
                "model": orch["model"],
                "used_fallback": orch["used_fallback"],
            },
        )
        db.add(assistant_msg)
        record_audit_log(
            db,
            actor_id=current_user.id,
            action="assistant.turn_stream",
            target_type="conversation",
            target_id=conv.id,
            details={"intent": orch["intent"], "agents": orch["selected_agents"]},
        )
        db.commit()
        db.refresh(user_msg)
        db.refresh(assistant_msg)

        final_payload = {
            "type": "complete",
            "user_message": MessageOut.model_validate(user_msg).model_dump(mode="json"),
            "assistant_message": MessageOut.model_validate(assistant_msg).model_dump(mode="json"),
            "execution_id": orch["execution_id"],
            "intent": orch["intent"],
            "selected_agents": orch["selected_agents"],
            "citations": orch["citations"],
            "approval_id": orch["approval_id"],
        }
        yield f"data: {json.dumps(final_payload)}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.delete("/conversations/{conv_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conv_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    conv = db.get(Conversation, conv_id)
    if not conv or conv.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    db.delete(conv)
    db.commit()
