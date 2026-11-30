import io
import json
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from simulation.analysis import read_trials, summarize
from simulation.runner import main


ROOT = Path(__file__).resolve().parents[1]


class BatchTests(unittest.IsolatedAsyncioTestCase):
    async def test_batch_saves_success_and_error_and_reads_historical_cohorts(self):
        class FakeLLM:
            async def generate(self, model, system, messages, temperature):
                if "scenario failure" in str(messages):
                    raise RuntimeError("offline failure")
                if temperature == .3:
                    return '```json\n{"effective": true, "completed": true}\n```'
                return "reply"

        with TemporaryDirectory() as folder:
            root = Path(folder)
            scenarios = root / "scenarios"
            scenarios.mkdir()
            for number in (1, 2):
                scenario = json.loads((ROOT / "scenarios" / f"scenario_{number}.json").read_text(encoding="utf-8"))
                if number == 2:
                    scenario["initial_dialogue"] = "scenario failure"
                (scenarios / f"scenario_{number}.json").write_text(json.dumps(scenario))
            output = root / "output"
            args = Namespace(group="gpt4", scenarios=scenarios, repetitions=1,
                             seed=42, godot=False, output=output, detector_model="gpt-4o")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(await main(args, FakeLLM()), 1)
                self.assertEqual(await main(args, FakeLLM()), 1)
            self.assertEqual(len(list(output.iterdir())), 4)
            for path in output.iterdir():
                config = json.loads(path.read_text(encoding="utf-8"))["config"]
                self.assertEqual(config["detector"], "gpt-4o")
                self.assertEqual(config["caregiver"], "gpt-4")
            revised = list(read_trials(output))
            summary = list(summarize(revised))
            self.assertEqual(summary[0]["success"], 2)
            self.assertEqual(summary[0]["mean_stored_turns"], 1)
            self.assertEqual(summary[1]["error"], 2)
            self.assertIsNone(summary[1]["success_rate"])
            historical = list(read_trials(ROOT / "results"))
            self.assertEqual(len(historical), 72)
            self.assertEqual(len(list(summarize(historical + revised))), 26)

    def test_reads_v1_error_flag_and_turn_count(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "old.json"
            data = {"protocol": "revised-v1", "group": "mix1",
                    "scenario": {"scenario_id": "2"}, "status": "error",
                    "completed": False, "turn": 3, "emotion_history": ["Angry"]}
            path.write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(list(read_trials(folder)), [{
                "cohort": "revised-v1/mix1", "scenario": "scenario_2",
                "completed": None, "stored_turns": 3, "emotions": ["Angry"],
            }])
