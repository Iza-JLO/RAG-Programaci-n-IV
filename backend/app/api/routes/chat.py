from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field
from app.services.chat_service import (
    list_conversations,
    delete_conversation,
)
from app.services.chat_service import (
    send_message,
    create_conversation,
    get_conversation_history,
)

router = APIRouter(prefix="/chat", tags=["Chat"])


class ChatRequest(BaseModel):
    message: str
    conversation_id: UUID | None = None
    top_k: int = Field(default=5, ge=1, le=20)


@router.post("/")
def chat(request: ChatRequest):
    return send_message(
        message=request.message,
        conversation_id=request.conversation_id,
        top_k=request.top_k,
    )


@router.post("/conversations")
def new_conversation():
    return create_conversation()


@router.get("/conversations/{conversation_id}/history")
def conversation_history(conversation_id: UUID):
    history = get_conversation_history(conversation_id)

    return {
        "conversation_id": str(conversation_id),
        "messages": history,
        "total_messages": len(history),
    }
@router.get("/conversations")
def get_conversations():
    return list_conversations()


@router.delete("/conversations/{conversation_id}")
def remove_conversation(conversation_id: UUID):
    return delete_conversation(conversation_id)