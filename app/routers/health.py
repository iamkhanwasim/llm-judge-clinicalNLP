from fastapi import APIRouter
from app.config import config
from app.schemas.responses import HealthResponse
from app.providers.ollama_provider import OllamaProvider

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    # Check if config is loaded
    config_loaded = config.config is not None

    # Get available judges
    available_judges = [judge.model for judge in config.get_enabled_judges()]

    # Check if Ollama is reachable (if configured)
    ollama_reachable = False
    ollama_judges = [
        judge for judge in config.config.judges
        if judge.provider == "ollama" and judge.enabled
    ]

    if ollama_judges:
        # Check first Ollama judge
        ollama_judge = ollama_judges[0]
        endpoint = ollama_judge.endpoint or "http://localhost:11434"
        ollama_provider = OllamaProvider(
            model_name=ollama_judge.model,
            endpoint=endpoint
        )
        ollama_reachable = await ollama_provider.check_health()

    return HealthResponse(
        status="healthy",
        config_loaded=config_loaded,
        available_judges=available_judges,
        ollama_reachable=ollama_reachable
    )
