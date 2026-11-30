def perspective(dialogue, speaker):
    return [{"role": "assistant" if m.speaker == speaker else "user", "content": m.content}
            for m in dialogue]


def transcript(dialogue):
    return "\n".join(f"{'長者' if m.speaker == 'elder' else '照護者'}：{m.content}" for m in dialogue)
