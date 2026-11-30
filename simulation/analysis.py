import argparse
import json
from collections import defaultdict
from pathlib import Path


def read_trials(folder):
    folder = Path(folder)
    if not folder.is_dir():
        raise ValueError(f"Trial directory does not exist: {folder}")
    for path in sorted(folder.rglob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if data.get("protocol") in {"revised-v1", "revised-v2"}:
            scenario = "scenario_" + data["scenario"]["scenario_id"]
            cohort = f'{data["protocol"]}/{data["group"]}'
            completed = None if data["status"] == "error" else data["completed"]
            turns = data.get("total_turns", data["turn"])
        elif {"scenario_name", "completed", "total_turns", "emotion_history"} <= data.keys():
            scenario = Path(data["scenario_name"]).stem
            cohort = "historical/" + path.stem.split("-scenario_", 1)[0]
            completed = data["completed"]
            turns = data["total_turns"]
        else:
            continue
        yield {
            "cohort": cohort, "scenario": scenario, "completed": completed,
            "stored_turns": turns, "emotions": data["emotion_history"],
        }


def summarize(trials):
    groups = defaultdict(list)
    for trial in trials:
        groups[trial["cohort"], trial["scenario"]].append(trial)
    for (cohort, scenario), group in sorted(groups.items()):
        success = sum(trial["completed"] is True for trial in group)
        failure = sum(trial["completed"] is False for trial in group)
        turns = [trial["stored_turns"] for trial in group if trial["completed"] is not None]
        yield {
            "cohort": cohort, "scenario": scenario, "success": success, "failure": failure,
            "error": len(group) - success - failure,
            "success_rate": success / len(turns) if turns else None,
            "mean_stored_turns": sum(turns) / len(turns) if turns else None,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folders", nargs="+")
    args = parser.parse_args()
    print(json.dumps(list(summarize(
        trial for folder in args.folders for trial in read_trials(folder)
    )), ensure_ascii=False, indent=2))
