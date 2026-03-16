# LLM Judge — FastAPI Application

## Claude Code Prompt File

---

## 1. Project Overview

Build a FastAPI application that serves as a reference-free LLM judge for evaluating clinical NLP pipeline output. The pipeline takes clinical notes and produces IMO lexical terms with mapped ICD-10 and SNOMED codes. The judge evaluates whether the pipeline output is clinically correct by reading only the clinical note and the predicted terms — no gold standard is used at runtime (except for the gold_evaluation endpoint).

The judge evaluates:
- Lexical term text (e.g., "Diabetes mellitus")
- ICD-10 code descriptions (e.g., "Type 2 diabetes mellitus without complications")
- SNOMED code descriptions (e.g., "Diabetes mellitus")

The judge does NOT evaluate IMO codes directly (proprietary system, LLM cannot assess).

---

## 2. Folder Structure

```
llm-judge/
├── app/
│   ├── __init__.py
│   ├── main.py                         # FastAPI app entry point
│   ├── config.py                       # Load and validate config
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── evaluation.py               # /evaluate (single note)
│   │   ├── batch_evaluation.py         # /batch_evaluate (multiple notes)
│   │   ├── gold_evaluation.py          # /gold_evaluate (gold standard P/R/F1)
│   │   ├── health.py                   # /health
│   │   └── models.py                   # /models (list available models)
│   ├── services/
│   │   ├── __init__.py
│   │   ├── input_loader.py             # Parse and flatten pipeline JSON
│   │   ├── judge.py                    # Core LLM judge logic
│   │   ├── judge_registry.py           # Model provider abstraction
│   │   ├── aggregator.py               # Multi-judge score aggregation
│   │   ├── threshold_gate.py           # Configurable threshold logic
│   │   ├── report_generator.py         # Per-note and aggregate reports
│   │   └── gold_evaluator.py           # Gold standard P/R/F1 computation
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base.py                     # Abstract base provider
│   │   ├── bedrock_provider.py         # AWS Bedrock (Claude, Nova)
│   │   ├── external_provider.py        # GPT-5 via external scripts
│   │   └── ollama_provider.py          # Ollama local models
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── requests.py                 # Request models (Pydantic)
│   │   ├── responses.py                # Response models (Pydantic)
│   │   └── config_schema.py            # Config validation schema
│   └── utils/
│       ├── __init__.py
│       └── helpers.py                  # Shared utilities
├── config/
│   └── config.yaml                     # Single config file
├── prompts/
│   ├── prompt_a_single.txt             # Prompt A: all dimensions at once
│   └── prompt_b_cot.txt                # Prompt B: chain-of-thought
├── data/
│   ├── gold_standard/
│   │   └── gold_standard.json          # 20 annotated gold notes
│   └── pipeline_output/
│       └── pipeline_output.json        # Pipeline output for gold notes
├── tests/
│   ├── __init__.py
│   ├── test_evaluation.py
│   ├── test_batch_evaluation.py
│   ├── test_gold_evaluation.py
│   └── test_providers.py
├── requirements.txt
├── Dockerfile
└── README.md
```

---

## 3. Config File (`config/config.yaml`)

Single config file for all settings:

```yaml
# --- Judge Models ---
judges:
  - provider: bedrock
    model: claude-3.7-sonnet
    enabled: true
  - provider: bedrock
    model: nova-premier
    enabled: true
  - provider: external
    model: gpt-5
    enabled: false
  - provider: ollama
    model: qwen3:1.7b
    endpoint: http://localhost:11434
    enabled: false

# --- Metrics and Thresholds ---
metrics:
  - clinical_correctness
  - completeness
  - specificity
  - component_coverage

thresholds:
  clinical_correctness: 0.80
  completeness: 0.75
  specificity: 0.80
  component_coverage: 0.70

# --- Execution ---
execution:
  batch_size: 5

# --- Gold Standard Paths ---
gold_standard:
  gold_file_path: data/gold_standard/gold_standard.json
  pipeline_output_path: data/pipeline_output/pipeline_output.json

# --- Report ---
flag_for_review: true
```

