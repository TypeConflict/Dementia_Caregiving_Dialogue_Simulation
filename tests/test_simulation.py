import unittest
from dataclasses import replace
from simulation.config import CONFIGS
from simulation.state import Scenario, Message
from simulation.emotion import EmotionModel
from simulation.agents import perspective
from simulation.engine import run_trial

class FakeLLM:
    def __init__(self, complete):
        self.complete = complete
        self.calls = []
    async def generate(self, model, system, messages, temperature):
        self.calls.append(system)
        if "任務裁判" in system:
            return '{"completed":' + str(self.complete).lower() + ',"reason":"test"}'
        if "評估專家" in system:
            return '{"effective":true,"reason":"test"}'
        return "測試對話"

class SimulationTests(unittest.IsolatedAsyncioTestCase):
    def test_emotions(self):
        model = EmotionModel(42)
        for _ in range(30):
            weights = model.update(True)
            self.assertAlmostEqual(sum(weights.values()), 1)
            self.assertTrue(all(0 <= v <= 1.000000001 for v in weights.values()))
        self.assertAlmostEqual(weights["Calm"], 1)
    def test_perspective(self):
        messages = [Message("elder","a"), Message("caregiver","b")]
        self.assertEqual([m["role"] for m in perspective(messages,"elder")], ["assistant","user"])
    async def test_completion(self):
        scenario = Scenario("1","background","goal","role","hello")
        llm = FakeLLM(True)
        result = await run_trial(CONFIGS["gpt4"], scenario, llm, 42)
        self.assertEqual(result.status,"completed")
        self.assertEqual(result.turn,1)
        self.assertEqual(len(result.dialogue),3)
        self.assertEqual(len(llm.calls),4)
    async def test_limit(self):
        scenario = Scenario("1","background","goal","role","hello")
        result = await run_trial(replace(CONFIGS["gpt4"], max_turns=2), scenario, FakeLLM(False),42)
        self.assertEqual(result.status,"turn_limit")
        self.assertEqual(len(result.judgments),2)
        self.assertEqual(len(result.dialogue),5)

class TrialRegressionTests(unittest.IsolatedAsyncioTestCase):
    async def test_failed_elder_preserves_partial_dialogue(self):
        class FailingElder:
            async def generate(self, model, system, messages, temperature):
                if temperature == .8:
                    return " "
                return "caregiver reply"

        scenario = Scenario("1", "background", "goal", "role", "hello")
        result = await run_trial(CONFIGS["gpt4"], scenario, FailingElder(), 42)
        self.assertEqual((result.status, result.error_stage), ("error", "elder"))
        self.assertEqual((result.turn, result.total_turns), (1, 0))
        self.assertEqual([m.speaker for m in result.dialogue], ["elder", "caregiver"])

    async def test_final_judgment_counts_and_no_calm_keeps_weights(self):
        class FinalTurnLLM(FakeLLM):
            async def generate(self, model, system, messages, temperature):
                if "任務裁判" in system:
                    self.complete = messages[0]["content"].count("長者：") == 3
                return await super().generate(model, system, messages, temperature)

        scenario = Scenario("1", "background", "goal", "role", "hello")
        config = replace(CONFIGS["gpt4-no-calm"], max_turns=2)
        llm = FinalTurnLLM(False)
        result = await run_trial(config, scenario, llm, 42)
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.total_turns, 2)
        self.assertEqual(len(result.emotion_history), 2)
        self.assertEqual(len(result.evaluations), 2)
        self.assertEqual(len(result.judgments), 2)
        self.assertEqual([e["weights"]["Calm"] for e in result.events
                          if e["type"] == "emotion_weights"], [0, 0])

    async def test_vis_failure_does_not_change_outcome(self):
        class BrokenBridge:
            def publish(self, event):
                raise OSError("UDP unavailable")

        scenario = Scenario("1", "background", "goal", "role", "hello")
        result = await run_trial(CONFIGS["gpt4"], scenario, FakeLLM(True), 42, BrokenBridge())
        self.assertEqual(result.status, "completed")
        self.assertTrue(any(e["type"] == "bridge_error" for e in result.events))
        self.assertTrue(any(e["type"] == "action_error" for e in result.events))
