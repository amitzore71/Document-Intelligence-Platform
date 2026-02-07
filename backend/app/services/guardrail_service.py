from __future__ import annotations


class GuardrailService:
    def __init__(self, blocklist_csv: str) -> None:
        self._phrases = [item.strip().lower() for item in blocklist_csv.split(",") if item.strip()]

    def detect_prompt_injection(self, text: str) -> bool:
        lowered = text.lower()
        return any(phrase in lowered for phrase in self._phrases)

    def sanitize_question(self, question: str) -> str:
        # Keep sanitation simple and deterministic to avoid changing user meaning.
        return " ".join(question.strip().split())