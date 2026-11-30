from ..emotion import LABELS
from .dialogue import perspective, transcript


async def elder_reply(llm, config, scenario, state):
    emotion = state.emotion_history[-1]
    system = f"""你是75歲、有中度失智表現的台灣阿嬤。照護者叫熊熊。
背景：{scenario.elder_role_info}
當前情緒：{LABELS[emotion]}（{emotion}）。
以第一人稱小說體自然回應，每次一句。"""
    recent = state.dialogue[-config.elder_context:]
    messages = perspective(recent, "elder")
    if config.elder.startswith("gemini-"):
        messages = [{"role": "user", "content": transcript(recent)}]
    return await llm.generate(config.elder, system, messages, .8)
