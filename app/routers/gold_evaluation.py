from fastapi import APIRouter
from app.schemas.requests import GoldEvaluateRequest
from app.schemas.responses import GoldEvaluateResponse
from app.services.gold_evaluator import GoldEvaluator

router = APIRouter()


@router.post("/gold_evaluate", response_model=GoldEvaluateResponse)
async def gold_standard_evaluation(request: GoldEvaluateRequest):
    """
    Run LLM judge on gold standard notes and compute P/R/F1 metrics

    Args:
        request: GoldEvaluateRequest containing judges and prompt_template

    Returns:
        GoldEvaluateResponse with gold standard evaluation results
    """
    result = await GoldEvaluator.evaluate_gold_standard(
        judges=request.judges,
        prompt_template=request.prompt_template
    )

    return result
