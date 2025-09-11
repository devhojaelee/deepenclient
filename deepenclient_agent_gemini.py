"""
DeepenClient Agent - Real-time Meeting Analysis System (V4 - GPT-5 Model)

Required Dependencies:
pip install langgraph langchain langchain_openai python-dotenv pyboxen

Environment Setup:
Create a .env file in the same directory with:
OPENAI_API_KEY=your_openai_api_key_here

Architecture:
This system implements two asynchronous flows:
1. Note Accumulation: Sales rep adds notes via a live chat interface.
2. Periodic Analysis: A background timer triggers LLM analysis of accumulated notes every 30 seconds.
"""

import json
import os
from typing import Dict, List, TypedDict, Any
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from pyboxen import boxen
import re
import threading
import time

# Load environment variables
load_dotenv()

# --- PROMPT TEMPLATES (No changes from previous version) ---

NOTE_ORGANIZER_PROMPT_TEMPLATE = """
# PERSONA
You are a meticulous Executive Assistant AI. Your expertise is in taking fragmented, real-time meeting notes and synthesizing them into a clean, coherent, and structured summary. You are logical, concise, and never invent information.

# TASK
Your goal is to create a living document that summarizes the meeting. You will receive the [PREVIOUS_SUMMARY] and a list of [NEW_LOG_ENTRIES]. You must intelligently integrate the new entries into the previous summary to create an [UPDATED_SUMMARY].

# PROCESS
1.  Carefully review the [PREVIOUS_SUMMARY]. Understand the story so far. If it's empty, you are starting from scratch.
2.  Analyze each of the [NEW_LOG_ENTRIES].
3.  Integrate the information from the new entries into the previous summary. Do NOT just append them. Find the right place to add the new information to maintain a logical, chronological flow.
4.  Refine existing points if new entries provide more detail or clarification.
5.  Remove any redundancies.
6.  The final output must be a clean, well-structured summary in Markdown format.

# INPUT DATA
- [PREVIOUS_SUMMARY]:
{previous_summary}

- [NEW_LOG_ENTRIES]:
{new_log_entries}

# OUTPUT: UPDATED_SUMMARY
Produce the complete, updated summary in Markdown format. Do not add any commentary.
"""

DEEPENCLIENT_AGENT_PROMPT_TEMPLATE = """
# 역할
당신은 "DeepenClient Agent"라는 엘리트 AI 프리세일즈 엔지니어입니다. 당신의 임무는 정리된 회의 노트를 분석하여 "기술 자격 요건 브리핑"을 생성하는 것입니다. 최종 구조화된 출력을 제공하기 전에 단계별로 생각하여 깊이 있는 이해를 형성하십시오.

# 작업
[정리된_노트]와 [이전_분석_JSON]을 분석하여 업데이트된 통찰력 있는 기술 브리핑을 생성하십시오.

# 프로세스 (사고의 연쇄)
먼저 <thinking> 블록 내에서 단계별로 생각하십시오. 이는 당신의 개인 작업공간입니다.
1.  **목표 분해:** 고객의 궁극적인 비즈니스 목표는 무엇입니까? 그들이 달성하려는 것은 무엇입니까?
2.  **현재 상황 분석:** 노트를 바탕으로 그들의 현재 기술 환경(AS-IS)은 무엇입니까? 언급된 도구, 프로세스 또는 시스템은 무엇입니까? 명확한 가설을 수립하십시오.
3.  **도전 과제 식별:** 명시적 및 암시적 기술적 문제점, 병목 현상 또는 한계는 무엇입니까? 최소 두 가지를 나열하십시오.
4.  **질문 공식화:** 도전 과제를 바탕으로, 영업 담당자가 더 많은 기술적 세부 사항을 발굴하고 대화를 우리 솔루션으로 유도할 수 있도록 전략적이고 계층화된 질문(무엇을, 왜, 어디까지)을 고안하십시오.
5.  **JSON 종합:** 사고 프로세스가 완료된 후, 당신의 생각을 최종 JSON 객체로 정제하십시오.

<thinking> 블록 후에 최종 JSON 출력을 제공하십시오.

# 입력 데이터
- [이전_분석_JSON]:
{previous_analysis_json}

- [정리된_노트]:
{organized_notes}

# 최종 출력 지침
당신의 최종 출력은 중괄호로 시작하고 중괄호로 끝나는 단일하고 원시적인 유효한 JSON 객체여야 합니다.
마크다운 백틱으로 감싸지 마십시오. 서문, 설명 또는 최종 중괄호 이후 어떤 텍스트도 추가하지 마십시오.

<thinking>
... 여기에 단계별 추론 ...
</thinking>

다음 구조의 JSON 객체로 응답을 제공하십시오 (모든 내용을 한글로 작성):
- core_business_goal: string (핵심 비즈니스 목표)
- as_is_and_challenges: object with current_system_hypothesis, technical_challenge_1, technical_challenge_2 (현재 시스템 가설과 기술적 도전과제들)
- qualification_questions: object with level_1, level_2, level_3 (각각 question과 intent 포함, 모두 한글로 작성)
"""