---

## 4. API Endpoints

### 4.1 `POST /evaluate` — Single Note Evaluation

Evaluates a single clinical note's pipeline output.

**Request body:**
```json
{
  "pipeline_output": {
    "note_id": "note_4",
    "docname": "Note 4 - DiabetesMellitusSOAPNote2",
    "api_response": {
      "raw_text": "SUBJECTIVE: I am asked to see the patient...",
      "normalized_terms": [
        {
          "term": "Improving Unspecified diabetes mellitus",
          "normalize_payload": {
            "code": "48686997",
            "title": "diabetes mellitus, unspecified",
            "lexical_code": "29688",
            "lexical_title": "Diabetes mellitus",
            "metadata": {
              "mappings": {
                "icd10cm": { "codes": [...] },
                "snomedInternational": { "codes": [...] }
              }
            }
          }
        }
      ]
    }
  },
  "judges": ["claude-3.7-sonnet", "nova-premier"],
  "prompt_template": "prompt_a"
}
```

**Required fields:**
- `pipeline_output`: full pipeline JSON for one note (same structure as pipeline produces)
- `judges`: list of model names (minimum 1). Must match model names in config. Only enabled models in config are available.
- `prompt_template`: `"prompt_a"` or `"prompt_b"`

**Response:**
```json
{
  "note_id": "note_4",
  "verdict": "FAIL",
  "scores": {
    "clinical_correctness": {
      "aggregated": 0.9,
      "per_judge": {
        "claude-3.7-sonnet": 0.9,
        "nova-premier": 0.85
      }
    },
    "completeness": {
      "aggregated": 0.5,
      "per_judge": {
        "claude-3.7-sonnet": 0.5,
        "nova-premier": 0.5
      }
    },
    "specificity": {
      "aggregated": 0.5,
      "per_judge": {
        "claude-3.7-sonnet": 0.5,
        "nova-premier": 0.55
      }
    },
    "component_coverage": {
      "aggregated": 0.5,
      "per_judge": {
        "claude-3.7-sonnet": 0.5,
        "nova-premier": 0.45
      }
    }
  },
  "failed_dimensions": ["completeness", "specificity", "component_coverage"],
  "justifications": {
    "claude-3.7-sonnet": {
      "clinical_correctness": "Both terms are clinically supported...",
      "completeness": "Hypoglycemia is a major finding not captured...",
      "specificity": "First term is too generic...",
      "component_coverage": "Missing hypoglycemia modifier..."
    },
    "nova-premier": { "..." : "..." }
  },
  "suggested_corrections": [
    {
      "judge": "claude-3.7-sonnet",
      "issue": "Hypoglycemia not captured",
      "current": "Diabetes mellitus",
      "suggested": "Diabetes mellitus with hypoglycemia"
    }
  ],
  "flagged_for_review": true
}
```

---

### 4.2 `POST /batch_evaluate` — Batch Evaluation

Evaluates multiple notes at once. Same logic as `/evaluate` but for a list.

**Request body:**
```json
{
  "pipeline_outputs": [
    { "note_id": "note_4", "docname": "...", "api_response": { "..." : "..." } },
    { "note_id": "note_5", "docname": "...", "api_response": { "..." : "..." } }
  ],
  "judges": ["claude-3.7-sonnet"],
  "prompt_template": "prompt_b"
}
```

**Response:**
```json
{
  "results": [
    { "note_id": "note_4", "verdict": "FAIL", "scores": { "..." : "..." } },
    { "note_id": "note_5", "verdict": "PASS", "scores": { "..." : "..." } }
  ],
  "aggregate": {
    "total_notes": 2,
    "pass_count": 1,
    "fail_count": 1,
    "pass_rate": 0.50,
    "avg_scores": {
      "clinical_correctness": 0.85,
      "completeness": 0.65,
      "specificity": 0.70,
      "component_coverage": 0.60
    },
    "most_common_failures": ["completeness", "component_coverage"],
    "worst_performing_notes": ["note_4"]
  }
}
```

---

### 4.3 `POST /gold_evaluate` — Gold Standard Evaluation

