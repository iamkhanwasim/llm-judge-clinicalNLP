from typing import Dict, List, Tuple


class InputLoader:
    """Parse and flatten pipeline JSON into judge-ready format"""

    @staticmethod
    def flatten_pipeline_output(pipeline_output: dict) -> Tuple[str, str, List[dict]]:
        """
        Flatten pipeline JSON into clinical note, formatted terms, and structured terms

        Args:
            pipeline_output: Pipeline output JSON

        Returns:
            Tuple of (clinical_note, formatted_terms, flattened_terms)
        """
        # Extract clinical note
        clinical_note = pipeline_output.get("api_response", {}).get("raw_text", "")

        # Extract normalized terms
        normalized_terms = pipeline_output.get("api_response", {}).get("normalized_terms", [])

        # Flatten each term
        flattened_terms = []
        for term in normalized_terms:
            flattened_term = InputLoader._flatten_term(term)
            flattened_terms.append(flattened_term)

        # Format for prompt injection
        formatted_terms = InputLoader._format_for_prompt(flattened_terms)

        return clinical_note, formatted_terms, flattened_terms

    @staticmethod
    def _flatten_term(term: dict) -> dict:
        """
        Flatten a single normalized term

        Args:
            term: Single normalized term from pipeline

        Returns:
            Flattened term structure
        """
        normalize_payload = term.get("normalize_payload", {})
        metadata = normalize_payload.get("metadata", {})
        mappings = metadata.get("mappings", {})

        # Extract ICD-10 codes
        icd10_codes = []
        icd10_data = mappings.get("icd10cm", {})
        if icd10_data and "codes" in icd10_data:
            for code in icd10_data["codes"]:
                icd10_codes.append({
                    "code": code.get("code", ""),
                    "title": code.get("title", "")
                })

        # Extract SNOMED codes
        snomed_codes = []
        snomed_data = mappings.get("snomedInternational", {})
        if snomed_data and "codes" in snomed_data:
            for code in snomed_data["codes"]:
                snomed_codes.append({
                    "code": code.get("code", ""),
                    "title": code.get("title", "")
                })

        return {
            "term": term.get("term", ""),
            "lexical_title": normalize_payload.get("lexical_title", ""),
            "lexical_code": normalize_payload.get("lexical_code", ""),
            "imo_code": normalize_payload.get("code", ""),
            "icd10": icd10_codes,
            "snomed": snomed_codes
        }

    @staticmethod
    def _format_for_prompt(flattened_terms: List[dict]) -> str:
        """
        Format flattened terms for prompt injection

        Args:
            flattened_terms: List of flattened terms

        Returns:
            Formatted string for prompt
        """
        formatted_lines = []

        for i, term in enumerate(flattened_terms, 1):
            formatted_lines.append(f"Term {i}: {term['lexical_title']}")

            # Add ICD-10 codes
            if term['icd10']:
                for icd in term['icd10']:
                    formatted_lines.append(f"  ICD-10: {icd['code']} - {icd['title']}")

            # Add SNOMED codes
            if term['snomed']:
                for snomed in term['snomed']:
                    formatted_lines.append(f"  SNOMED: {snomed['code']} - {snomed['title']}")

            formatted_lines.append("")  # Empty line between terms

        return "\n".join(formatted_lines)
