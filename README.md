# LLM Judge — Clinical NLP Evaluation API

A FastAPI application that serves as a reference-free LLM judge for evaluating clinical NLP pipeline output. The judge evaluates lexical terms, ICD-10 code descriptions, and SNOMED code descriptions without requiring a gold standard at runtime.

## Features

- **Reference-free evaluation**: Evaluates pipeline output using only clinical notes and predicted terms
- **Multi-judge support**: Supports multiple LLM providers (AWS Bedrock, External APIs, Ollama)
- **Configurable thresholds**: Per-dimension thresholds for pass/fail determination
- **Gold standard validation**: Computes Precision/Recall/F1 metrics against annotated data
- **Batch evaluation**: Evaluate multiple notes at once with aggregate statistics
- **Flexible prompts**: Choose between single-step and chain-of-thought evaluation strategies

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd llm-judge
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure AWS credentials (if using Bedrock):
```bash
aws configure
```

## Configuration

Edit `config/config.yaml` to configure:

- **Judges**: Enable/disable different LLM models
- **Metrics**: Define evaluation dimensions
- **Thresholds**: Set pass/fail thresholds per dimension
- **Gold standard paths**: Specify paths to gold standard data

Example configuration:
```yaml
judges:
  - provider: bedrock
    model: claude-3.7-sonnet
    enabled: true
  - provider: bedrock
    model: nova-premier
    enabled: true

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
```

## Running the Server

Start the FastAPI server:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Health Check
```bash
GET /health
```
Returns server health status and available judges.

### List Models
```bash
GET /models
```
Returns all configured models and their enabled status.

### Evaluate Single Note
```bash
POST /evaluate
```
Evaluates a single clinical note's pipeline output.

Example request:
```json
{
  "pipeline_output": {
    "note_id": "note_4",
    "api_response": {
      "raw_text": "Clinical note text...",
      "normalized_terms": [...]
    }
  },
  "judges": ["claude-3.7-sonnet", "nova-premier"],
  "prompt_template": "prompt_a"
}
```

### Batch Evaluate
```bash
POST /batch_evaluate
```
Evaluates multiple notes and returns aggregate statistics.

### Gold Standard Evaluation
```bash
POST /gold_evaluate
```
Runs LLM judge on gold standard notes and computes P/R/F1 metrics.

## Project Structure

```
llm-judge/
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app entry point
│   ├── config.py                  # Configuration management
│   ├── routers/                   # API endpoints
│   ├── services/                  # Business logic
│   ├── providers/                 # LLM provider implementations
│   ├── schemas/                   # Pydantic models
│   └── utils/                     # Utilities
├── config/
│   └── config.yaml               # Configuration file
├── prompts/
│   ├── prompt_a_single.txt       # Single-step prompt
│   └── prompt_b_cot.txt          # Chain-of-thought prompt
├── data/
│   ├── gold_standard/
│   └── pipeline_output/
├── requirements.txt
└── README.md
```

## Evaluation Dimensions

The judge evaluates four key dimensions:

1. **Clinical Correctness**: Are predicted terms supported by the clinical note?
2. **Completeness**: Are all significant findings captured?
3. **Specificity**: Are predictions precise enough?
4. **Component Coverage**: Are all relevant modifiers captured?

Each dimension is scored 0.0-1.0 and compared against configurable thresholds.

## Prompt Templates

### Prompt A (Single)
Evaluates all dimensions in a single prompt with direct scoring.

### Prompt B (Chain-of-Thought)
Uses step-by-step reasoning:
1. Analyze the clinical note
2. Assess each prediction
3. Identify gaps
4. Score dimensions
5. Suggest corrections

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Development

To run tests:
```bash
pytest tests/
```

## License

[Your License Here]

## Contributing

[Contributing Guidelines]
