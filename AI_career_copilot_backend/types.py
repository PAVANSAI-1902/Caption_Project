from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Dict, List


@dataclass
class UserProfile:
    current_skills_text: str
    target_role: str
    completed_skills: List[str]
    timeline: str
    profile_level: str
    notes: str = ""

    def to_dict(self) -> Dict:
        data = asdict(self)
        data["current_skills_list"] = self.current_skills_list
        return data

    @property
    def current_skills_list(self) -> List[str]:
        import re

        if not self.current_skills_text:
            return []
        parts = re.split(r"[\n,;/|]", self.current_skills_text)
        cleaned = []
        seen = set()
        for part in parts:
            item = re.sub(r"\s+", " ", part).strip()
            key = item.lower()
            if item and key not in seen:
                seen.add(key)
                cleaned.append(item)
        return cleaned


@dataclass
class ModelResponse:
    mode: str
    content: str
    model_name: str
    latency_ms: int
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat().replace("+00:00", "Z"))

    def to_dict(self) -> Dict:
        return asdict(self)
