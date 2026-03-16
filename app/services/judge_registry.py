from typing import List, Dict
from fastapi import HTTPException
from app.config import config
from app.providers import BedrockProvider, ExternalProvider, OllamaProvider, BaseProvider


class JudgeRegistry:
    """Model provider abstraction and registry"""

    @staticmethod
    def validate_judges(requested_judges: List[str]) -> None:
        """
        Validate that requested judges are enabled in config

        Args:
            requested_judges: List of requested model names

        Raises:
            HTTPException: If any judge is not enabled
        """
        enabled_judges = [judge.model for judge in config.get_enabled_judges()]

        for judge in requested_judges:
            if judge not in enabled_judges:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error": f"Judge '{judge}' is not enabled",
                        "available_judges": enabled_judges
                    }
                )

    @staticmethod
    def get_provider(model_name: str) -> BaseProvider:
        """
        Get appropriate provider instance for a model

        Args:
            model_name: Model name

        Returns:
            Provider instance

        Raises:
            HTTPException: If judge not found or not enabled
        """
        judge_config = config.get_judge_by_model_name(model_name)

        if not judge_config:
            raise HTTPException(
                status_code=404,
                detail=f"Judge '{model_name}' not found in configuration"
            )

        if not judge_config.enabled:
            raise HTTPException(
                status_code=400,
                detail=f"Judge '{model_name}' is not enabled"
            )

        # Create appropriate provider based on provider type
        if judge_config.provider == "bedrock":
            return BedrockProvider(model_name=judge_config.model)
        elif judge_config.provider == "external":
            return ExternalProvider(model_name=judge_config.model)
        elif judge_config.provider == "ollama":
            endpoint = judge_config.endpoint or "http://localhost:11434"
            return OllamaProvider(model_name=judge_config.model, endpoint=endpoint)
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Unknown provider type: {judge_config.provider}"
            )

    @staticmethod
    def get_all_providers(model_names: List[str]) -> Dict[str, BaseProvider]:
        """
        Get provider instances for multiple models

        Args:
            model_names: List of model names

        Returns:
            Dictionary mapping model name to provider instance
        """
        providers = {}
        for model_name in model_names:
            providers[model_name] = JudgeRegistry.get_provider(model_name)
        return providers
