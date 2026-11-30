from dataclasses import dataclass

@dataclass(frozen=True)
class ExperimentConfig:
    caregiver: str
    elder: str
    judge: str
    evaluator: str
    max_turns: int = 20
    elder_context: int = 6
    calm_feedback: bool = True

# Presets for new trials. Historical model assignments are documented in REFACTOR.md.
CONFIGS = {
    "gpt4": ExperimentConfig("gpt-4", "gpt-4", "gpt-4", "gpt-4"),
    "gpt4o": ExperimentConfig("gpt-4o", "gpt-4o", "gpt-4o", "gpt-4o"),
    "gemini": ExperimentConfig("gemini-2.5-pro", "gemini-2.5-pro", "gemini-2.5-pro", "gemini-2.5-pro"),
    "mix1": ExperimentConfig("gpt-4o", "gemini-2.5-pro", "gpt-4o", "gpt-4o"),
    "gpt4-no-calm": ExperimentConfig(
        "gpt-4", "gpt-4", "gpt-4", "gpt-4", calm_feedback=False
    ),
}
