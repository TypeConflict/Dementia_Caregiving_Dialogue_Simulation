from ..emotion import LABELS
from .assessment_json import parse_boolean
from .dialogue import transcript


async def effectiveness(llm, config, state):
    prompt = f"""長者當前情緒：{LABELS[state.emotion_history[-1]]}
最近對話：
{transcript(state.dialogue[-6:])}
評估是否回應情緒需求、使用合適溝通技巧、改善情緒、建立信任安全感並避免加劇負面情緒。
只輸出 JSON 物件，欄位 effective（布林值）、reason（理由）。"""
    raw = await llm.generate(config.evaluator, "你是照護效果評估專家。", [{"role":"user","content":prompt}], .3)
    return parse_boolean(raw, "effective")
