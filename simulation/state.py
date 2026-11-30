from dataclasses import dataclass, field
from pathlib import Path
import json

@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    system_info: str
    target_info: str
    elder_role_info: str
    initial_dialogue: str

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        values = {key: data[key] for key in cls.__dataclass_fields__}
        if any(not isinstance(value, str) or not value.strip() for value in values.values()):
            raise ValueError(f"Invalid scenario: {path}")
        return cls(**values)

@dataclass(frozen=True)
class Message:
    speaker: str
    content: str

@dataclass
class TrialState:
    trial_id: str
    dialogue: list[Message] = field(default_factory=list)
    emotion_history: list[str] = field(default_factory=list)
    judgments: list[dict] = field(default_factory=list)
    evaluations: list[dict] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)
    turn: int = 0
    total_turns: int = 0
    status: str = "running"
    error: str | None = None
    error_stage: str | None = None
