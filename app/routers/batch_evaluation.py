from fastapi import APIRouter
from app.schemas.requests import BatchEvaluateRequest
from app.schemas.responses import BatchEvaluateResponse
from app.services.judge import Judge
from app.services.report_generator import ReportGenerator

router = APIRouter()


@router.post("/batch_evaluate", response_model=BatchEvaluateResponse)
async def batch_evaluate_notes(request: BatchEvaluateRequest):
    """
    Evaluate multiple clinical notes in batch

    Args:
        request: BatchEvaluateRequest containing pipeline_outputs, judges, and prompt_template

    Returns:
        BatchEvaluateResponse with batch evaluation results
    """
    # Evaluate all notes
    results = await Judge.evaluate_batch(
        pipeline_outputs=request.pipeline_outputs,
        judges=request.judges,
        prompt_template=request.prompt_template
    )

    # Generate aggregate statistics
    aggregate = ReportGenerator.generate_aggregate_report(results)

    return BatchEvaluateResponse(
        results=results,
        aggregate=aggregate
    )
