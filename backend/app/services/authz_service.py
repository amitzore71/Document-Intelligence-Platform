from __future__ import annotations

import json
from dataclasses import dataclass


@dataclass
class RolePolicy:
    role: str
    tags: set[str]


class AuthzService:
    def __init__(self, role_policy_json: str) -> None:
        raw = json.loads(role_policy_json)
        self._policies: dict[str, RolePolicy] = {
            role: RolePolicy(role=role, tags=set(tags))
            for role, tags in raw.items()
        }

    def allowed_tags_for_role(self, role: str) -> set[str]:
        policy = self._policies.get(role)
        if policy:
            return policy.tags
        return {"public"}

    def is_authorized(self, role: str, chunk_tags: list[str]) -> bool:
        allowed = self.allowed_tags_for_role(role)
        if "*" in allowed:
            return True
        if not chunk_tags:
            return "public" in allowed
        return any(tag in allowed for tag in chunk_tags)

    def filter_authorized_chunk_ids(
        self,
        role: str,
        chunk_rows: list[dict[str, object]],
    ) -> list[str]:
        authorized: list[str] = []
        for row in chunk_rows:
            tags = row.get("rbac_tags") or []
            if isinstance(tags, str):
                tags = [tags]
            if self.is_authorized(role=role, chunk_tags=list(tags)):
                chunk_id = row.get("chunk_id")
                if isinstance(chunk_id, str):
                    authorized.append(chunk_id)
        return authorized