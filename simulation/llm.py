import asyncio
import os
from typing import Protocol

class LLM(Protocol):
    async def generate(self, model: str, system: str, messages: list[dict], temperature: float) -> str: ...

class ModelRouter:
    def __init__(self):
        self.openai = None
        self.gemini = None

    async def generate(self, model, system, messages, temperature):
        if model.startswith("gemini-"):
            result = await asyncio.to_thread(self._gemini, model, system, messages, temperature)
        else:
            if self.openai is None:
                from openai import AsyncOpenAI
                self.openai = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])
            response = await self.openai.chat.completions.create(
                model=model, messages=[{"role": "system", "content": system}, *messages],
                temperature=temperature)
            result = response.choices[0].message.content
        if not result or not result.strip():
            raise ValueError(f"Empty model response: {model}")
        return result.strip()

    def _gemini(self, model, system, messages, temperature):
        from google import genai
        from google.genai import types
        if self.gemini is None:
            self.gemini = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        contents = [types.Content(role="model" if m["role"] == "assistant" else "user",
                                  parts=[types.Part.from_text(text=m["content"])])
                    for m in messages]
        response = self.gemini.models.generate_content(model=model, contents=contents,
            config=types.GenerateContentConfig(system_instruction=system, temperature=temperature))
        return response.text
