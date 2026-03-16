import json
import boto3
from app.providers.base import BaseProvider


class BedrockProvider(BaseProvider):
    """AWS Bedrock provider for Claude and Nova models"""

    def __init__(self, model_name: str):
        super().__init__(model_name)
        self.client = boto3.client("bedrock-runtime")

    async def evaluate(
        self,
        clinical_note: str,
        predicted_terms: str,
        prompt_template: str
    ) -> dict:
        """Send prompt to Bedrock model and return parsed response"""
        prompt = self._build_prompt(clinical_note, predicted_terms, prompt_template)

        # Determine model ID based on model name
        model_id = self._get_model_id()

        # Build request body based on model type
        if "claude" in self.model_name.lower():
            body = self._build_claude_request(prompt)
        elif "nova" in self.model_name.lower():
            body = self._build_nova_request(prompt)
        else:
            raise ValueError(f"Unsupported Bedrock model: {self.model_name}")

        try:
            # Call Bedrock
            response = self.client.invoke_model(
                modelId=model_id,
                body=json.dumps(body)
            )

            # Parse response
            response_body = json.loads(response["body"].read())

            # Extract text based on model type
            if "claude" in self.model_name.lower():
                response_text = response_body["content"][0]["text"]
            elif "nova" in self.model_name.lower():
                response_text = response_body["output"]["message"]["content"][0]["text"]
            else:
                raise ValueError(f"Unsupported model type for response parsing")

            # Parse JSON from response text
            return self._parse_json_response(response_text)

        except Exception as e:
            # Retry once on error
            try:
                response = self.client.invoke_model(
                    modelId=model_id,
                    body=json.dumps(body)
                )
                response_body = json.loads(response["body"].read())

                if "claude" in self.model_name.lower():
                    response_text = response_body["content"][0]["text"]
                elif "nova" in self.model_name.lower():
                    response_text = response_body["output"]["message"]["content"][0]["text"]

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

    def _get_model_id(self) -> str:
        """Map model name to Bedrock model ID"""
        model_map = {
            "claude-3.7-sonnet": "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
            "claude-3-5-sonnet": "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
            "nova-premier": "us.amazon.nova-premier-v1:0",
            "nova-pro": "us.amazon.nova-pro-v1:0",
            "nova-lite": "us.amazon.nova-lite-v1:0"
        }

        model_id = model_map.get(self.model_name)
        if not model_id:
            raise ValueError(f"Unknown Bedrock model: {self.model_name}")

        return model_id

    def _build_claude_request(self, prompt: str) -> dict:
        """Build request body for Claude models"""
        return {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 4000,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.0
        }

    def _build_nova_request(self, prompt: str) -> dict:
        """Build request body for Nova models"""
        return {
            "messages": [
                {
                    "role": "user",
                    "content": [{"text": prompt}]
                }
            ],
            "inferenceConfig": {
                "max_new_tokens": 4000,
                "temperature": 0.0
            }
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
