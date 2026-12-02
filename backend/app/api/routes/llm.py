from fastapi import APIRouter
from pydantic import BaseModel

from app.services.llm_service import (
    save_llm_config,
    get_active_llm_config,
    list_llm_configs,
)

router = APIRouter(prefix="/llm", tags=["LLM Configuration"])


class LLMConfigRequest(BaseModel):
    provider: str
    base_url: str | None = None
    model: str
    api_key: str | None = None


@router.post("/config")
def create_config(config: LLMConfigRequest):
    return save_llm_config(
        provider=config.provider,
        base_url=config.base_url,
        model=config.model,
        api_key=config.api_key,
    )


@router.get("/config")
def get_config():
    config = get_active_llm_config()
    config.pop("api_key", None)
    return config


@router.get("/configs")
def get_configs():
    return list_llm_configs()