import json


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
