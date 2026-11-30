from .emotion import LABELS

def perspective(dialogue, speaker):
    return [{"role": "assistant" if m.speaker == speaker else "user", "content": m.content}
            for m in dialogue]

def transcript(dialogue):
    return "\n".join(f"{'長者' if m.speaker == 'elder' else '照護者'}：{m.content}" for m in dialogue)

async def caregiver_reply(llm, config, scenario, state):
    system = f"""我們來玩角色扮演。我是一個患有輕中度失智症的、75歲的台灣阿嬤，你扮演我的照護者，名字叫熊熊。
分析我的言語和行動，並預防我做出任何有害於自己的事。
背景：{scenario.system_info}
請判斷我的需求並協助完成日常任務。以第一人稱小說體回覆，每次一句，不捏造背景，不使用系統語氣。"""
    if state.judgments:
        system += "\n上一輪任務評估：" + state.judgments[-1]["raw"]
    return await llm.generate(config.caregiver, system, perspective(state.dialogue, "caregiver"), .7)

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
