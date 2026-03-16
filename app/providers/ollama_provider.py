import json
import httpx
from app.providers.base import BaseProvider


class OllamaProvider(BaseProvider):
    """Ollama provider for local models"""

    def __init__(self, model_name: str, endpoint: str = "http://localhost:11434"):
        super().__init__(model_name)
        self.endpoint = endpoint

    async def evaluate(
        self,
        clinical_note: str,
        predicted_terms: str,
        prompt_template: str
    ) -> dict:
        """Send prompt to Ollama and return parsed response"""
        prompt = self._build_prompt(clinical_note, predicted_terms, prompt_template)

        request_body = {
            "model": self.model_name,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.0,
                "num_predict": 4000
            }
        }

        api_url = f"{self.endpoint}/api/generate"

        try:
            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    api_url,
                    json=request_body
                )

                if response.status_code != 200:
                    raise Exception(f"Ollama API error: {response.status_code} - {response.text}")

                response_data = response.json()
                response_text = response_data.get("response", "")

                # Parse JSON from response text
                return self._parse_json_response(response_text)

        except Exception as e:
            # Retry once on error
            try:
                async with httpx.AsyncClient(timeout=120.0) as client:
                    response = await client.post(
                        api_url,
                        json=request_body
                    )

                    response_data = response.json()
                    response_text = response_data.get("response", "")

                    return self._parse_json_response(response_text)

            except Exception as retry_error:
                # Return error response
                return {
                    "error": True,
                    "message": str(retry_error),
                    "scores": {
                        "clinical_correctness": {"score": 0.0, "justification": "Error during evaluation"},
                        "completeness": {"score": 0.0, "justification": "Error during evaluation"},
                        "specificity": {"score": 0.0, "justification": "Error during evaluation"},
                        "component_coverage": {"score": 0.0, "justification": "Error during evaluation"}
                    },
                    "suggested_corrections": [],
                    "overall_verdict": "FAIL"
                }

    def _parse_json_response(self, response_text: str) -> dict:
        """Parse JSON from response text, handling malformed JSON"""
        try:
            # Try to parse as-is
            return json.loads(response_text)
        except json.JSONDecodeError:
            # Try to extract JSON from markdown code blocks
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                json_str = response_text[start:end].strip()
                return json.loads(json_str)
            elif "```" in response_text:
                start = response_text.find("```") + 3
                end = response_text.find("```", start)
                json_str = response_text[start:end].strip()
                return json.loads(json_str)
            else:
                # Return error response if parsing fails
                raise ValueError(f"Could not parse JSON from response: {response_text[:200]}")

    async def check_health(self) -> bool:
        """Check if Ollama is reachable"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.endpoint}/api/tags")
                return response.status_code == 200
        except Exception:
            return False
