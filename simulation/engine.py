from uuid import uuid4
from .state import TrialState, Message
from .emotion import EmotionModel
from .agents import caregiver_reply, elder_reply
from .evaluation import judge, effectiveness
from .environment import extract_actions

async def run_trial(config, scenario, llm, seed=None, bridge=None):
    if config.max_turns < 1 or config.elder_context < 1:
        raise ValueError("Invalid experiment limits")
    state = TrialState(str(uuid4()))
    emotion = EmotionModel(seed)

    def emit(event):
        state.events.append(event)
        if bridge is not None:
            try:
                bridge.publish({**event, "trial_id": state.trial_id})
            except OSError as exc:
                state.events.append({"type":"bridge_error", "error":str(exc)})

    async def record(speaker, content):
        if not isinstance(content, str) or not content.strip():
            raise ValueError(f"Empty {speaker} response")
        message = Message(speaker, content)
        state.dialogue.append(message)
        emit({"type":"speech", "speaker":speaker, "text":content, "turn":state.turn})
        if bridge is not None:
            try:
                for obj in await extract_actions(llm, config, message):
                    emit({"type":"goto", "speaker":speaker, "object":obj, "turn":state.turn})
            except Exception as exc:
                state.events.append({"type":"action_error","error":str(exc)})

    stage = "opening"
    try:
        emit({"type":"reset"})
        await record("elder", scenario.initial_dialogue)
        for turn in range(1, config.max_turns + 1):
            state.turn = turn
            stage = "caregiver"
            await record("caregiver", await caregiver_reply(llm, config, scenario, state))
            stage = "elder"
            state.emotion_history.append(emotion.sample())
            await record("elder", await elder_reply(llm, config, scenario, state))
            state.total_turns += 1
            stage = "effectiveness"
            evaluation = await effectiveness(llm, config, state)
            state.evaluations.append(evaluation)
            stage = "judge"
            judgment = await judge(llm, config, scenario, state)
            state.judgments.append(judgment)
            weights = emotion.update(config.calm_feedback and evaluation["effective"])
            state.events.append({"type":"emotion_weights","turn":turn,"weights":weights})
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
