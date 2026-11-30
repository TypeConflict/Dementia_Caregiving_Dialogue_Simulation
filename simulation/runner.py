import argparse
import asyncio
import json
from dataclasses import asdict, replace
from pathlib import Path
from tempfile import NamedTemporaryFile
from .config import CONFIGS
from .state import Scenario
from .llm import ModelRouter
from .engine import run_trial
from .environment import GodotBridge

def save_result(target, result):
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    with NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
        source = Path(temporary.name)
    try:
        source.write_text(payload, encoding="utf-8")
        source.replace(target)
    finally:
        source.unlink(missing_ok=True)


async def main(args, llm=None):
    scenarios = sorted(Path(args.scenarios).glob("scenario_*.json"))
    if not scenarios or args.repetitions < 1:
        raise ValueError("Select at least one scenario and one repetition")
    scenarios = [(path, Scenario.load(path)) for path in scenarios]
    config = CONFIGS[args.group]
    if args.detector_model:
        config = replace(config, detector=args.detector_model)
    if llm is None:
        llm = ModelRouter()
    bridge = GodotBridge() if args.godot else None
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    had_errors = False
    for path, scenario in scenarios:
        for repetition in range(1, args.repetitions + 1):
            seed = None if args.seed is None else args.seed + int(scenario.scenario_id) * 1000 + repetition
            state = await run_trial(config, scenario, llm, seed, bridge)
            result = {**asdict(state), "protocol":"revised-v2", "group":args.group,
                      "config":asdict(config), "scenario":asdict(scenario), "seed":seed,
                      "repetition":repetition,
                      "completed":None if state.status == "error" else state.status == "completed"}
            target = output / f"{args.group}-{path.stem}-{repetition}-{state.trial_id}.json"
            save_result(target, result)
            print(target, state.status)
            had_errors |= state.status == "error"
    return int(had_errors)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--group", choices=CONFIGS, required=True)
    parser.add_argument("--scenarios", default="scenarios")
    parser.add_argument("--output", default="runs/revised")
    parser.add_argument("--repetitions", type=int, default=3)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--godot", action="store_true")
    parser.add_argument("--detector-model", help="Override the Godot visual action model")
    raise SystemExit(asyncio.run(main(parser.parse_args())))
