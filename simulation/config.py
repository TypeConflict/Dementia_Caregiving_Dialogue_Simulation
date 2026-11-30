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

def single_model(model, *, calm_feedback=True):
    return ExperimentConfig(model, model, model, model, calm_feedback=calm_feedback)


# Presets for new trials. Historical model assignments are documented in PROTOCOL.md.
CONFIGS = {
    "gpt4": single_model("gpt-4"),
    "gpt4o": single_model("gpt-4o"),
    "gemini": single_model("gemini-2.5-pro"),
    "mix1": ExperimentConfig(
        caregiver="gpt-4o",
        elder="gemini-2.5-pro",
        judge="gpt-4o",
        evaluator="gpt-4o",
    ),
    "gpt4-no-calm": single_model("gpt-4", calm_feedback=False),
}
