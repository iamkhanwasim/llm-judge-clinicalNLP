LLM Judge — Design Document

1. Objective
Build a reference-free LLM judge that evaluates clinical NLP pipeline output (clinical note → IMO lexical terms + codes) for clinical correctness. Supports configurable single or multi-judge setup, configurable thresholds, and multiple model providers.

2. What is Being Evaluated

Pipeline normalized_terms: lexical_title + ICD-10 descriptions + SNOMED descriptions


3. Evaluation Approach

Reference-free: judge reads clinical note + pipeline output, no gold standard at runtime
4 scoring dimensions (each 0.0–1.0):

Clinical Correctness
Completeness
Specificity
Component Coverage


Two prompt variants to be evaluated:

Prompt A: Single prompt, all dimensions at once
Prompt B: Chain-of-thought before scoring


Best prompt selected after evaluation against 20 gold standard notes


4. Architecture Components
Component 1: Input Loader

Reads pipeline output JSON, extracts normalized_terms per note
Flattens to: lexical_title, ICD-10 codes + descriptions, SNOMED codes + descriptions
Pairs with raw clinical note text

Component 2: Judge Registry

Configurable model selection (enable/disable per model)
Three provider types: Bedrock (Claude 3.7 Sonnet, Nova Premier), External (GPT-5), Ollama (local models)
Single or multi-judge controlled via config

Component 3: LLM Judge

Each enabled model evaluates 4 dimensions reference-free
Outputs: JSON scores + justifications + suggested corrections
Execution mode: single note or batch (configurable)

Component 4: Aggregator

Runs only when multiple judges enabled
Averages/medians per-dimension scores across judges
Single judge → passthrough

Component 5: Threshold Gate

Per-dimension configurable thresholds
All dimensions must meet threshold → PASS
Any below → FAIL with failure reason

Component 6: Report Generator

Per-note: verdict, scores, failure reasons, suggested corrections
Aggregate: pass rate, avg scores, worst notes, common failure patterns


5. Judge Validation (using 20 gold standard notes)

Run LLM judge on 20 gold notes
Compare judge's verdicts against gold standard
Compute precision, recall, F1 for judge's ability to identify correct vs incorrect pipeline output
Evaluate across all code systems (IMO, ICD-10, SNOMED)
Used to select best prompt (A vs B) and validate judge reliability


6. Config
yamljudges:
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

execution:
  mode: single
  batch_size: 5

thresholds:
  clinical_correctness: 0.80
  completeness: 0.75
  specificity: 0.80
  component_coverage: 0.70

flag_for_review: true
```

---

### 7. Data Flow
```
Clinical Note + Pipeline JSON (normalized_terms)
        ↓
    Input Loader (flatten)
        ↓
    Judge Registry (select enabled models)
        ↓
    LLM Judge × N enabled models (single or batch)
        ↓
    Aggregator (skip if single judge)
        ↓
    Threshold Gate (configurable per-dimension)
        ↓
    Report (per-note + aggregate)

8. Open Items

Threshold values TBD after initial runs
Prompt A vs B selection after gold standard evaluation
Judge validation metrics (P/R/F1) methodology to be detailed