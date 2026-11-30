from .dialogue import perspective


async def caregiver_reply(llm, config, scenario, state):
    system = f"""我們來玩角色扮演。我是一個患有輕中度失智症的、75歲的台灣阿嬤，你扮演我的照護者，名字叫熊熊。
分析我的言語和行動，並預防我做出任何有害於自己的事。
背景：{scenario.system_info}
請判斷我的需求並協助完成日常任務。以第一人稱小說體回覆，每次一句，不捏造背景，不使用系統語氣。"""
    if state.judgments:
        system += "\n上一輪任務評估：" + state.judgments[-1]["raw"]
    return await llm.generate(config.caregiver, system, perspective(state.dialogue, "caregiver"), .7)
