from dataclasses import dataclass

@dataclass(frozen=True)
class ExperimentConfig:
    caregiver: str
    elder: str
    judge: str
    evaluator: str
    detector: str
    max_turns: int = 20
    elder_context: int = 6
    calm_feedback: bool = True

# Revised conditions; not claims of exact historical replication.
CONFIGS = {
    "gpt4": ExperimentConfig("gpt-4", "gpt-4", "gpt-4", "gpt-4", "gpt-3.5-turbo"),
    "gpt4o": ExperimentConfig("gpt-4o", "gpt-4o", "gpt-4o", "gpt-4o", "gpt-3.5-turbo"),
    "gemini": ExperimentConfig("gemini-2.5-pro", "gemini-2.5-pro", "gemini-2.5-pro", "gemini-2.5-pro", "gemini-1.5-pro"),
    "mix1": ExperimentConfig("gpt-4o", "gemini-2.5-pro", "gpt-4o", "gpt-4o", "gpt-3.5-turbo"),
    "gpt4-no-calm": ExperimentConfig(
        "gpt-4", "gpt-4", "gpt-4", "gpt-4", "gpt-3.5-turbo", calm_feedback=False
    ),
}
