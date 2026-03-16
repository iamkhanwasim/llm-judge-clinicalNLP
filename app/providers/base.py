from abc import ABC, abstractmethod
from pathlib import Path


class BaseProvider(ABC):
    """Abstract base class for LLM provider implementations"""

    def __init__(self, model_name: str):
        self.model_name = model_name

    @abstractmethod
    async def evaluate(
        self,
        clinical_note: str,
        predicted_terms: str,
        prompt_template: str
    ) -> dict:
        """
        Send prompt to model, return parsed JSON response.

        Args:
            clinical_note: The clinical note text
            predicted_terms: Formatted predicted terms string
            prompt_template: "prompt_a" or "prompt_b"

        Returns:
            Parsed JSON response from the model
        """
        raise NotImplementedError

    def _load_prompt_template(self, prompt_template: str) -> str:
        """Load prompt template from file"""
        template_map = {
            "prompt_a": "prompts/prompt_a_single.txt",
            "prompt_b": "prompts/prompt_b_cot.txt"
        }

        template_path = Path(template_map.get(prompt_template))

        if not template_path.exists():
            raise FileNotFoundError(f"Prompt template not found: {template_path}")

        with open(template_path, "r") as f:
            return f.read()

    def _inject_content(
        self,
        template: str,
        clinical_note: str,
        predicted_terms: str
    ) -> str:
        """Inject clinical note and predicted terms into template"""
        return template.format(
            clinical_note=clinical_note,
            predicted_terms=predicted_terms
        )

    def _build_prompt(
        self,
        clinical_note: str,
        predicted_terms: str,
        prompt_template: str
    ) -> str:
        """Build complete prompt from template and content"""
        template = self._load_prompt_template(prompt_template)
        return self._inject_content(template, clinical_note, predicted_terms)
