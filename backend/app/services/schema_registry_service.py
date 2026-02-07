from __future__ import annotations


class SchemaRegistryService:
    def __init__(self) -> None:
        self._schemas: dict[str, dict] = {
            "entities_v1": {
                "type": "object",
                "properties": {
                    "people": {"type": "array", "items": {"type": "string"}},
                    "organizations": {"type": "array", "items": {"type": "string"}},
                    "dates": {"type": "array", "items": {"type": "string"}},
                    "amounts": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["people", "organizations", "dates", "amounts"],
                "additionalProperties": False,
            },
            "table_v1": {
                "type": "object",
                "properties": {
                    "headers": {"type": "array", "items": {"type": "string"}},
                    "rows": {
                        "type": "array",
                        "items": {"type": "array", "items": {"type": ["string", "number", "null"]}},
                    },
                },
                "required": ["headers", "rows"],
                "additionalProperties": False,
            },
            "policy_fields_v1": {
                "type": "object",
                "properties": {
                    "policy_name": {"type": ["string", "null"]},
                    "effective_date": {"type": ["string", "null"]},
                    "owner": {"type": ["string", "null"]},
                    "controls": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["policy_name", "effective_date", "owner", "controls"],
                "additionalProperties": False,
            },
        }

    def get_schema(self, schema_id: str) -> dict:
        if schema_id not in self._schemas:
            raise KeyError(f"Unknown schema_id: {schema_id}")
        return self._schemas[schema_id]

    def list_schema_ids(self) -> list[str]:
        return sorted(self._schemas.keys())