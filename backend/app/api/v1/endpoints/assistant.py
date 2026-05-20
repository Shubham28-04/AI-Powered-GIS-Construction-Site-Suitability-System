from __future__ import annotations

from fastapi import APIRouter, Depends

from ....api.dependencies import get_assistant_service, get_current_user
from ....schemas.assistant import AssistantRequest, AssistantResponse
from ....services.assistant import AssistantService


router = APIRouter()


@router.post("/chat", response_model=AssistantResponse)
def chat(
    payload: AssistantRequest,
    current_user: dict = Depends(get_current_user),
    assistant_service: AssistantService = Depends(get_assistant_service),
) -> AssistantResponse:
    return assistant_service.chat(current_user, payload)
