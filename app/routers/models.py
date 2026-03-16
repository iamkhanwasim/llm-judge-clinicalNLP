from fastapi import APIRouter
from app.config import config
from app.schemas.responses import ModelsResponse, ModelInfo

router = APIRouter()


@router.get("/models", response_model=ModelsResponse)
async def list_models():
    """List all available models"""
    models = []

    for judge in config.config.judges:
        model_info = ModelInfo(
            name=judge.model,
            provider=judge.provider,
            enabled=judge.enabled
        )
        models.append(model_info)

    return ModelsResponse(models=models)