Runs LLM judge on the gold standard notes and computes P/R/F1 to validate the judge itself.

**Flow:**
1. Read gold standard JSON from config path (`gold_standard.gold_file_path`)
2. Read pipeline output JSON from config path (`gold_standard.pipeline_output_path`)
3. Match by note_id (gold `id` field = pipeline `note_id` field)
4. For each matched note: run LLM judge (reference-free) on clinical note + pipeline output
5. Judge produces scores + suggested corrections
6. Compare pipeline predicted codes against gold standard expected codes
7. Compute Precision, Recall, F1 per code system

**Request body:**
```json
{
  "judges": ["claude-3.7-sonnet", "nova-premier"],
  "prompt_template": "prompt_a"
}
```

**Response:**
```json
{
  "total_gold_notes": 20,
  "per_note_results": [
    {
      "note_id": "note_4",
      "verdict": "FAIL",
      "scores": { "..." : "..." },
      "suggested_corrections": [],
      "gold_expected": {
        "title": "Diabetes mellitus with hypoglycemia, with long-term current use of insulin",
        "code": "64855057"
      },
      "pipeline_predicted": [
        { "lexical_title": "Diabetes mellitus", "lexical_code": "29688" },
        { "lexical_title": "Long-term current use of insulin for diabetes mellitus", "lexical_code": "57821885" }
      ]
    }
  ],
  "judge_validation_metrics": {
    "imo": {
      "precision": 0.0,
      "recall": 0.0,
      "f1": 0.0
    },
    "icd10": {
      "precision": 0.85,
      "recall": 0.70,
      "f1": 0.77
    },
    "snomed": {
      "precision": 0.80,
      "recall": 0.65,
      "f1": 0.72
    }
  },
  "aggregate": {
    "pass_rate": 0.45,
    "avg_scores": {
      "clinical_correctness": 0.82,
      "completeness": 0.60,
      "specificity": 0.68,
      "component_coverage": 0.55
    }
  }
}
```

**P/R/F1 computation logic:**
- For each note: collect all predicted codes (from pipeline `normalized_terms`) and all gold expected codes
- Precision = |predicted ∩ gold| / |predicted|
- Recall = |predicted ∩ gold| / |gold|
- F1 = 2 × (P × R) / (P + R)
- Computed separately for IMO codes, ICD-10 codes, SNOMED codes
- Aggregated across all notes (micro-average)

---

### 4.4 `GET /health` — Health Check

**Response:**
```json
{
  "status": "healthy",
  "config_loaded": true,
  "available_judges": ["claude-3.7-sonnet", "nova-premier"],
  "ollama_reachable": false
}
```

---

### 4.5 `GET /models` — List Available Models

**Response:**
```json
{
  "models": [
    { "name": "claude-3.7-sonnet", "provider": "bedrock", "enabled": true },
    { "name": "nova-premier", "provider": "bedrock", "enabled": true },
    { "name": "gpt-5", "provider": "external", "enabled": false },
    { "name": "qwen3:1.7b", "provider": "ollama", "enabled": false }
  ]
}
```

---

## 5. Prompt Template Files

### 5.1 `prompts/prompt_a_single.txt` — Single Prompt

