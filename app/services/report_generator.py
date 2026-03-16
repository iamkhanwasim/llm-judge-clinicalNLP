from typing import Dict, List
from collections import Counter
from statistics import mean
from app.schemas.responses import (
    NoteResult,
    AggregateStats,
    DimensionScore,
    SuggestedCorrection
)


class ReportGenerator:
    """Generate per-note and aggregate reports"""

    @staticmethod
    def generate_note_report(
        note_id: str,
        verdict: str,
        aggregated_scores: Dict[str, Dict[str, float]],
        justifications: Dict[str, Dict[str, str]],
        suggested_corrections: List[dict],
        failed_dimensions: List[str],
        flagged_for_review: bool
    ) -> NoteResult:
        """
        Generate per-note report

        Args:
            note_id: Note identifier
            verdict: "PASS" or "FAIL"
            aggregated_scores: Aggregated and per-judge scores
            justifications: Judge justifications
            suggested_corrections: List of suggested corrections
            failed_dimensions: List of dimensions that failed
            flagged_for_review: Whether to flag for review

        Returns:
            NoteResult object
        """
        # Convert aggregated_scores to DimensionScore objects
        scores = {}
        for metric, score_data in aggregated_scores.items():
            scores[metric] = DimensionScore(
                aggregated=score_data["aggregated"],
                per_judge=score_data["per_judge"]
            )

        # Convert suggested_corrections to SuggestedCorrection objects
        corrections = [
            SuggestedCorrection(
                judge=c["judge"],
                issue=c["issue"],
                current=c["current"],
                suggested=c["suggested"]
            )
            for c in suggested_corrections
        ]

        return NoteResult(
            note_id=note_id,
            verdict=verdict,
            scores=scores,
            failed_dimensions=failed_dimensions,
            justifications=justifications,
            suggested_corrections=corrections,
            flagged_for_review=flagged_for_review
        )

    @staticmethod
    def generate_aggregate_report(note_results: List[NoteResult]) -> AggregateStats:
        """
        Generate aggregate report from multiple note results

        Args:
            note_results: List of NoteResult objects

        Returns:
            AggregateStats object
        """
        total_notes = len(note_results)
        pass_count = sum(1 for result in note_results if result.verdict == "PASS")
        fail_count = total_notes - pass_count
        pass_rate = pass_count / total_notes if total_notes > 0 else 0.0

        # Calculate average scores across all notes
        metrics = list(note_results[0].scores.keys()) if note_results else []
        avg_scores = {}

        for metric in metrics:
            scores = [result.scores[metric].aggregated for result in note_results]
            avg_scores[metric] = mean(scores) if scores else 0.0

        # Find most common failures
        all_failed_dimensions = []
        for result in note_results:
            all_failed_dimensions.extend(result.failed_dimensions)

        failure_counter = Counter(all_failed_dimensions)
        most_common_failures = [item[0] for item in failure_counter.most_common(3)]

        # Find worst performing notes (lowest average score)
        note_avg_scores = []
        for result in note_results:
            scores = [score.aggregated for score in result.scores.values()]
            avg = mean(scores) if scores else 0.0
            note_avg_scores.append((result.note_id, avg))

        # Sort by average score (ascending) and take worst 3
        note_avg_scores.sort(key=lambda x: x[1])
        worst_performing_notes = [item[0] for item in note_avg_scores[:3]]

        return AggregateStats(
            total_notes=total_notes,
            pass_count=pass_count,
            fail_count=fail_count,
            pass_rate=pass_rate,
            avg_scores=avg_scores,
            most_common_failures=most_common_failures,
            worst_performing_notes=worst_performing_notes
        )
