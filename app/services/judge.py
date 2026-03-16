from typing import List
from app.config import config
from app.services.input_loader import InputLoader
from app.services.judge_registry import JudgeRegistry
from app.services.aggregator import Aggregator
from app.services.threshold_gate import ThresholdGate
from app.services.report_generator import ReportGenerator
from app.schemas.responses import NoteResult


class Judge:
    """Core LLM judge orchestration logic"""

    @staticmethod
    async def evaluate_note(
        pipeline_output: dict,
        judges: List[str],
        prompt_template: str
    ) -> NoteResult:
        """
        Evaluate a single clinical note

        Args:
            pipeline_output: Pipeline output JSON
            judges: List of judge model names
            prompt_template: "prompt_a" or "prompt_b"

        Returns:
            NoteResult object
        """
        # Validate judges
        JudgeRegistry.validate_judges(judges)

        # Flatten pipeline output
        clinical_note, formatted_terms, flattened_terms = InputLoader.flatten_pipeline_output(
            pipeline_output
        )

        # Get note ID
        note_id = pipeline_output.get("note_id", "unknown")

        # Get providers for all judges
        providers = JudgeRegistry.get_all_providers(judges)

        # Call each judge
        judge_responses = {}
        for judge_name, provider in providers.items():
            response = await provider.evaluate(
                clinical_note=clinical_note,
                predicted_terms=formatted_terms,
                prompt_template=prompt_template
            )
            judge_responses[judge_name] = response

        # Get metrics from config
        metrics = config.config.metrics

        # Aggregate scores
        aggregated_scores = Aggregator.aggregate_scores(judge_responses, metrics)

        # Aggregate justifications
        justifications = Aggregator.aggregate_justifications(judge_responses, metrics)

        # Aggregate corrections
        suggested_corrections = Aggregator.aggregate_corrections(judge_responses)

        # Evaluate thresholds
        verdict, failed_dimensions = ThresholdGate.evaluate_thresholds(aggregated_scores)

        # Check if should flag for review
        flagged_for_review = ThresholdGate.should_flag_for_review() and verdict == "FAIL"

        # Generate report
        note_result = ReportGenerator.generate_note_report(
            note_id=note_id,
            verdict=verdict,
            aggregated_scores=aggregated_scores,
            justifications=justifications,
            suggested_corrections=suggested_corrections,
            failed_dimensions=failed_dimensions,
            flagged_for_review=flagged_for_review
        )

        return note_result

    @staticmethod
    async def evaluate_batch(
        pipeline_outputs: List[dict],
        judges: List[str],
        prompt_template: str
    ) -> List[NoteResult]:
        """
        Evaluate multiple clinical notes

        Args:
            pipeline_outputs: List of pipeline output JSONs
            judges: List of judge model names
            prompt_template: "prompt_a" or "prompt_b"

        Returns:
            List of NoteResult objects
        """
        results = []

        for pipeline_output in pipeline_outputs:
            result = await Judge.evaluate_note(
                pipeline_output=pipeline_output,
                judges=judges,
                prompt_template=prompt_template
            )
            results.append(result)

        return results
