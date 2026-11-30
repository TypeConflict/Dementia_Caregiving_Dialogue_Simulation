import json
import socket
from .evaluation import parse_model_json

OBJECTS = ("廚房檯面","收納櫃","洗衣機","餐桌組合","沙發","床","浴缸","浴室洗手槽","馬桶","小茶几","衣櫃","書桌","Home")

async def extract_actions(llm, config, message):
    prompt = (
        f"可用物件：{', '.join(OBJECTS)}。\n"
        "只輸出 JSON 字串陣列。每個值必須逐字使用清單中的物件名稱，"
        "而且角色必須明確前往或操作該物件。只提及、找不到或不在清單中的目的地都不算。"
        '例如「我走向洗衣機」輸出 ["洗衣機"]。沒有符合的物件時輸出 []。\n'
        f"{message.content}"
    )
    raw = await llm.generate(config.detector, "你是行為擷取模組。", [{"role":"user","content":prompt}], .1)
    items = parse_model_json(raw)
    if not isinstance(items, list) or any(not isinstance(x, str) or x not in OBJECTS for x in items):
        raise ValueError("Invalid action list")
    return list(dict.fromkeys(items))

class GodotBridge:
    def __init__(self, host="127.0.0.1", port=8080):
        self.address = (host, port)
    def publish(self, event):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.sendto(json.dumps(event, ensure_ascii=False).encode(), self.address)
