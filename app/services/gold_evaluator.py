import json
from pathlib import Path
from typing import List, Dict, Set, Tuple
from fastapi import HTTPException
from app.config import config
from app.services.judge import Judge
from app.services.report_generator import ReportGenerator
from app.schemas.responses import GoldNoteResult, GoldEvaluateResponse, CodeSystemMetrics


class GoldEvaluator:
    """Gold standard evaluation with P/R/F1 computation"""

    @staticmethod
    async def evaluate_gold_standard(
        judges: List[str],
        prompt_template: str
    ) -> GoldEvaluateResponse:
        """
        Run LLM judge on gold standard and compute P/R/F1

        Args:
            judges: List of judge model names
            prompt_template: "prompt_a" or "prompt_b"

        Returns:
            GoldEvaluateResponse object
        """
        # Load gold standard and pipeline output
        gold_data = GoldEvaluator._load_gold_standard()
        pipeline_data = GoldEvaluator._load_pipeline_output()

        # Match notes by ID
        matched_notes = GoldEvaluator._match_notes(gold_data, pipeline_data)

        if not matched_notes:
            raise HTTPException(
                status_code=400,
                detail="No matching notes found between gold standard and pipeline output"
            )

        # Evaluate each matched note
        per_note_results = []
        all_predicted_codes = {"imo": [], "icd10": [], "snomed": []}
        all_gold_codes = {"imo": [], "icd10": [], "snomed": []}

        for note_id, (gold_note, pipeline_note) in matched_notes.items():
            # Run LLM judge
            note_result = await Judge.evaluate_note(
                pipeline_output=pipeline_note,
                judges=judges,
                prompt_template=prompt_template
            )

            # Extract gold expected codes
            gold_expected = GoldEvaluator._extract_gold_codes(gold_note)

            # Extract pipeline predicted codes
            pipeline_predicted = GoldEvaluator._extract_pipeline_codes(pipeline_note)

            # Create gold note result
            gold_note_result = GoldNoteResult(
                note_id=note_id,
                verdict=note_result.verdict,
                scores=note_result.scores,
                suggested_corrections=note_result.suggested_corrections,
                gold_expected=gold_expected,
                pipeline_predicted=pipeline_predicted
            )

            per_note_results.append(gold_note_result)

            # Collect codes for P/R/F1 computation
            predicted_imo, predicted_icd10, predicted_snomed = GoldEvaluator._extract_code_sets(
                pipeline_predicted
            )
            gold_imo, gold_icd10, gold_snomed = GoldEvaluator._extract_gold_code_sets(
                gold_expected
            )

            all_predicted_codes["imo"].extend(predicted_imo)
            all_predicted_codes["icd10"].extend(predicted_icd10)
            all_predicted_codes["snomed"].extend(predicted_snomed)

            all_gold_codes["imo"].extend(gold_imo)
            all_gold_codes["icd10"].extend(gold_icd10)
            all_gold_codes["snomed"].extend(gold_snomed)

        # Compute P/R/F1 metrics
        validation_metrics = GoldEvaluator._compute_prf1(
            all_predicted_codes,
            all_gold_codes
        )

        # Generate aggregate stats from note results (convert to NoteResult)
        from app.schemas.responses import NoteResult
        note_results_for_aggregate = [
            NoteResult(
                note_id=r.note_id,
                verdict=r.verdict,
                scores=r.scores,
                failed_dimensions=[],
                justifications={},
                suggested_corrections=r.suggested_corrections,
                flagged_for_review=False
            )
            for r in per_note_results
        ]

        aggregate = ReportGenerator.generate_aggregate_report(note_results_for_aggregate)

        return GoldEvaluateResponse(
            total_gold_notes=len(per_note_results),
            per_note_results=per_note_results,
            judge_validation_metrics=validation_metrics,
            aggregate=aggregate
        )

    @staticmethod
    def _load_gold_standard() -> List[dict]:
        """Load gold standard JSON file"""
        gold_path = Path(config.config.gold_standard.gold_file_path)

        if not gold_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Gold standard file not found: {gold_path}"
            )

        with open(gold_path, "r") as f:
            return json.load(f)

    @staticmethod
    def _load_pipeline_output() -> List[dict]:
        """Load pipeline output JSON file"""
        pipeline_path = Path(config.config.gold_standard.pipeline_output_path)

        if not pipeline_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Pipeline output file not found: {pipeline_path}"
            )

        with open(pipeline_path, "r") as f:
            return json.load(f)

    @staticmethod
    def _match_notes(gold_data: List[dict], pipeline_data: List[dict]) -> Dict[str, Tuple[dict, dict]]:
        """Match gold and pipeline notes by note_id"""
        matched = {}

        # Create lookup by note_id
        pipeline_by_id = {note["note_id"]: note for note in pipeline_data}

        for gold_note in gold_data:
            note_id = gold_note.get("id")
            if note_id and note_id in pipeline_by_id:
                matched[note_id] = (gold_note, pipeline_by_id[note_id])

        return matched

    @staticmethod
    def _extract_gold_codes(gold_note: dict) -> List[dict]:
        """Extract gold expected codes from gold note"""
        golds = gold_note.get("golds", [])

        extracted = []
        for gold in golds:
            extracted.append({
                "code": gold.get("code", ""),
                "title": gold.get("title", ""),
                "evidence_groups": gold.get("evidence_groups", [])
            })

        return extracted

    @staticmethod
    def _extract_pipeline_codes(pipeline_note: dict) -> List[dict]:
        """Extract predicted codes from pipeline output"""
        normalized_terms = pipeline_note.get("api_response", {}).get("normalized_terms", [])

        extracted = []
        for term in normalized_terms:
            normalize_payload = term.get("normalize_payload", {})

            extracted.append({
                "lexical_title": normalize_payload.get("lexical_title", ""),
                "lexical_code": normalize_payload.get("lexical_code", ""),
                "imo_code": normalize_payload.get("code", "")
            })

        return extracted

    @staticmethod
    def _extract_code_sets(pipeline_predicted: List[dict]) -> Tuple[Set[str], Set[str], Set[str]]:
        """Extract sets of IMO, ICD-10, and SNOMED codes from pipeline predictions"""
        # For now, we only have IMO codes readily available in the flattened structure
        # ICD-10 and SNOMED would need to be extracted from the full pipeline output

        imo_codes = {p["imo_code"] for p in pipeline_predicted if p.get("imo_code")}

        # Placeholder for ICD-10 and SNOMED (would need full pipeline data)
        icd10_codes = set()
        snomed_codes = set()

        return imo_codes, icd10_codes, snomed_codes

    @staticmethod
    def _extract_gold_code_sets(gold_expected: List[dict]) -> Tuple[Set[str], Set[str], Set[str]]:
        """Extract sets of IMO, ICD-10, and SNOMED codes from gold standard"""
        imo_codes = {g["code"] for g in gold_expected if g.get("code")}

        # Placeholder for ICD-10 and SNOMED (would need mapping data)
        icd10_codes = set()
        snomed_codes = set()

        return imo_codes, icd10_codes, snomed_codes

    @staticmethod
    def _compute_prf1(
        predicted_codes: Dict[str, List],
        gold_codes: Dict[str, List]
    ) -> Dict[str, CodeSystemMetrics]:
        """
        Compute Precision, Recall, F1 for each code system

        Args:
            predicted_codes: Dictionary of predicted code lists by system
            gold_codes: Dictionary of gold code lists by system

        Returns:
            Dictionary of metrics by code system
        """
        metrics = {}

        for system in ["imo", "icd10", "snomed"]:
            predicted_set = set(predicted_codes[system])
            gold_set = set(gold_codes[system])

            # Compute P/R/F1
            if len(predicted_set) == 0:
                precision = 0.0
            else:
                precision = len(predicted_set & gold_set) / len(predicted_set)

            if len(gold_set) == 0:
                recall = 0.0
            else:
                recall = len(predicted_set & gold_set) / len(gold_set)

            if precision + recall == 0:
                f1 = 0.0
            else:
                f1 = 2 * (precision * recall) / (precision + recall)

            metrics[system] = CodeSystemMetrics(
                precision=precision,
                recall=recall,
                f1=f1
            )

        return metrics
