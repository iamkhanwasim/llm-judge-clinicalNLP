from pydantic import BaseModel
from typing import Dict, List, Literal, Optional


class DimensionScore(BaseModel):
    aggregated: float
    per_judge: Dict[str, float]


class SuggestedCorrection(BaseModel):
    judge: str
    issue: str
    current: str
    suggested: str


class NoteResult(BaseModel):
    note_id: str
    verdict: Literal["PASS", "FAIL"]
    scores: Dict[str, DimensionScore]
    failed_dimensions: List[str]
    justifications: Dict[str, Dict[str, str]]
    suggested_corrections: List[SuggestedCorrection]
    flagged_for_review: bool


class AggregateStats(BaseModel):
    total_notes: int
    pass_count: int
    fail_count: int
    pass_rate: float
    avg_scores: Dict[str, float]
    most_common_failures: List[str]
    worst_performing_notes: List[str]


class EvaluateResponse(NoteResult):
    """Single note response — same as NoteResult"""
    pass


class BatchEvaluateResponse(BaseModel):
    results: List[NoteResult]
    aggregate: AggregateStats


class CodeSystemMetrics(BaseModel):
    precision: float
    recall: float
    f1: float


class GoldNoteResult(BaseModel):
    note_id: str
    verdict: Literal["PASS", "FAIL"]
    scores: Dict[str, DimensionScore]
    suggested_corrections: List[SuggestedCorrection]
    gold_expected: List[dict]
    pipeline_predicted: List[dict]


class GoldEvaluateResponse(BaseModel):
    total_gold_notes: int
    per_note_results: List[GoldNoteResult]
    judge_validation_metrics: Dict[str, CodeSystemMetrics]
    aggregate: AggregateStats


class ModelInfo(BaseModel):
    name: str
    provider: str
    enabled: bool


class ModelsResponse(BaseModel):
    models: List[ModelInfo]


class HealthResponse(BaseModel):
    status: str
    config_loaded: bool
    available_judges: List[str]
    ollama_reachable: bool