```
You are a clinical coding quality evaluator. You will be given a clinical
note and a set of predicted medical terms with their associated ICD-10
and SNOMED code descriptions. Evaluate how well the predictions capture
the clinical content of the note.

Score the following 4 dimensions on a scale of 0.0 to 1.0:

CLINICAL_CORRECTNESS: Are all predicted terms and their associated ICD-10
and SNOMED descriptions clinically supported by the note? Penalize any
that are unsupported or contradicted.
- 1.0 = all fully supported
- 0.5 = some partially supported or ambiguous
- 0.0 = contradicted or unsupported

COMPLETENESS: Are all clinically significant findings in the note captured
by at least one predicted term or code description?
- 1.0 = all findings captured
- 0.5 = major findings captured, some secondary missed
- 0.0 = major findings missed

SPECIFICITY: Are the predicted terms and code descriptions precise enough?
Not too broad, not hallucinated?
- 1.0 = appropriately specific
- 0.5 = some too generic (e.g., "diabetes" instead of "diabetes with hypoglycemia")
- 0.0 = vague or fabricated

COMPONENT_COVERAGE: Do the predictions capture all relevant clinical
modifiers and qualifiers present in the note (type, status, complications,
laterality, acuity, etc.)?
- 1.0 = all modifiers captured
- 0.5 = some modifiers missing
- 0.0 = most modifiers missing

For any dimension scoring below 1.0, suggest specific corrections.

OUTPUT FORMAT (respond ONLY with this JSON, no other text):
{
  "scores": {
    "clinical_correctness": { "score": 0.0-1.0, "justification": "..." },
    "completeness": { "score": 0.0-1.0, "justification": "..." },
    "specificity": { "score": 0.0-1.0, "justification": "..." },
    "component_coverage": { "score": 0.0-1.0, "justification": "..." }
  },
  "suggested_corrections": [
    {
      "issue": "description of the problem",
      "current": "current predicted term or description",
      "suggested": "what it should be"
    }
  ],
  "overall_verdict": "PASS or FAIL"
}

---

CLINICAL NOTE:
{clinical_note}

PREDICTED TERMS:
{predicted_terms}
```

### 5.2 `prompts/prompt_b_cot.txt` — Chain-of-Thought

```
You are a clinical coding quality evaluator. You will be given a clinical
note and a set of predicted medical terms with their associated ICD-10
and SNOMED code descriptions. Evaluate how well the predictions capture
the clinical content of the note.

Follow these steps in order:

STEP 1 - ANALYZE THE NOTE:
List all clinically significant findings, diagnoses, conditions, and
relevant status indicators from the clinical note.

STEP 2 - ASSESS EACH PREDICTION:
For each predicted term and its associated code descriptions:
- Is it supported by the clinical note?
- Is it specific enough or too generic?
- Does it capture all relevant modifiers?
- Are the ICD-10 and SNOMED descriptions consistent with the note?

STEP 3 - IDENTIFY GAPS:
List any clinically significant findings from the note NOT captured
by any predicted term or code description.

STEP 4 - SCORE:
Score 4 dimensions on a scale of 0.0 to 1.0:

CLINICAL_CORRECTNESS: Are all predicted terms and their associated ICD-10
and SNOMED descriptions clinically supported by the note?
- 1.0 = all fully supported
- 0.5 = some partially supported or ambiguous
- 0.0 = contradicted or unsupported

COMPLETENESS: Are all clinically significant findings in the note captured?
- 1.0 = all findings captured
- 0.5 = major findings captured, some secondary missed
- 0.0 = major findings missed

SPECIFICITY: Are predictions precise enough? Not too broad, not hallucinated?
- 1.0 = appropriately specific
- 0.5 = some too generic
- 0.0 = vague or fabricated

COMPONENT_COVERAGE: Are all relevant clinical modifiers captured (type,
status, complications, laterality, acuity, etc.)?
- 1.0 = all modifiers captured
- 0.5 = some modifiers missing
- 0.0 = most modifiers missing

STEP 5 - SUGGEST CORRECTIONS:
For any dimension scoring below 1.0, suggest specific corrections.

OUTPUT FORMAT (respond ONLY with this JSON, no other text):
{
  "chain_of_thought": {
    "clinical_findings": ["list all findings from the note"],
    "term_assessment": [
      {
        "predicted_term": "term title",
        "icd10_descriptions": ["list"],
        "snomed_descriptions": ["list"],
        "supported": true/false,
        "modifiers_present": ["list"],
        "modifiers_missing": ["list"],
        "assessment": "brief explanation"
      }
    ],
    "missed_findings": ["findings not captured"]
  },
  "scores": {
    "clinical_correctness": { "score": 0.0-1.0, "justification": "..." },
    "completeness": { "score": 0.0-1.0, "justification": "..." },
    "specificity": { "score": 0.0-1.0, "justification": "..." },
    "component_coverage": { "score": 0.0-1.0, "justification": "..." }
  },
  "suggested_corrections": [
    {
      "issue": "description of the problem",
      "current": "current predicted term or description",
      "suggested": "what it should be"
    }
  ],
  "overall_verdict": "PASS or FAIL"
}

---

CLINICAL NOTE:
{clinical_note}

PREDICTED TERMS:
{predicted_terms}
```

