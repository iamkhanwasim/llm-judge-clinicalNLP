from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import config
from app.routers import (
    health_router,
    models_router,
    evaluation_router,
    batch_evaluation_router,
    gold_evaluation_router
)

# Create FastAPI app
app = FastAPI(
    title="LLM Judge API",
    description="Reference-free LLM judge for evaluating clinical NLP pipeline output",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load configuration on startup
@app.on_event("startup")
async def startup_event():
    """Load configuration on application startup"""
    try:
        config.load_config()
        print("Configuration loaded successfully")
    except Exception as e:
        print(f"Error loading configuration: {e}")
        raise

# Include routers
app.include_router(health_router, tags=["Health"])
app.include_router(models_router, tags=["Models"])
app.include_router(evaluation_router, tags=["Evaluation"])
app.include_router(batch_evaluation_router, tags=["Batch Evaluation"])
app.include_router(gold_evaluation_router, tags=["Gold Standard"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "LLM Judge API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "models": "/models",
            "evaluate": "/evaluate",
            "batch_evaluate": "/batch_evaluate",
            "gold_evaluate": "/gold_evaluate"
        }
    }
