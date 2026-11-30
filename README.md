# 碩論照護對話模擬

本專案使用大型語言模型模擬失智長者與照護者在六個日常情境中的對話。Plan A 整理碩論的 Python 實驗流程，涵蓋對話生成、任務判斷、照護效果評估、情緒抽樣與結果分析。歷史資料收錄於 [`results/`](results)，包含 72 份試次和原始圖表。

## 實驗流程

每個試次以情境 JSON 的固定開場開始。每輪由照護者回覆，再由長者依情境與當輪抽樣情緒回覆。

```mermaid
flowchart TD
    S["情境 JSON、模型設定與種子"] --> R["Python runner 初始化試次"]
    R --> C["照護者回覆"]
    C --> E["抽樣情緒，生成長者回覆"]
    E --> V["Effectiveness Evaluator 評估照護效果"]
    V --> J["Task Judge 判定任務完成"]
    J --> W["啟用 Calm 回饋時更新情緒權重"]
    W --> D{"任務完成或達到輪次上限？"}
    D -->|否，帶入裁判結果| C
    W -. 供下一輪抽樣 .-> E
    D -->|是| O["儲存新版試次 JSON"]
    R -. 試次執行失敗 .-> F["保留部分對話與錯誤階段"]
    F --> O
    O --> A["分析器按協定、組別與情境彙整"]
    H["歷史試次 JSON"] --> A
```

- **Effectiveness Evaluator** 根據近期對話評估照護回覆的效果。在啟用 Calm 回饋的設定中，正向評估會提高後續抽到 Calm 的機率。
- **Task Judge** 根據完整對話與情境任務判定是否完成，並給出理由與建議。裁判會評估最後一輪，未完成時的判斷結果會提供給下一輪照護者。
- 任務完成、達到輪次上限或執行出錯時，試次各自保存為 JSON。出錯時會保留已生成的對話與失敗階段。

## 測試與執行

使用 Python 3.10 或更新版本，從專案根目錄執行。單元測試使用替代模型回應，不需要 API 金鑰。

```powershell
python -m unittest discover -s tests -v
python -m pip install -r requirements-revised.txt
```

即時試跑會呼叫模型並可能產生費用。先在目前的終端機設定 `OPENAI_API_KEY`，再用以下指令跑一次洗衣機情境：

```powershell
$smoke = Join-Path $env:TEMP ("caregiving-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $smoke | Out-Null
Copy-Item scenarios/scenario_2.json $smoke
python -m simulation.runner --group gpt4o --scenarios $smoke --repetitions 1 --seed 42 --output runs/smoke
```

若要執行完整情境集，預設是六個情境各跑三次，每次最多 20 輪：

```powershell
python -m simulation.runner --group gpt4o --seed 42
python -m simulation.analysis results runs/revised
```

可用組別包括 `gpt4`、`gpt4o`、`gemini`、`mix1` 和 `gpt4-no-calm`。Gemini 模型使用 `GEMINI_API_KEY`，混合組同時需要兩家服務的金鑰。各組的角色模型與歷史差異見 [實驗協定核對](REFACTOR.md#protocol-audit)。

## 結果與驗證

新版結果預設寫入 `runs/revised/`，包含角色對話、情緒、兩項評估、模型設定和停止狀態。`total_turns` 計算完成的照護者與長者回覆組合。分析工具按協定、組別與情境分組，執行錯誤另列，成功率以正常結束的試次為分母。

歷史資料來自原始碩論協定。新版提示詞、對話視窗、裁判時點、輪次計數與情緒權重有調整。比較時請保留各自的協定標籤。隨機種子控制本地情緒抽樣，API 模型的文字輸出仍可能不同。

Plan A 已通過離線回歸測試，涵蓋最後一輪裁判、情緒權重、部分失敗保存及歷史資料讀取。真實 `gpt-4o` 洗衣機情境已完成一次以上，結果包含對話、任務判斷和效果評估。其他模型組及完整批次仍待即時驗證。

## 附錄與後續研究

碩論附錄的 Godot 視覺原型留待獨立專案。本版的實驗與分析只需要 Python。Godot 原型的互動視窗驗收、環境互動，以及 Task Judge 和 Effectiveness Evaluator 之間的討論機制，留待 Plan B 在獨立 repo 研究。

四支歷史實驗腳本的金鑰改從環境變數讀取。
