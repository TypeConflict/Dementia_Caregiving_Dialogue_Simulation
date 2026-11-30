# Dementia Caregiving Dialogue Simulation

This Python research simulation uses large language models to play an older adult with dementia and a caregiver. It records their conversations across six everyday caregiving scenarios and assesses two outcomes separately. The Task Judge determines whether the caregiving task was completed, and the Effectiveness Evaluator assesses how well the caregiver responded to the older adult's emotional needs.

## What Does a Trial Produce?

This translated excerpt comes from a `gpt-4o` trial. The older adult wants to do laundry but cannot find the washing machine. The trial ends after one exchange.

| Dialogue step | Speaker | Excerpt |
| --- | --- | --- |
| Opening line | Older adult | “Bear, I think the washing machine is hiding.” |
| Exchange 1 | Caregiver | “Grandma, the washing machine is on the balcony next to the kitchen. Would you like me to take you there?” |
| Exchange 1 | Older adult | “Oh, so that's where it is. Thanks for helping me, Bear.” |

| Outcome | Trial record |
| --- | --- |
| Sampled emotion | `Confused` |
| Task judgment | Complete. The older adult understood where the washing machine was and accepted help. |
| Caregiving effectiveness | Effective. The caregiver spoke gently and offered concrete help. |
| Final status | `completed` after one full exchange. |

The table summarizes the models' assessment rationales. The trial JSON stores the full dialogue, assessment rationales, and model settings. The emotion field records the sampled emotion used to generate the older adult's reply. The dialogue includes the fixed opening line. Each complete exchange consists of one caregiver reply and one older adult reply.

## Experiment Workflow

```mermaid
flowchart TD
    S["Scenario, model settings, and random seed"] --> C["Generate caregiver reply"]
    C --> E["Sample an emotion and generate the older adult's reply"]
    E --> V["Assess caregiving effectiveness"]
    V --> J["Judge task completion"]
    J --> W["Update emotion weights using the assessment and group settings"]
    W --> D{"Task complete or exchange limit reached?"}
    D -->|Continue with the judgment| C
    D -->|Finish| O["Save trial JSON"]
    F["On error, record the partial dialogue and failure stage"] --> O
    O --> A["Summarize by protocol, group, and scenario"]
    H["Historical trial JSON"] --> A
```

The caregiver receives the full dialogue and the previous exchange's task judgment. The older adult responds using recent dialogue, scenario background, and the sampled emotion. The Task Judge uses the full dialogue and the scenario goal. The Effectiveness Evaluator uses recent dialogue and the current emotion. For groups with Calm feedback enabled, a positive assessment raises the probability of sampling `Calm` in later exchanges.

| Module | Responsibility |
| --- | --- |
| [Caregiver](simulation/agents/caregiver.py) and [older adult](simulation/agents/elder.py) | Build role prompts and generate replies. |
| [Task Judge](simulation/agents/task_judge.py) and [Effectiveness Evaluator](simulation/agents/effectiveness_evaluator.py) | Build assessment prompts and parse model judgments. |
| [Model groups](simulation/config.py) and [model routing](simulation/llm.py) | The `--group` option selects the models for all four roles. The router calls the corresponding providers. |
| [Trial engine](simulation/engine.py) and [batch runner](simulation/runner.py) | Run each exchange, update emotion weights, check stop conditions, and save trials. |

## Quick Start

Run these commands from the repository root with Python 3.10 or later. The tests use fixed model responses and can run offline.

```powershell
python -m unittest discover -s tests -v
```

Install the dependencies and set `OPENAI_API_KEY` in your current PowerShell session to run one trial of the washing machine scenario. Live model calls may incur charges.

```powershell
python -m pip install -r requirements.txt
$smoke = Join-Path $env:TEMP ("caregiving-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $smoke | Out-Null
Copy-Item scenarios/scenario_2.json $smoke
python -m simulation.runner --group gpt4o --scenarios $smoke --repetitions 1 --seed 42 --output runs/smoke
```

The runner prints the JSON path and final status. The commands below run all six scenarios three times each, with up to 20 exchanges per trial, and summarize the new and historical trials together.

```powershell
python -m simulation.runner --group gpt4o --seed 42
python -m simulation.analysis results runs/revised
```

Available groups are `gpt4`, `gpt4o`, `gemini`, `mix1`, and `gpt4-no-calm`. The Gemini group uses `GEMINI_API_KEY`. The mixed group requires keys for both providers. Model assignments and parameters are listed in the [experiment protocol](PROTOCOL.md#protocol-audit).

## Data and Result Interpretation

- [`scenarios/`](scenarios) contains the opening lines, character backgrounds, and caregiving tasks for the six scenarios.
- [`results/`](results) contains the 72 historical thesis trial records and original figures.
- [`simulation/`](simulation) contains the trial runner and analysis code. The runner writes new trials to `runs/revised/` by default.

To summarize the historical thesis trials on their own, run `python -m simulation.analysis results` from the repository root.

The analysis groups results by protocol, model group, and scenario. The success rate uses trials that ended without an execution error as its denominator. Execution errors are counted separately. Keep the protocol labels when interpreting results because the historical and revised protocols use different prompts, context windows, judgment timing, exchange counts, and emotion weights. The random seed controls local emotion sampling. Model replies may vary across calls.

For more details, you can see my thesis: http://tdr.lib.ntu.edu.tw/jspui/handle/123456789/104116
