from fastapi import APIRouter, HTTPException
from app.schemas.requests import EvaluateRequest
from app.schemas.responses import EvaluateResponse
from app.services.judge import Judge

router = APIRouter()


@router.post("/evaluate", response_model=EvaluateResponse)
async def evaluate_note(request: EvaluateRequest):
    """
    Evaluate a single clinical note's pipeline output

    Args:
        request: EvaluateRequest containing pipeline_output, judges, and prompt_template

    Returns:
        EvaluateResponse with evaluation results
    """
    # Validate pipeline output has required fields
    if "api_response" not in request.pipeline_output:
        raise HTTPException(
            status_code=422,
            detail="pipeline_output missing 'api_response' field"
        )

    if "normalized_terms" not in request.pipeline_output.get("api_response", {}):
        raise HTTPException(
            status_code=422,
            detail="pipeline_output.api_response missing 'normalized_terms' field"
        )

    # Evaluate the note
    result = await Judge.evaluate_note(
        pipeline_output=request.pipeline_output,
        judges=request.judges,
        prompt_template=request.prompt_template
    )

    return result