---

## 6. Implementation Notes

### 6.1 Input Loader (`services/input_loader.py`)

Flattens pipeline JSON `normalized_terms` into judge-ready format:

```python
# Input: raw pipeline JSON normalized_term
# Output: flattened structure for prompt injection

{
    "term": "Improving Unspecified diabetes mellitus",
    "lexical_title": "Diabetes mellitus",
    "lexical_code": "29688",
    "imo_code": "48686997",
    "icd10": [
        {"code": "E11.9", "title": "Type 2 diabetes mellitus without complications"}
    ],
    "snomed": [
        {"code": "73211009", "title": "Diabetes mellitus"}
    ]
}
```

For prompt injection, format as:
```
- Term: Diabetes mellitus
  ICD-10: E11.9 - Type 2 diabetes mellitus without complications
  SNOMED: 73211009 - Diabetes mellitus
```

The judge sees descriptions, not just codes. IMO codes are included in the flattened struct for reporting but NOT passed to the judge prompt.

### 6.2 Judge Registry (`services/judge_registry.py`)

- Reads config, builds registry of available models
- Validates requested judges against enabled models in config
- Returns appropriate provider instance per model
- If a requested judge is not enabled in config, return error

### 6.3 Providers (`providers/`)

Abstract base class:
```python
class BaseProvider:
    async def evaluate(
        self,
        clinical_note: str,
        predicted_terms: str,
        prompt_template: str
    ) -> dict:
        """Send prompt to model, return parsed JSON response."""
        raise NotImplementedError
```

