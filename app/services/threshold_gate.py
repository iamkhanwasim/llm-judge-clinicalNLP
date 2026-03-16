from typing import Dict, List, Tuple
from app.config import config


class ThresholdGate:
    """Configurable threshold logic for pass/fail determination"""

    @staticmethod
    def evaluate_thresholds(aggregated_scores: Dict[str, Dict[str, float]]) -> Tuple[str, List[str]]:
        """
        Evaluate scores against thresholds to determine pass/fail

        Args:
            aggregated_scores: Dictionary with aggregated scores per metric

        Returns:
            Tuple of (verdict, failed_dimensions)
        """
        thresholds = config.config.thresholds
        failed_dimensions = []

        for metric, threshold in thresholds.items():
            if metric in aggregated_scores:
                aggregated_score = aggregated_scores[metric]["aggregated"]

                # Check if score meets threshold
                if aggregated_score < threshold:
                    failed_dimensions.append(metric)

        # Determine verdict
        if failed_dimensions:
            verdict = "FAIL"
        else:
            verdict = "PASS"

        return verdict, failed_dimensions

    @staticmethod
    def should_flag_for_review() -> bool:
        """
        Check if results should be flagged for review based on config

        Returns:
            Boolean indicating if flagging is enabled
        """
        return config.config.flag_for_review
