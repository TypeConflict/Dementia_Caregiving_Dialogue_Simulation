import json
from .agents import transcript
from .emotion import LABELS

def parse_model_json(raw):
    text = raw.strip()
    if text.startswith(("```json\n", "```\n")) and text.endswith("```"):
        text = text.split("\n", 1)[1][:-3]
    return json.loads(text)


def parse_boolean(raw, key):
    data = parse_model_json(raw)
    if not isinstance(data, dict) or type(data.get(key)) is not bool:
        raise ValueError(f"Expected boolean field: {key}")
    return {**data, "raw": raw}

async def judge(llm, config, scenario, state):
    prompt = f"""任務背景：{scenario.system_info}
任務目標：{scenario.target_info}
對話：
{transcript(state.dialogue)}
只有長者明確接受、配合、理解或實際行動才算完成；仍拒絕、困惑、抗拒或未行動則未完成。
只輸出 JSON 物件，欄位 completed（布林值）、reason（理由）、suggestion（下一步建議）。"""
    raw = await llm.generate(config.judge, "你是嚴格的任務裁判。", [{"role":"user","content":prompt}], .3)
    return parse_boolean(raw, "completed")

async def effectiveness(llm, config, state):
    prompt = f"""長者當前情緒：{LABELS[state.emotion_history[-1]]}
最近對話：
{transcript(state.dialogue[-6:])}
評估是否回應情緒需求、使用合適溝通技巧、改善情緒、建立信任安全感並避免加劇負面情緒。
只輸出 JSON 物件，欄位 effective（布林值）、reason（理由）。"""
    raw = await llm.generate(config.evaluator, "你是照護效果評估專家。", [{"role":"user","content":prompt}], .3)
    return parse_boolean(raw, "effective")
