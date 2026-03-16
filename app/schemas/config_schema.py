from pydantic import BaseModel, Field
from typing import List, Dict, Optional


class JudgeConfig(BaseModel):
    provider: str
    model: str
    enabled: bool
    endpoint: Optional[str] = None


class ExecutionConfig(BaseModel):
    batch_size: int = 5


class GoldStandardConfig(BaseModel):
    gold_file_path: str
    pipeline_output_path: str


class AppConfig(BaseModel):
    judges: List[JudgeConfig]
    metrics: List[str]
    thresholds: Dict[str, float]
    execution: ExecutionConfig
    gold_standard: GoldStandardConfig
    flag_for_review: bool = True