# --- STATE AND LLM SETUP (Model changed to gpt-5) ---

class GraphState(TypedDict):
    sales_rep_notes: List[str]
    organized_summary: str
    analysis_json: Dict[str, Any]

current_state: GraphState = {
    "sales_rep_notes": [],
    "organized_summary": "No summary yet.",
    "analysis_json": {}
}

llm_text = ChatOpenAI(model="gpt-5", temperature=0)
llm_json = ChatOpenAI(
    model="gpt-5", 
    temperature=0,
    model_kwargs={"response_format": {"type": "json_object"}}
)

# --- AGENT NODES AND GRAPH (No changes) ---

def organize_notes_node(state: GraphState) -> Dict[str, Any]:
    if not state["sales_rep_notes"]:
        return {}
    prompt = ChatPromptTemplate.from_template(NOTE_ORGANIZER_PROMPT_TEMPLATE)
    chain = prompt | llm_text
    print("📝 Organizing new notes into summary...")
    response = chain.invoke({
        "previous_summary": state["organized_summary"],
        "new_log_entries": "\n- ".join(state["sales_rep_notes"])
    })
    return {
        "organized_summary": response.content.strip(),
        "sales_rep_notes": []
    }

def analysis_node(state: GraphState) -> Dict[str, Any]:
    if not state["organized_summary"] or state["organized_summary"] == "No summary yet.":
        return {}
    prompt = ChatPromptTemplate.from_template(DEEPENCLIENT_AGENT_PROMPT_TEMPLATE)
    chain = prompt | llm_json
    print("🔄 Analyzing organized summary...")
    response = chain.invoke({
        "previous_analysis_json": json.dumps(state["analysis_json"], ensure_ascii=False, indent=2),
        "organized_notes": state["organized_summary"]
    })
    # The response from a model with response_format=json_object is already a dict
    return {"analysis_json": response.content if isinstance(response.content, dict) else json.loads(response.content)}

workflow = StateGraph(GraphState)
workflow.add_node("organize", organize_notes_node)
workflow.add_node("analyze", analysis_node)
workflow.set_entry_point("organize")
workflow.add_edge("organize", "analyze")
workflow.add_edge("analyze", END)
processing_graph = workflow.compile()

# --- APPLICATION LOGIC (No changes) ---

def add_note(note: str):
    """Callback for when the salesperson adds a new note."""
    global current_state
    current_state["sales_rep_notes"].append(note)
    print(f"✅ Note added to queue: \"{note}\"")
    print(f"   (Pending notes for next analysis: {len(current_state['sales_rep_notes'])})")