Provider implementations:
- `bedrock_provider.py` — uses boto3 bedrock-runtime for Claude 3.7 Sonnet, Nova Premier
- `external_provider.py` — calls GPT-5 via external script/API (implementation details from Bin's scripts)
- `ollama_provider.py` — calls Ollama REST API at configured endpoint (default: http://localhost:11434)

Each provider:
1. Loads the selected prompt template file (prompt_a or prompt_b)
2. Injects clinical_note and predicted_terms into template
3. Sends to model
4. Parses JSON response (handle malformed JSON gracefully)
5. Returns structured scores dict

### 6.4 Judge (`services/judge.py`)

Core orchestration:
1. Receive evaluation request
2. Call input_loader to flatten pipeline JSON
3. Get enabled judges from judge_registry
4. For each judge: call provider.evaluate()
5. Collect all responses
6. Pass to aggregator

### 6.5 Aggregator (`services/aggregator.py`)

- If single judge: passthrough, no aggregation
- If multiple judges: compute average (or median) per dimension across judges
- Output: aggregated scores + per-judge breakdown

### 6.6 Threshold Gate (`services/threshold_gate.py`)

- Read thresholds from config
- For each dimension: check if aggregated score >= threshold
- All pass → verdict = "PASS"
- Any fail → verdict = "FAIL", record which dimensions failed
- Attach flag_for_review based on config

### 6.7 Report Generator (`services/report_generator.py`)

Per-note report:
- verdict, scores (aggregated + per-judge), failed_dimensions, justifications, suggested_corrections, flagged_for_review

Aggregate report (batch/gold only):
- total_notes, pass_count, fail_count, pass_rate, avg_scores, most_common_failures, worst_performing_notes

### 6.8 Gold Evaluator (`services/gold_evaluator.py`)

Flow:
1. Read gold standard JSON from config path
2. Read pipeline output JSON from config path
3. Match by note_id (gold `id` field = pipeline `note_id` field)
4. For each matched note:
   a. Run LLM judge (same as /evaluate)
   b. Collect judge scores + suggested corrections
5. Compare pipeline predicted codes against gold standard expected codes:
   - Extract predicted: IMO codes, ICD-10 codes, SNOMED codes from pipeline `normalized_terms`
   - Extract gold: IMO code from gold `golds[].code`
   - For ICD-10/SNOMED: lookup from gold IMO code mappings if available
6. Compute P/R/F1:
   - Per code system (IMO, ICD-10, SNOMED)
   - Precision = |predicted ∩ gold| / |predicted|
   - Recall = |predicted ∩ gold| / |gold|
   - F1 = 2 × (P × R) / (P + R)
   - Micro-averaged across all notes

**Gold standard JSON structure:**
```json
{
  "id": "note_4",
  "golds": [
    {
      "id": 1,
      "code": "64855057",
      "title": "Diabetes mellitus with hypoglycemia, with long-term current use of insulin",
      "evidence_groups": ["diabetes_type", "hypoglycemia", "insulin_use"]
    }
  ]
}
```

**Pipeline output JSON structure:**
```json
{
  "note_id": "note_4",
  "api_response": {
    "normalized_terms": [
      {
        "term": "...",
        "normalize_payload": {
          "code": "...",
          "lexical_code": "...",
          "lexical_title": "...",
          "metadata": {
            "mappings": {
              "icd10cm": { "codes": [...] },
              "snomedInternational": { "codes": [...] }
            }
          }
        }
      }
    ]
  }
}
```

---

## 7. Pydantic Schemas

### 7.1 Request Schemas (`schemas/requests.py`)

```python
from pydantic import BaseModel, Field
from typing import List, Literal

class EvaluateRequest(BaseModel):
    pipeline_output: dict
    judges: List[str] = Field(..., min_length=1)
    prompt_template: Literal["prompt_a", "prompt_b"]

class BatchEvaluateRequest(BaseModel):
    pipeline_outputs: List[dict] = Field(..., min_length=1)
    judges: List[str] = Field(..., min_length=1)
    prompt_template: Literal["prompt_a", "prompt_b"]

class GoldEvaluateRequest(BaseModel):
    judges: List[str] = Field(..., min_length=1)
    prompt_template: Literal["prompt_a", "prompt_b"]
```

### 7.2 Response Schemas (`schemas/responses.py`)

```python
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
```

---

## 8. Error Handling

- Requested judge not enabled in config → 400 with available models list
- Ollama endpoint unreachable → 503 with message
- LLM returns malformed JSON → retry once, then return partial result with error flag
- Gold standard file not found → 404 with config path in message
- Pipeline output has no normalized_terms → 422 with field-level error
- note_id mismatch between gold and pipeline → 400 listing unmatched note_ids

---

## 9. Dependencies (`requirements.txt`)

```
fastapi>=0.104.0
uvicorn>=0.24.0
pydantic>=2.0.0
pyyaml>=6.0
boto3>=1.34.0
httpx>=0.25.0
python-dotenv>=1.0.0
```

---

## 10. How to Run

```bash
# Install dependencies
pip install -r requirements.txt

# Start server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Endpoints
# POST http://localhost:8000/evaluate
# POST http://localhost:8000/batch_evaluate
# POST http://localhost:8000/gold_evaluate
# GET  http://localhost:8000/health
# GET  http://localhost:8000/models
```

---

## 11. Key Design Decisions

1. **Reference-free evaluation**: LLM judge reads only the clinical note + pipeline output. No gold standard at runtime. This allows the judge to scale beyond the 20 annotated notes.

2. **IMO codes excluded from LLM evaluation**: IMO is proprietary. LLM cannot assess IMO code correctness. IMO accuracy is only measured in gold_evaluation via P/R/F1.

3. **Prompt template selected per request**: Allows A/B testing between Prompt A (single) and Prompt B (chain-of-thought) to determine which performs better.

4. **Multi-provider support**: Bedrock, External (GPT-5), Ollama. Single or multi-judge configurable. Aggregator skipped for single judge.

5. **Configurable thresholds**: Per-dimension thresholds in config. All dimensions must meet threshold for PASS. Values TBD after initial runs.

6. **Gold evaluation validates the judge**: Runs LLM judge on gold notes, computes P/R/F1 per code system. This measures how well the judge + pipeline perform against known correct answers.
