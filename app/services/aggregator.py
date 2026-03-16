from typing import Dict, List
from statistics import mean


class Aggregator:
    """Multi-judge score aggregation"""

    @staticmethod
    def aggregate_scores(
        judge_responses: Dict[str, dict],
        metrics: List[str]
    ) -> Dict[str, Dict[str, float]]:
        """
        Aggregate scores across multiple judges

        Args:
            judge_responses: Dictionary mapping judge name to response
            metrics: List of metric names

        Returns:
            Dictionary with aggregated and per-judge scores
        """
        # If single judge, passthrough
        if len(judge_responses) == 1:
            judge_name = list(judge_responses.keys())[0]
            response = judge_responses[judge_name]
            scores = response.get("scores", {})

            aggregated = {}
            for metric in metrics:
                metric_score = scores.get(metric, {}).get("score", 0.0)
                aggregated[metric] = {
                    "aggregated": metric_score,
                    "per_judge": {judge_name: metric_score}
                }

            return aggregated

        # Multiple judges: aggregate
        aggregated = {}

        for metric in metrics:
            # Collect scores from all judges for this metric
            judge_scores = {}

            for judge_name, response in judge_responses.items():
                scores = response.get("scores", {})
                metric_data = scores.get(metric, {})
                score = metric_data.get("score", 0.0)
                judge_scores[judge_name] = score

            # Compute aggregated score (average)
            avg_score = mean(judge_scores.values()) if judge_scores else 0.0

            aggregated[metric] = {
                "aggregated": avg_score,
                "per_judge": judge_scores
            }

        return aggregated

    @staticmethod
    def aggregate_justifications(
        judge_responses: Dict[str, dict],
        metrics: List[str]
    ) -> Dict[str, Dict[str, str]]:
        """
        Collect justifications from all judges

        Args:
            judge_responses: Dictionary mapping judge name to response
            metrics: List of metric names

        Returns:
            Dictionary mapping judge name to metric justifications
        """
        justifications = {}

        for judge_name, response in judge_responses.items():
            scores = response.get("scores", {})
            judge_justifications = {}

            for metric in metrics:
                metric_data = scores.get(metric, {})
                justification = metric_data.get("justification", "")
                judge_justifications[metric] = justification

            justifications[judge_name] = judge_justifications

        return justifications

    @staticmethod
    def aggregate_corrections(
        judge_responses: Dict[str, dict]
    ) -> List[dict]:
        """
        Collect suggested corrections from all judges

        Args:
            judge_responses: Dictionary mapping judge name to response

        Returns:
            List of corrections with judge attribution
        """
        all_corrections = []

        for judge_name, response in judge_responses.items():
            corrections = response.get("suggested_corrections", [])

            for correction in corrections:
                all_corrections.append({
                    "judge": judge_name,
                    "issue": correction.get("issue", ""),
                    "current": correction.get("current", ""),
                    "suggested": correction.get("suggested", "")
                })

        return all_corrections
