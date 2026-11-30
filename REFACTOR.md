# Plan A | Revised experiment core

This project preserves the historical experiment and analysis logic, the six scenarios, the 72 trial JSON files and the original figures. The historical experiment entry points read credentials from environment variables. Use `simulation` for revised trials.

## Run and analyze

```sh
python -m pip install -r requirements-revised.txt
python -m unittest discover -s tests -v
python -m simulation.runner --group mix1 --seed 42
python -m simulation.analysis results runs/revised
```

Set `OPENAI_API_KEY` or `GEMINI_API_KEY` for the selected models. The presets retain the audited model IDs where source code is available. Provider access and availability still need live verification. The offline tests use substitutes for model responses.

The default batch runs each scenario three times with up to 20 exchanges per trial. Each exchange contains one caregiver reply and one elder reply. The fixed scenario opener is outside this count. The runner saves every returned trial, including partial dialogue and the stage of a model or parsing failure, to a uniquely named UTF-8 file under `runs/revised`. It publishes each file after writing the complete JSON and exits with status 1 if any trial errored. `turn` is the last attempted turn, `total_turns` counts complete exchanges, and an emotion in a failed elder turn records the input presented to that model.

The analysis command reads historical JSON files (including nested Mix1 files), revised-v1 files and revised-v2 files from this implementation. It groups by protocol, preset and scenario, counts errors separately and excludes them from success-rate and mean-turn denominators. Mean stored turns use each source's counting convention. Historical totals and emotional sequences retain the original scripts' conventions.

## Protocol audit

| Group | Historical source on main | Historical elder context | Revised model IDs (caregiver / elder / judge / evaluator / visual detector) |
| --- | --- | --- | --- |
| gpt4 | experiment_all_gpt.py | Up to six prior dialogue messages plus the current caregiver reply, in a text prompt | gpt-4 / gpt-4 / gpt-4 / gpt-4 / gpt-3.5-turbo |
| gpt4o | GPT-4o result cohort, with no dedicated all-GPT-4o script on main | Exact generation settings unverified | gpt-4o / gpt-4o / gpt-4o / gpt-4o / gpt-3.5-turbo |
| gemini | experiment_all_gemini.py | Up to four dialogue messages including the current caregiver reply, wrapped in a role-play prompt | gemini-2.5-pro / gemini-2.5-pro / gemini-2.5-pro / gemini-2.5-pro / gemini-1.5-pro |
| mix1 | experiment_all_mix_1.py | Full preceding dialogue passed to Gemini chat plus the current caregiver reply in the prompt. Historical elder temperature was implicit. | gpt-4o / gemini-2.5-pro / gpt-4o / gpt-4o / gpt-3.5-turbo |
| gpt4-no-calm | experiment_without_calm.py | Same window as experiment_all_gpt.py | Same IDs as gpt4. This is a revised control with fixed weights. The historical script named without_calm still invokes the Calm adjustment. |

The revised caregiver uses the full dialogue and receives the previous Task Judge result in its system prompt. Historically the GPT and Mix scripts updated the system prompt with the judge's prose, while Gemini appended a user instruction. Revised elder prompts use at most six messages including the current caregiver reply. Gemini elder receives a single transcript with explicit speaker labels in revised-v2. Revised temperatures are 0.7 for caregiver, 0.8 for elder, 0.3 for both assessments and 0.1 for visual action detection.

The historical judge used prose fields and classified completion by string match at the start of the next turn. It could miss the final exchange and generate an extra unsaved caregiver reply. GPT and Mix judge formatting could also shift speaker labels. Revised scoring uses the full labeled transcript including the fixed opening, checks each complete exchange through the limit, and accepts JSON with a boolean decision (including a Markdown fence). Effectiveness is a separate call over the last six dialogue messages and the current controlled emotion. Historical GPT fed earlier context plus the two replies explicitly, while Gemini and Mix used different window formats.

Historical emotional weights used a fixed deduction from each non-Calm emotion and could become negative. The revised engine keeps independent per-trial weights and a seeded RNG, transfers up to 0.1 probability mass toward Calm on a positive assessment, and saturates at 1. The fixed opening text is independent of this sampling. The revised engine draws at the elder generation stage and omits the unused terminal draw. These changes can affect success rates and emotion trajectories.

## Appendix prototype

The Godot room, assets, and scene test belong to the appendix prototype.
Plan A runs with Python. The optional UDP sender remains available for
compatibility with the appendix prototype. Further Godot work belongs to Plan B.
