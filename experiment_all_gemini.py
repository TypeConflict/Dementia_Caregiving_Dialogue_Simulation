# 歷史實驗腳本，供查閱原始研究流程。新版實驗入口為 python -m simulation.runner。

import google.generativeai as genai
import time
import json
from datetime import datetime
import os
import asyncio
import random
import glob


# 執行前請在終端機設定 GEMINI_API_KEY 環境變數。
genai.configure(api_key=os.environ["GEMINI_API_KEY"])

CHAT_MODEL = genai.GenerativeModel('gemini-2.5-pro')
JUDGE_MODEL = genai.GenerativeModel('gemini-2.5-pro')
EVALUATION_MODEL = genai.GenerativeModel('gemini-2.5-pro')

EMOTIONS = ["Forgetful", "Confused", "Angry", "Disengaged", "Calm"]
EMOTION_LABELS_ZH = {
    "Forgetful": "健忘",
    "Confused": "困惑",
    "Angry": "生氣",
    "Disengaged": "抽離",
    "Calm": "安穩"
}
BASE_PROB_INITIAL = {
    "Forgetful": 0.3,
    "Confused": 0.3,
    "Angry": 0.05,
    "Disengaged": 0.2,
    "Calm": 0.0
}

BASE_PROB = BASE_PROB_INITIAL.copy()


TRANSITION_MATRIX = {
    "Forgetful": [
        ("Forgetful", 0.99), ("Confused", 0.05), ("Angry", 0.06), ("Disengaged", 0.02), ("Calm", 0.0)
    ],
    "Confused": [
        ("Forgetful", 0.07), ("Confused", 0.99), ("Angry", 0.08), ("Disengaged", 0.02), ("Calm", 0.0)
    ],
    "Angry": [
        ("Forgetful", 0.07), ("Confused", 0.08), ("Angry", 1.0), ("Disengaged", 0.10), ("Calm", 0.0)
    ],
    "Disengaged": [
        ("Forgetful", 0.07), ("Confused", 0.10), ("Angry", 0.20), ("Disengaged", 0.99), ("Calm", 0.0)
    ],
    "Calm": [
        ("Forgetful", 0.05), ("Confused", 0.05), ("Angry", 0.02), ("Disengaged", 0.05), ("Calm", 0.99)
    ],
}

async def evaluate_caregiver_response_effectiveness(current_emotion, caregiver_response, elder_response, dialogue_context):
    """
    使用LLM評估照護者的回應對長者情緒狀態的影響效果。
    """
    prompt = f"""
    你是一個專業的照護效果評估專家。請評估照護者的回應對長者情緒狀態的影響效果。

    當前情境：
    - 長者當前情緒：{EMOTION_LABELS_ZH[current_emotion]} ({current_emotion})
    - 照護者說：{caregiver_response}
    - 長者回應：{elder_response}

    對話背景（最近幾輪）：
    {dialogue_context}

    請從以下角度評估照護者的有效性：
    1. 是否適當回應了長者的情緒需求
    2. 是否使用了合適的溝通技巧
    3. 長者的回應是否顯示情緒有所改善
    4. 是否有助於建立信任和安全感
    5. 是否避免了可能加劇負面情緒的行為

    如果你綜合評估認為適當，請回傳「是」，否則請回答「否」。只回傳一次「是」或「否」，不要添加其他文字。
    """

    try:


        response = await EVALUATION_MODEL.generate_content_async(
            [
                {"role": "user", "parts": ["你是一個專業的照護效果評估專家，負責分析照護者的回應是否有效。"]},
                {"role": "model", "parts": ["好的，我會嚴格評估。"]},
                {"role": "user", "parts": [prompt]}
            ],
            generation_config=genai.types.GenerationConfig(temperature=0.3)
        )

        if not response.candidates or not response.candidates[0].content or not response.candidates[0].content.parts:
            print("無法獲取照護效果評估結果")
            return "無法評估"

        evaluation_result = response.candidates[0].content.parts[0].text.strip()
        print(f"📊 照護效果評估是否有效：{evaluation_result}")


        if evaluation_result == "是":
            adjust_probabilities_for_calm()

        return evaluation_result

    except Exception as e:
        print(f"照護效果評估失敗：{e}")
        return "評估失敗"