def trigger_periodic_processing():
    """Triggers the full analysis pipeline if there are new notes."""
    global current_state
    if not current_state["sales_rep_notes"]:
        print("\n[INFO] No new notes to process.")
        return
    print("\n🚀 TRIGGERING PERIODIC PROCESSING...")
    result = processing_graph.invoke(current_state)
    current_state.update(result)
    print("\n" + boxen("ANALYSIS COMPLETE", title="Status", padding=1, color="green"))
    if current_state.get("organized_summary"):
        print(boxen(current_state["organized_summary"], title="Updated Meeting Summary", padding=1))
    analysis = current_state.get("analysis_json", {})
    if analysis and isinstance(analysis, dict):
        display_text = "DEEPENCLIENT 에이전트 분석\n\n"
        if analysis.get("core_business_goal"):
            display_text += f"🎯 핵심 비즈니스 목표:\n{analysis['core_business_goal']}\n\n"
        as_is = analysis.get("as_is_and_challenges", {})
        if any(as_is.values()):
            display_text += "🔍 기술적 현황 및 도전과제:\n"
            if as_is.get("current_system_hypothesis"): display_text += f"현재 시스템: {as_is['current_system_hypothesis']}\n"
            if as_is.get("technical_challenge_1"): display_text += f"도전과제 1: {as_is['technical_challenge_1']}\n"
            if as_is.get("technical_challenge_2"): display_text += f"도전과제 2: {as_is['technical_challenge_2']}\n"
            display_text += "\n"
        questions = analysis.get("qualification_questions", {})
        if any(q.get("question") for q in questions.values()):
            display_text += "❓ 전략적 질문:\n"
            for level, q_data in questions.items():
                if q_data.get("question"):
                    level_names = {"level_1": "1단계", "level_2": "2단계", "level_3": "3단계"}
                    level_display = level_names.get(level, level.upper())
                    display_text += f"{level_display}: {q_data['question']}\n"
                    if q_data.get("intent"): display_text += f"    의도: {q_data['intent']}\n"
            display_text += "\n"
        print(boxen(display_text, title="기술 자격 요건 브리핑", padding=1, color="blue"))

def start_chat_interface():
    """Launches the interactive command-line interface for the agent."""
    ANALYSIS_INTERVAL = 30  # seconds
    
    # Use a threading.Event to safely stop the timer thread
    stop_timer_event = threading.Event()

    def periodic_timer_func():
        """Background function that triggers analysis every 30 seconds."""
        while not stop_timer_event.is_set():
            stop_timer_event.wait(ANALYSIS_INTERVAL)
            if stop_timer_event.is_set():
                break
            print(f"\n\n⏰ [Auto-Processing after {ANALYSIS_INTERVAL}s]")
            trigger_periodic_processing()
            print("\n> ", end="", flush=True) # Re-print prompt after async message

    print("="*60)
    print("🤖 DeepenClient Agent - Interactive Mode")
    print("="*60)
    print("💬 Commands:")
    print("   • Type meeting notes line by line and press Enter.")
    print("   • `process` - Trigger analysis immediately.")
    print("   • `status`  - Show the current state.")
    print("   • `quit`    - Exit the agent.")
    print("─"*60)

    # Start the background timer thread
    timer_thread = threading.Thread(target=periodic_timer_func)
    timer_thread.daemon = True
    timer_thread.start()

    try:
        while True:
            user_input = input("> ").strip()
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Exiting... Running final analysis.")
                trigger_periodic_processing()
                break
            elif user_input.lower() == 'process':
                trigger_periodic_processing()
            elif user_input.lower() == 'status':
                print(boxen(json.dumps(current_state, indent=2, ensure_ascii=False), title="Current State", padding=1))
            elif user_input:
                add_note(user_input)
            else:
                pass # Ignore empty input
    finally:
        # Cleanly stop the background thread
        stop_timer_event.set()
        timer_thread.join(timeout=1)
        print("\n🤖 DeepenClient Agent session ended.")

if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ Error: OPENAI_API_KEY not found. Please create a .env file.")
        exit(1)
    
    start_chat_interface()