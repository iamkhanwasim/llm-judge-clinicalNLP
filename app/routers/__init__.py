from .health import router as health_router
from .models import router as models_router
from .evaluation import router as evaluation_router
from .batch_evaluation import router as batch_evaluation_router
from .gold_evaluation import router as gold_evaluation_router

__all__ = [
    "health_router",
    "models_router",
    "evaluation_router",
    "batch_evaluation_router",
    "gold_evaluation_router"
]