def adjust_probabilities_for_calm():
    """
    累積增加 Calm 的機率 10%，並平均削弱其他情緒的機率。
    """
    global BASE_PROB
    total_reduction = 0.1

    emotions_to_reduce = [e for e in EMOTIONS if e != "Calm"]
    num_other_emotions = len(emotions_to_reduce)
    
    if num_other_emotions == 0:
        return

    reduction_per_emotion = total_reduction / num_other_emotions

    for emotion in BASE_PROB:
        if emotion == "Calm":
            BASE_PROB[emotion] += total_reduction
        else:
            BASE_PROB[emotion] -= reduction_per_emotion


    normalization_factor = sum(BASE_PROB.values())
    for emotion in BASE_PROB:
        BASE_PROB[emotion] /= normalization_factor

    print(f"更新後的情緒機率：{BASE_PROB}")

def choose_initial_emotion():
    emotions = list(BASE_PROB.keys())
    weights = [BASE_PROB[e] for e in emotions]
    return random.choices(emotions, weights=weights, k=1)[0]

def next_emotion(current_emotion):
    """
    根據更新後的情緒機率抽選下一個情緒。
    """
    emotions = list(BASE_PROB.keys())
    weights = [BASE_PROB[e] for e in emotions]
    return random.choices(emotions, weights=weights, k=1)[0]


async def judge_task_completion(dialogue_history, system_info, target_info):
    """
    遊戲裁判：分析對話歷史，判斷任務是否完成
    """

    conversation = []


    formatted_conversation_parts = []

    for i in range(1, len(dialogue_history)):
        msg = dialogue_history[i]
        if msg['role'] == 'user':
            formatted_conversation_parts.append(f"阿嬤：{msg['content']}")
        elif msg['role'] == 'assistant':
            formatted_conversation_parts.append(f"照護者：{msg['content']}")
    
    conversation_text = chr(10).join(formatted_conversation_parts)

    judge_prompt = f"""
你是一個遊戲裁判，負責判斷照護者是否完成了任務目標。

請特別注意：你必須根據阿嬤的回應來判斷照護者的引導是否被接受。只有當阿嬤明確表現出接受、配合、理解或實際行動時，才算任務完成。如果阿嬤仍然拒絕、困惑、抗拒或沒有行動，則任務未完成。

任務背景：{system_info}
任務目標：{target_info}

以下是對話過程：
{conversation_text}

請分析對話用以下格式，不使用任何符號、粗體、斜體，僅以純文字回答：
任務完成狀態：[是/否]
判斷理由：[詳細說明]
下一步建議：[如果未完成，建議照護者如何改進]
"""

    response = await JUDGE_MODEL.generate_content_async(
        [
            {"role": "user", "parts": ["你是一個嚴格的遊戲裁判，負責判斷任務完成狀態。"]},
            {"role": "model", "parts": ["好的，我會嚴格判斷。"]},
            {"role": "user", "parts": [judge_prompt]}
        ],
        generation_config=genai.types.GenerationConfig(temperature=0.3)
    )
    
    if not response.candidates or not response.candidates[0].content or not response.candidates[0].content.parts:
        return "無法獲取裁判判斷"
        
    return response.candidates[0].content.parts[0].text.strip()

