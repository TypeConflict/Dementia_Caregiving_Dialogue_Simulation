from .assessment_json import parse_boolean
from .dialogue import transcript


async def judge(llm, config, scenario, state):
    prompt = f"""任務背景：{scenario.system_info}
任務目標：{scenario.target_info}
對話：
{transcript(state.dialogue)}
只有長者明確接受、配合、理解或實際行動才算完成；仍拒絕、困惑、抗拒或未行動則未完成。
只輸出 JSON 物件，欄位 completed（布林值）、reason（理由）、suggestion（下一步建議）。"""
    raw = await llm.generate(config.judge, "你是嚴格的任務裁判。", [{"role":"user","content":prompt}], .3)
    return parse_boolean(raw, "completed")
