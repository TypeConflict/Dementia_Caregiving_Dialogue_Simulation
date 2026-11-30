# 失智照護對話模擬

這是一套用 Python 執行的研究模擬，使用大型語言模型扮演失智長者與照護者。專案提供六種日常照護情境，記錄兩人的對話，並分別評估照護任務是否完成、照護回覆是否有助於回應長者當下的情緒需求。

## 一次試跑會產生什麼？

以下節錄自 `gpt-4o` 的實際實驗結果。情境是長者想洗衣服，但找不到洗衣機。這次實驗在一輪對話後結束。

| 對話順序 | 角色 | 發言節錄 |
| --- | --- | --- |
| 情境開場 | 長者 | 「熊熊啊，洗衣機好像躲起來了。」 |
| 第 1 輪 | 照護者 | 「阿嬤，洗衣機在廚房旁邊的陽台上，我帶妳過去好嗎？」 |
| 第 1 輪 | 長者 | 「哦，原來在那裡啊，真是麻煩妳了，熊熊。」 |

| 結果 | 實驗紀錄 |
| --- | --- |
| 長者的抽樣情緒 | 困惑（`Confused`） |
| 任務判斷 | 完成。裁判依據長者理解洗衣機位置並接受協助的回應做出判斷。 |
| 照護效果 | 有效。評估器指出，照護者的語氣溫和，且提供了具體協助。 |
| 停止狀態 | `completed`，共 1 個完整輪次。 |

上表的兩項評估理由為模型輸出的摘要。原始 JSON 會保留完整敘述、評估理由和模型設定。情緒欄位記錄生成長者回覆時使用的抽樣條件。固定開場也會存進對話，輪次則以一則照護者回覆加上一則長者回覆計算。

## 實驗架構

```mermaid
flowchart TD
    S["情境、模型設定與隨機種子"] --> C["照護者回覆"]
    C --> E["抽樣情緒並生成長者回覆"]
    E --> V["Effectiveness Evaluator：評估照護效果"]
    V --> J["Task Judge：判斷任務是否完成"]
    J --> W["依照護效果與組別設定更新情緒權重"]
    W --> D{"任務完成或到達輪次上限？"}
    D -->|繼續，帶入裁判結果| C
    D -->|結束| O["保存試次 JSON"]
    F["執行錯誤：保留部分對話與失敗階段"] --> O
    O --> A["按協定、組別、情境彙整"]
    H["歷史試次 JSON"] --> A
```

照護者收到完整對話及上一輪裁判結果，長者則根據近期對話、情境背景與抽樣情緒回覆。Task Judge 使用完整對話與情境目標。Effectiveness Evaluator 使用近期對話與當輪情緒，在啟用 Calm 回饋的組別中，正向評估會提高後續抽到 Calm 的機率。

| 程式位置 | 職責 |
| --- | --- |
| [照護者](simulation/agents/caregiver.py)、[長者](simulation/agents/elder.py) | 各自組裝角色提示詞並生成回覆。 |
| [Task Judge](simulation/agents/task_judge.py)、[Effectiveness Evaluator](simulation/agents/effectiveness_evaluator.py) | 各自組裝評估內容並解析模型判斷。 |
| [模型組別](simulation/config.py)、[模型介接](simulation/llm.py) | `--group` 選擇四個角色的模型組合，模型介接負責呼叫相應服務。 |
| [輪次控制](simulation/engine.py)、[批次執行](simulation/runner.py) | 安排角色呼叫、更新情緒及判斷停止條件，再保存試次。 |

## 快速開始

從專案根目錄使用 Python 3.10 或更新版本。單元測試使用固定模型回應，可以離線執行。

```powershell
python -m unittest discover -s tests -v
```

安裝依賴、在目前的終端機設定 `OPENAI_API_KEY`，再執行一次洗衣機情境。實際模型呼叫可能產生費用。

```powershell
python -m pip install -r requirements.txt
$smoke = Join-Path $env:TEMP ("caregiving-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $smoke | Out-Null
Copy-Item scenarios/scenario_2.json $smoke
python -m simulation.runner --group gpt4o --scenarios $smoke --repetitions 1 --seed 42 --output runs/smoke
```

終端機會印出 JSON 路徑與停止狀態。若要執行完整情境集，以下指令會將六個情境各跑三次，每次最多 20 輪，再與歷史資料一起分組彙整。

```powershell
python -m simulation.runner --group gpt4o --seed 42
python -m simulation.analysis results runs/revised
```

可用組別為 `gpt4`、`gpt4o`、`gemini`、`mix1` 與 `gpt4-no-calm`。Gemini 組使用 `GEMINI_API_KEY`，混合組需要兩家服務的金鑰。各組的角色模型與參數見 [實驗協定](PROTOCOL.md#protocol-audit)。

## 資料與結果的解讀

- [`scenarios/`](scenarios) 收錄六個情境的開場、角色背景與照護任務。
- [`results/`](results) 收錄碩論的 72 份歷史紀錄與原始圖表。
- [`simulation/`](simulation) 包含試次執行與分析程式。新版試次預設寫入 `runs/revised/`。

若只想查看碩論試次的統計，可在專案根目錄直接執行 `python -m simulation.analysis results`。

分析結果會依協定、模型組別及情境分組。成功率以正常結束的試次為分母，執行錯誤另計。歷史協定與新版的提示詞、上下文視窗、裁判時點、輪次計數與情緒權重不同，解讀結果時應保留協定標籤。隨機種子控制本地情緒抽樣，模型回覆仍可能隨呼叫而變化。