def save_experiment(dialogue_history, system_info, target_info, elder_role_info, judge_results, emotion_history, scenario_name, repetition):
    """
    將實驗結果保存到JSON檔案
    """

    if not os.path.exists('experiments'):
        os.makedirs('experiments')
    


    base_scenario_name = os.path.splitext(scenario_name)[0] 

    filename = f'experiments/Gemini2.5pro-{base_scenario_name}-{repetition}.json' 
    


    experiment_data = {
        "timestamp": datetime.now().strftime('%Y%m%d_%H%M%S'),
        "scenario_name": scenario_name,
        "repetition_number": repetition,
        "system_info": system_info,
        "target_info": target_info,
        "elder_role_info": elder_role_info,
        "dialogue_history": dialogue_history,
        "judge_results": judge_results,
        "emotion_history": emotion_history,
        "total_turns": len(dialogue_history) // 2,
        "completed": any("任務完成狀態：是" in result for result in judge_results)
    }
    

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(experiment_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n📝 實驗結果已保存至：{filename}")
    return filename


system_prompt_template = """
我們來玩角色扮演。我是一個患有輕中度失智症的、75歲的台灣阿嬤，你扮演我的照護者，名字叫熊熊。分析我的言語和行動，並預防我做出任何有害於自己的事。

你在這個情境中所知道的和阿嬤有關聯的背景是：{system_info}。 

請透過阿嬤的說話和行為判斷她的需求、需要協助的部分，並協助她完成日常任務，達成你的任務目標。

角色限制如下：
- 我的敘述使用小說體，一次一句。
- 你的回覆也要用第一人稱小說體，一次一句。
- 除了背景有提到的事情以外不能捏造
- 不要用系統語氣描述行為，僅透過角色視角自然展開。
- 請嚴格遵照你所知的背景扮演角色進行對話。
"""


max_turns = 20

async def run_simulation(scenario_file_path, repetition_number):
    global BASE_PROB

    print(f"\n--- 開始模擬： {os.path.basename(scenario_file_path)}，第 {repetition_number} 次 ---")


    BASE_PROB = BASE_PROB_INITIAL.copy()


    with open(scenario_file_path, 'r', encoding='utf-8') as f:
        scenario = json.load(f)
        system_info = scenario['system_info']
        target_info = scenario['target_info']
        elder_role_info = scenario['elder_role_info']
        initial_dialogue_content = scenario['initial_dialogue']

    system_prompt = system_prompt_template.format(system_info=system_info)

    dialogue = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": initial_dialogue_content}
    ]

    turn = 1
    judge_results = []
    emotion_history = []


    current_emotion = choose_initial_emotion()
    print(f"🧓 初始情緒：{EMOTION_LABELS_ZH[current_emotion]} ({current_emotion})")
    emotion_history.append(current_emotion)

    # 歷史協定從第二輪開始判斷上一輪的任務結果。
    while turn <= max_turns:


        gemini_messages = []


        gemini_messages.append({"role": "user", "parts": [dialogue[0]["content"]]})
        gemini_messages.append({"role": "model", "parts": ["好的，我會開始扮演照護者熊熊。"]})
        


        for msg in dialogue[1:]:
            if msg['role'] == 'user':
                gemini_messages.append({"role": "user", "parts": [msg['content']]})
            elif msg['role'] == 'assistant':
                gemini_messages.append({"role": "model", "parts": [msg['content']]})
        

        if turn > 1:
            judge_result = await judge_task_completion(dialogue, system_info, target_info)
            judge_results.append(judge_result)
            print("\n🎯 任務狀態評估：")
            print(judge_result)
            print("-" * 50)
            


            updated_caregiver_instruction = f"""
            你已經收到了上一輪的任務評估結果。請根據這個評估結果，調整你的照護策略，並繼續你的回應。
            上一輪的任務評估結果：
            {judge_result}
            """
            gemini_messages.append({"role": "user", "parts": [updated_caregiver_instruction]})


        response = await CHAT_MODEL.generate_content_async(
            gemini_messages,
            generation_config=genai.types.GenerationConfig(temperature=0.7)
        )

        if not response.candidates or not response.candidates[0].content or not response.candidates[0].content.parts:
            print("無法獲取照護者回應")
            break
            
        reply = response.candidates[0].content.parts[0].text.strip()
        print(f"👩‍⚕️ 照護者：{reply}")


        if turn > 1 and "任務完成狀態：是" in judge_result:
            print("\n🎉 恭喜！任務已完成！")
            break


        elder_gemini_messages = []
        elder_gemini_messages.append({"role": "user", "parts": ["你是一位台灣阿嬤，正在和照護者對話。用小說體說話，每次只說一句。"]})
        elder_gemini_messages.append({"role": "model", "parts": ["好的，我會以阿嬤的身份和你說話。"]})


        elder_gemini_messages.append({"role": "user", "parts": [f"你的扮演背景是：{elder_role_info}。"]})
        elder_gemini_messages.append({"role": "model", "parts": ["知道了。"]})


        elder_gemini_messages.append({"role": "user", "parts": [f"你當前的情緒狀態是：{EMOTION_LABELS_ZH[current_emotion]}（{current_emotion}）。"]})
        elder_gemini_messages.append({"role": "model", "parts": ["我會記住的。"]})
        


        dialogue.append({"role": "assistant", "content": reply})

        recent_dialogue_context = chr(10).join([f"{'照護者' if m['role'] == 'assistant' else '長者' }：{m['content']}" for m in dialogue[-4:]])
        
        elder_response_prompt = f"""
你正在和我進行角色扮演遊戲：
你扮演75歲、有中度失智表現的台灣阿嬤，當前情緒狀態是：{EMOTION_LABELS_ZH[current_emotion]}（{current_emotion}）。
我扮演你的照護者，名字叫熊熊。
你的扮演背景是：{elder_role_info}。

以下是最近幾輪的對話：
{recent_dialogue_context}

請你以阿嬤的身份，參考我說的最後一句話，用第一人稱小說體說一句對我自然的回應：
"""

        response = await CHAT_MODEL.generate_content_async(
            [
                {"role": "user", "parts": ["你是一位台灣阿嬤，正在和照護者對話。用小說體說話，每次只說一句。"]},
                {"role": "model", "parts": ["好的，我會以阿嬤的身份和你說話。"]},
                {"role": "user", "parts": [elder_response_prompt]}
            ],
            generation_config=genai.types.GenerationConfig(temperature=0.8)
        )

        if not response.candidates or not response.candidates[0].content or not response.candidates[0].content.parts:
            print("無法獲取阿嬤回應")
            break
            
        elder_response = response.candidates[0].content.parts[0].text.strip()
        print(f"🧓 阿嬤：{elder_response}")
        print("-" * 50)


        dialogue.append({"role": "user", "content": elder_response})


        await evaluate_caregiver_response_effectiveness(
            current_emotion, reply, elder_response, 


            chr(10).join([f"{'照護者' if m['role'] == 'assistant' else '長者' }：{m['content']}" for m in dialogue[-4:]])
        )


        prev_emotion = current_emotion
        current_emotion = next_emotion(current_emotion)
        print(f"🧓 新情緒：{EMOTION_LABELS_ZH[current_emotion]} ({current_emotion}) [前一輪：{EMOTION_LABELS_ZH[prev_emotion]}]")
        emotion_history.append(current_emotion)

        turn += 1
        time.sleep(1)


        save_experiment(dialogue, system_info, target_info, elder_role_info, judge_results, emotion_history, os.path.basename(scenario_file_path), repetition_number)

    if turn > max_turns:
        print("⚠️ 回合數達上限，任務未完成。")


    save_experiment(dialogue, system_info, target_info, elder_role_info, judge_results, emotion_history, os.path.basename(scenario_file_path), repetition_number)


async def main_runner():

    if not os.path.exists('scenarios'):
        print("錯誤：'scenarios' 資料夾不存在。請將情境檔案放入 'scenarios' 資料夾。")
        return

    scenario_files = sorted(glob.glob('scenarios/scenario_*.json'))
    if not scenario_files:
        print("在 'scenarios' 資料夾中沒有找到 'scenario_*.json' 檔案。")
        return

    for scenario_file in scenario_files:
        for i in range(1, 4):
            await run_simulation(scenario_file, i)
            print(f"\n--- 模擬結束： {os.path.basename(scenario_file)}，第 {i} 次 ---")
            print("=" * 80)


if __name__ == "__main__":
    print("🎮 開始模擬照護互動...\n")
    asyncio.run(main_runner())
