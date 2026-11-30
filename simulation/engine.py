from uuid import uuid4
from .state import TrialState, Message
from .emotion import EmotionModel
from .agents.caregiver import caregiver_reply
from .agents.effectiveness_evaluator import effectiveness
from .agents.elder import elder_reply
from .agents.task_judge import judge

async def run_trial(config, scenario, llm, seed=None):
    if config.max_turns < 1 or config.elder_context < 1:
        raise ValueError("Invalid experiment limits")
    state = TrialState(str(uuid4()))
    emotion = EmotionModel(seed)

    def record(speaker, content):
        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"Empty {speaker} response")
        state.dialogue.append(Message(speaker, content))
        state.events.append({
            "type": "speech", "speaker": speaker, "text": content, "turn": state.turn
        })

    stage = "opening"
    try:
        record("elder", scenario.initial_dialogue)
        for turn in range(1, config.max_turns + 1):
            state.turn = turn
            stage = "caregiver"
            record("caregiver", await caregiver_reply(llm, config, scenario, state))
            stage = "elder"
            state.emotion_history.append(emotion.sample())
            record("elder", await elder_reply(llm, config, scenario, state))
            state.total_turns += 1
            stage = "effectiveness"
            evaluation = await effectiveness(llm, config, state)
            state.evaluations.append(evaluation)
            stage = "judge"
            judgment = await judge(llm, config, scenario, state)
            state.judgments.append(judgment)
            weights = emotion.update(config.calm_feedback and evaluation["effective"])
            state.events.append({
                "type": "emotion_weights", "turn": turn, "weights": weights
            })
            if judgment["completed"]:
                state.status = "completed"
                break
            if turn == config.max_turns:
                state.status = "turn_limit"
                break
    except Exception as exc:
        state.status = "error"
        state.error_stage = stage
        state.error = f"{type(exc).__name__}: {exc}"
    return state
