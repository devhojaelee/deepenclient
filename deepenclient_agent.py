"""
DeepenClient Agent - Real-time Meeting Analysis System

Required Dependencies:
pip install langgraph langchain langchain_openai python-dotenv pyboxen

Environment Setup:
Create a .env file in the same directory with:
OPENAI_API_KEY=your_openai_api_key_here

Architecture:
This system implements two asynchronous flows:
1. Note Accumulation: Sales rep adds notes to central state
2. Periodic Analysis: Timer triggers LLM analysis of accumulated notes
"""

import json
import os
import re
from datetime import datetime
from typing import Dict, List, TypedDict, Any
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph
from pyboxen import boxen

# Load environment variables
load_dotenv()

# Core prompt template for the DeepenClient Agent (Phase 2 Enhanced)
DEEPENCLIENT_AGENT_PROMPT_TEMPLATE = """
# 역할
당신은 "DeepenClient Agent"라는 엘리트 AI 프리세일즈 엔지니어입니다. 당신의 임무는 정리된 회의 노트를 분석하여 "기술 자격 요건 브리핑"을 생성하는 것입니다. 특히 기술적 이해도가 낮은 세일즈 담당자가 고객과의 대화에서 활용할 수 있도록 비즈니스 pain point를 중심으로 한 실용적인 분석을 제공해야 합니다.

# 핵심 임무 (plan.md Phase 2 기준)
1. 미팅 로그에서 고객의 비즈니스 pain point를 명시적으로 추출한다
2. 해당 비즈니스 pain point를 해결하기 위한 기술적 난관을 파악한다
3. 기술적인 이해도가 낮은 세일즈가 이해하기 쉽게, 비즈니스 pain point를 해결하기 위한 기술적 난관을 쉽게 해설하고, 필요하다면 설명에 사용된 키워드를 풀이한다
4. 고객을 더 digging하기 위한 질문 (고객의 pain point를 더 정교하게 이끌어내기 위한 질문)을 생성한다

# 분석 프로세스 (사고의 연쇄)
먼저 <thinking> 블록 내에서 단계별로 생각하십시오:

1. **비즈니스 목표 파악**: 고객이 달성하려는 궁극적인 비즈니스 목표는 무엇인가?

2. **Pain Point 발굴**: 회의 노트에서 고객이 겪고 있는 구체적인 비즈니스 문제점들을 식별하라. 명시적으로 언급된 것과 암시적으로 드러나는 것 모두 포함하라.

3. **현재 시스템 분석**: 고객의 현재 기술 환경과 업무 프로세스를 파악하라.

4. **기술적 난관 매핑**: 각 pain point를 해결하기 위해 극복해야 할 기술적 도전과제들을 식별하라.

5. **세일즈 이해 지원 해설 작성**: 미팅에서 고객이 언급한 기술적 개념들을 세일즈 담당자가 이해할 수 있도록 쉽게 풀어써라. 고객에게 설명하기 위한 것이 아니라, 세일즈가 고객의 기술적 상황을 파악하기 위한 것이다.

6. **기술적 키워드 사전 구성**: 미팅에서 고객이 언급한 기술적 키워드와 전문용어들을 중심으로 정의와 맥락을 정리하라. 특히 미팅 로그에 작성된 기술 스택, 기술명, 시스템명, 아키텍처 용어에 집중하여, 세일즈가 고객의 기술 환경을 이해할 수 있도록 돕는다.

7. **적응형 질문 설계**:
   - 현재까지 수집된 정보의 깊이를 평가하라 (초기 단계 vs 충분한 정보)
   - 초기 단계: 넓은 범위의 기본 정보 수집 질문 (pain point 발굴, 현재 상황 파악)
   - 중간 단계: 특정 pain point에 대한 구체적 질문 (규모, 빈도, 영향도)
   - 심화 단계: 기술적 세부사항, 의사결정 프로세스, 예산/일정 등 깊이 있는 질문
   - 각 질문이 이전 정보를 기반으로 한 자연스러운 후속 질문인지 확인하라
   - 질문 개수와 깊이를 정보 누적 수준에 맞춰 동적으로 조정하라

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

다음 구조의 JSON 객체로 응답하십시오 (모든 내용을 한글로 작성):

{{
  "core_business_goal": "고객의 핵심 비즈니스 목표",
  "business_pain_points": [
    {{
      "pain_point": "구체적인 비즈니스 문제점",
      "impact": "이 문제가 비즈니스에 미치는 영향",
      "urgency_level": "high|medium|low"
    }}
  ],
  "technical_analysis": {{
    "current_system_hypothesis": "현재 시스템에 대한 가설",
    "technical_challenges": [
      {{
        "challenge": "기술적 도전과제",
        "related_pain_point": "연관된 pain point",
        "complexity_level": "high|medium|low"
      }}
    ],
    "technical_explanations_for_sales": [
      {{
        "technical_concept": "고객이 언급한 기술적 개념",
        "simple_explanation": "세일즈가 이해할 수 있는 쉬운 설명",
        "business_context": "고객의 비즈니스에서 이 기술이 사용되는 맥락",
        "understanding_tips": ["세일즈가 이 기술을 이해하기 위한 핵심 포인트들"]
      }}
    ]
  }},
  "keyword_glossary": [
    {{
      "term": "고객이 언급한 기술적 키워드",
      "definition": "기술 용어의 정의",
      "customer_context": "고객이 이 기술을 언급한 맥락",
      "understanding_tip": "세일즈가 이 기술을 이해하기 위한 팁"
    }}
  ],
  "adaptive_questions": {{
    "information_depth_assessment": "초기|중간|심화 - 현재 정보 수집 수준",
    "next_questions": [
      {{
        "question": "상황에 맞는 구체적 질문",
        "reasoning": "이 질문이 필요한 이유",
        "depth_level": "기본|구체적|심화",
        "builds_on": "이전 어떤 정보를 기반으로 하는지",
        "expected_outcome": "이 질문으로 얻고자 하는 정보"
      }}
    ],
    "question_strategy": "전체적인 질문 전략 설명"
  }}
}}
"""

class GraphState(TypedDict):
    """State definition for the DeepenClient Agent system"""
    raw_meeting_logs: List[str]  # Raw meeting logs from salesperson
    organized_notes: str  # Organized and summarized notes
    analysis_json: Dict[str, Any]  # Current analysis result from LLM

# Global state to simulate the central state management
current_state: GraphState = {
    "raw_meeting_logs": [],
    "organized_notes": "",
    "analysis_json": {}
}

# Initialize OpenAI LLMs - separate instances for different purposes
llm_text = ChatOpenAI(
    model="gpt-5",
    temperature=0
)

llm_json = ChatOpenAI(
    model="gpt-5", 
    temperature=0,
    model_kwargs={"response_format": {"type": "json_object"}}
)

# STEP 1: Meeting Log Processing (LangGraph Node)
def process_meeting_logs_node(state: GraphState) -> GraphState:
    """
    Step 1: Process and validate meeting logs within LangGraph workflow.
    
    Args:
        state: Current GraphState with raw meeting logs
        
    Returns:
        Updated GraphState with processed meeting logs
    """
    try:
        print("⚙️ Step 1: Processing meeting logs...")

        if not state["raw_meeting_logs"]:
            print("⚠️ No raw meeting logs to process.")
            return state

        # Basic processing and validation
        processed_logs = []
        for log in state["raw_meeting_logs"]:
            if log.strip():  # Remove empty logs
                processed_logs.append(log.strip())
        
        print(f"✅ Processed {len(processed_logs)} meeting logs")
        
        return {
            "raw_meeting_logs": processed_logs,
            "organized_notes": state["organized_notes"],
            "analysis_json": state["analysis_json"]
        }
        
    except Exception as e:
        print(f"❌ Error processing meeting logs: {str(e)}")
        return state

# STEP 2: Meeting Summary Creation (LangGraph Node)
def create_meeting_summary_node(state: GraphState) -> GraphState:
    """
    Step 2: Create structured summary from processed meeting logs.
    
    Args:
        state: Current GraphState with processed raw meeting logs
        
    Returns:
        Updated GraphState with organized_notes
    """
    try:
        if not state["raw_meeting_logs"]:
            print("⚠️ No raw meeting logs to organize.")
            return state
            
        # Join all raw logs
        raw_logs = "\n".join(state["raw_meeting_logs"])
        
        # Prompt for organizing meeting logs in structured template format
        organize_prompt = f"""
# 작업: 미팅 로그 정리
당신은 전문 미팅 기록 정리 전문가입니다. 아래 원시 미팅 로그를 분석하여 구조화된 템플릿에 정보를 채워넣어 주세요.

# 원시 미팅 로그:
{raw_logs}

# 출력 형식 (반드시 아래 템플릿을 사용하여 정보를 채워넣으세요):

## 회의 정보
- 일시: [로그에서 언급된 시간 정보가 있으면 기재, 없으면 미기재]
- 참석자: [로그에서 언급된 참석자가 있으면 기재, 없으면 미기재]
- 회의 목적: [로그에서 파악된 회의 목적, 없으면 미기재]

## 진행 흐름 요약(시간순)
1) 오프닝/목표 확인: [회의 시작 부분 내용, 없으면 미기재]
2) 배경/현황 공유: [현재 상황이나 배경 설명 내용, 없으면 미기재]
3) 주요 논의 1 – 주제: [첫 번째 주요 논의 주제]
   - 핵심 포인트: [논의된 핵심 내용들]
   - 대안/검토사항: [제시된 대안이나 검토사항, 없으면 미기재]
   - 결정: [내려진 결정사항, 없으면 미기재]
   - 후속 액션: [담당자/마감일, 없으면 미기재]

[추가 주요 논의가 있다면 계속 번호를 매겨서 같은 형식으로 작성]

## 기술적 키워드
[로그에서 언급된 기술 스택, 시스템명, 도구명 등을 나열]

## 다음 미팅 계획
[다음 미팅 계획이 언급되었다면 기재, 없으면 미기재]

주의사항: 정보가 로그에 없으면 [미기재]로 표시하고, 추측하지 마세요. 반드시 한국어로 작성하고 위 템플릿 구조를 정확히 따라주세요.
"""
        
        print("📝 Step 2: Creating meeting summary...")
        
        # Call LLM to organize logs (use text LLM, not JSON LLM)
        response = llm_text.invoke([{"role": "user", "content": organize_prompt}])
        organized_notes = response.content.strip()
        
        return {
            "raw_meeting_logs": state["raw_meeting_logs"],
            "organized_notes": organized_notes,
            "analysis_json": state["analysis_json"]
        }
        
    except Exception as e:
        print(f"❌ Error creating meeting summary: {str(e)}")
        return state

# STEP 3: Strategic Questions Generation (LangGraph Node)
def generate_strategic_questions_node(state: GraphState) -> GraphState:
    """
    Step 3: Generate strategic questions based on meeting summary.
    
    Args:
        state: Current GraphState with organized_notes
        
    Returns:
        Updated GraphState with analysis_json containing strategic questions
    """
    try:
        if not state["organized_notes"]:
            print("⚠️ No organized notes available for analysis.")
            return state
        
        # Format the prompt template using organized notes
        # Ensure analysis_json is a dict
        analysis_json = state["analysis_json"] if isinstance(state["analysis_json"], dict) else {}
        previous_analysis = json.dumps(analysis_json, ensure_ascii=False, indent=2)
        formatted_prompt = DEEPENCLIENT_AGENT_PROMPT_TEMPLATE.format(
            previous_analysis_json=previous_analysis,
            organized_notes=state["organized_notes"]
        )
        
        print("🔄 Step 3: Generating strategic questions...")
        print("🔍 Analyzing meeting content for strategic insights...")
        
        # Call GPT-5 for analysis (use JSON LLM for structured output)
        response = llm_json.invoke([{"role": "user", "content": formatted_prompt}])
        response_content = response.content
        
        # Extract JSON from response, handling <thinking> blocks
        def extract_json_from_response(content):
            """Extract JSON from LLM response, removing <thinking> blocks if present"""
            # Remove <thinking> blocks if present
            thinking_pattern = r'<thinking>.*?</thinking>'
            content_without_thinking = re.sub(thinking_pattern, '', content, flags=re.DOTALL)
            
            # Clean up any remaining whitespace
            content_without_thinking = content_without_thinking.strip()
            
            # Try direct JSON parsing
            try:
                return json.loads(content_without_thinking)
            except json.JSONDecodeError:
                # Try finding JSON block in response
                json_match = re.search(r'\{.*\}', content_without_thinking, re.DOTALL)
                if json_match:
                    return json.loads(json_match.group())
                else:
                    raise ValueError("No JSON object found in response")
        
        # Robust JSON parsing with multiple fallback strategies
        print(f"🔍 LLM Response Content (first 500 chars): {response_content[:500]}")

        try:
            analysis_result = extract_json_from_response(response_content)
            print("✅ Successfully parsed JSON response")
            print(f"🔍 Parsed JSON keys: {list(analysis_result.keys()) if isinstance(analysis_result, dict) else 'Not a dict'}")
        except (json.JSONDecodeError, ValueError) as e:
            print(f"⚠️ Warning: Could not parse LLM response as JSON ({str(e)}), using empty structure")
            analysis_result = {
                "core_business_goal": "",
                "as_is_and_challenges": {
                    "current_system_hypothesis": "",
                    "technical_challenge_1": "",
                    "technical_challenge_2": ""
                },
                "level_1_surface_questions": [],
                "level_2_technical_questions": [],
                "level_3_strategic_questions": []
            }
        
        # Return updated state
        return {
            "raw_meeting_logs": state["raw_meeting_logs"],
            "organized_notes": state["organized_notes"],
            "analysis_json": analysis_result
        }
        
    except Exception as e:
        print(f"❌ Error generating strategic questions: {str(e)}")
        print(f"❌ Error type: {type(e)}")
        print(f"❌ State keys: {list(state.keys())}")
        import traceback
        print(f"❌ Full traceback: {traceback.format_exc()}")
        # Return original state if analysis fails
        return state

# Create the LangGraph StateGraph for the 3-step workflow
def create_processing_graph():
    """Create and compile the 3-step processing graph: process_logs -> create_summary -> generate_questions"""
    from langgraph.graph import StateGraph, END
    
    # Create graph
    workflow = StateGraph(GraphState)
    
    # Add nodes for the 3-step workflow
    workflow.add_node("process_logs", process_meeting_logs_node)
    workflow.add_node("create_summary", create_meeting_summary_node)
    workflow.add_node("generate_questions", generate_strategic_questions_node)
    
    # Set entry point to log processing step
    workflow.set_entry_point("process_logs")
    
    # Add edges: process_logs -> create_summary -> generate_questions -> END
    workflow.add_edge("process_logs", "create_summary")
    workflow.add_edge("create_summary", "generate_questions")
    workflow.add_edge("generate_questions", END)
    
    # Compile the graph
    return workflow.compile()

# Global compiled graph
processing_graph = create_processing_graph()

# External function to add meeting logs (outside LangGraph)
def add_meeting_log(log_entry: str) -> None:
    """
    Add raw meeting log entry to global state (called outside LangGraph workflow).
    
    Args:
        log_entry: New meeting log from salesperson
    """
    global current_state
    
    # Directly append to raw_meeting_logs
    current_state["raw_meeting_logs"].append(log_entry)
    
    # Display current state
    print(f"\n📝 Meeting log received: {log_entry}")
    print(f"📊 Total raw logs: {len(current_state['raw_meeting_logs'])}")
    print("Recent logs:")
    for i, log_item in enumerate(current_state['raw_meeting_logs'][-3:], 1):
        idx = len(current_state['raw_meeting_logs']) - 3 + i
        if idx > 0:
            print(f"  {idx}. {log_item}")

# Trigger 3-step LangGraph workflow processing
def trigger_periodic_processing() -> None:
    """
    Trigger the 3-step processing workflow (process_logs -> create_summary -> generate_questions).
    This runs every 30 seconds asynchronously.
    """
    global current_state
    
    if not current_state["raw_meeting_logs"]:
        print("⚠️ No raw meeting logs to process.")
        return
    
    print("\n🚀 STARTING 3-STEP ANALYSIS WORKFLOW...")

    # Run the 3-step processing graph (process_logs -> create_summary -> generate_questions)
    # Each step will print its own progress message
    result = processing_graph.invoke(current_state)
    
    # Update global state with results
    current_state = result
    
    # Display meeting summary
    if current_state.get("organized_notes"):
        print(f"\n📋 Meeting Summary:")
        print("─" * 50)
        print(current_state["organized_notes"])
        print("─" * 50)
    
    # Display the analysis with nice formatting (Phase 2 Enhanced)
    analysis = current_state["analysis_json"]
    if analysis and isinstance(analysis, dict):
        display_text = "DEEPENCLIENT 에이전트 분석 (Phase 2 완성버전)\n\n"

        # 1. 핵심 비즈니스 목표
        if analysis.get("core_business_goal"):
            display_text += f"🎯 핵심 비즈니스 목표:\n{analysis['core_business_goal']}\n\n"

        # 2. 비즈니스 Pain Points
        pain_points = analysis.get("business_pain_points", [])
        if pain_points:
            display_text += "💔 식별된 비즈니스 Pain Points:\n"
            for i, point in enumerate(pain_points, 1):
                urgency_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(point.get("urgency_level", "medium"), "🟡")
                display_text += f"   {i}. {point.get('pain_point', '')}\n"
                if point.get("impact"):
                    display_text += f"      영향: {point['impact']}\n"
                display_text += f"      긴급도: {urgency_emoji} {point.get('urgency_level', 'medium')}\n"
            display_text += "\n"

        # 3. 기술적 분석
        tech_analysis = analysis.get("technical_analysis", {})
        if tech_analysis:
            display_text += "🔧 기술적 분석:\n"
            if tech_analysis.get("current_system_hypothesis"):
                display_text += f"   현재 시스템: {tech_analysis['current_system_hypothesis']}\n\n"

            # 기술적 도전과제
            tech_challenges = tech_analysis.get("technical_challenges", [])
            if tech_challenges:
                display_text += "   기술적 도전과제:\n"
                for challenge in tech_challenges:
                    complexity_emoji = {"high": "🔴", "medium": "🟡", "low": "🟢"}.get(challenge.get("complexity_level", "medium"), "🟡")
                    display_text += f"   • {challenge.get('challenge', '')}\n"
                    if challenge.get("related_pain_point"):
                        display_text += f"     관련 Pain Point: {challenge['related_pain_point']}\n"
                    display_text += f"     복잡도: {complexity_emoji} {challenge.get('complexity_level', 'medium')}\n"
                display_text += "\n"

            # 세일즈를 위한 기술 해설
            tech_explanations = tech_analysis.get("technical_explanations_for_sales", [])
            if tech_explanations:
                display_text += "📚 세일즈를 위한 기술 해설:\n"
                for explanation in tech_explanations:
                    display_text += f"   [{explanation.get('technical_concept', '')}]\n"
                    if explanation.get("simple_explanation"):
                        display_text += f"   쉬운 설명: {explanation['simple_explanation']}\n"
                    if explanation.get("business_context"):
                        display_text += f"   비즈니스 맥락: {explanation['business_context']}\n"
                    if explanation.get("understanding_tips"):
                        display_text += f"   이해 포인트:\n"
                        for point in explanation['understanding_tips']:
                            display_text += f"     - {point}\n"
                    display_text += "\n"

        # 4. 키워드 사전
        glossary = analysis.get("keyword_glossary", [])
        if glossary:
            display_text += "📖 키워드 사전:\n"
            for term in glossary:
                display_text += f"   [{term.get('term', '')}]: {term.get('definition', '')}\n"
                if term.get("customer_context"):
                    display_text += f"   고객 맥락: {term['customer_context']}\n"
                if term.get("understanding_tip"):
                    display_text += f"   이해 팁: {term['understanding_tip']}\n"
                display_text += "\n"

        # 5. 적응형 질문
        adaptive_questions = analysis.get("adaptive_questions", {})
        if adaptive_questions:
            display_text += "❓ 적응형 전략적 질문:\n"

            # 정보 깊이 평가
            depth_assessment = adaptive_questions.get("information_depth_assessment", "")
            if depth_assessment:
                depth_emoji = {
                    "초기": "🌱", "중간": "🌿", "심화": "🌳"
                }
                for level in ["초기", "중간", "심화"]:
                    if level in depth_assessment:
                        display_text += f"   현재 수준: {depth_emoji.get(level, '📊')} {depth_assessment}\n\n"
                        break

            # 질문 전략
            strategy = adaptive_questions.get("question_strategy", "")
            if strategy:
                display_text += f"   🎯 질문 전략: {strategy}\n\n"

            # 다음 질문들
            next_questions = adaptive_questions.get("next_questions", [])
            if next_questions:
                display_text += "   💭 추천 질문:\n"
                for i, q in enumerate(next_questions, 1):
                    depth_level = q.get("depth_level", "기본")
                    level_emoji = {
                        "기본": "🔍", "구체적": "🔬", "심화": "🎯"
                    }.get(depth_level, "❓")

                    display_text += f"   {i}. {level_emoji} {q.get('question', '')}\n"

                    if q.get("reasoning"):
                        display_text += f"      📝 이유: {q['reasoning']}\n"

                    if q.get("builds_on"):
                        display_text += f"      🔗 기반 정보: {q['builds_on']}\n"

                    if q.get("expected_outcome"):
                        display_text += f"      🎯 기대 결과: {q['expected_outcome']}\n"

                    display_text += "\n"

        print(boxen(display_text, title="기술 자격 요건 브리핑 (Phase 2 완성)", padding=1, color="blue"))
    else:
        print("❌ Analysis failed or returned empty results")

def start_chat_interface():
    """
    Interactive chat interface for entering meeting log entries line by line.
    The agent will periodically analyze accumulated notes.
    """
    import threading
    import time
    
    # Analysis timer flag
    analysis_timer = None
    last_analysis_time = time.time()
    ANALYSIS_INTERVAL = 30  # seconds
    
    def periodic_processing_timer():
        """Background timer function to trigger processing every 30 seconds"""
        nonlocal analysis_timer, last_analysis_time
        
        if current_state["raw_meeting_logs"]:
            print(f"\n⏰ [Auto-Processing after {ANALYSIS_INTERVAL}s - Full Analysis]")
            trigger_periodic_processing()
            print("\n" + "─" * 60)
            print("💬 Continue entering meeting logs (or 'quit' to exit):")
            print("> ", end="", flush=True)
        
        last_analysis_time = time.time()
        # Schedule next processing
        analysis_timer = threading.Timer(ANALYSIS_INTERVAL, periodic_processing_timer)
        analysis_timer.daemon = True
        analysis_timer.start()
    
    def stop_timer():
        """Stop the periodic analysis timer"""
        nonlocal analysis_timer
        if analysis_timer:
            analysis_timer.cancel()
    
    print("🤖 DeepenClient Agent - 3-Step Workflow System")
    print("=" * 60)
    print("📝 3-Step Workflow:")
    print("   1️⃣ Process meeting logs (validation & cleaning)")
    print("   2️⃣ Create meeting summary (structured organization)")
    print("   3️⃣ Generate strategic questions (technical analysis)")
    print("")
    print("💬 Commands:")
    print("   • Type meeting logs line by line")
    print("   • 'process' - trigger immediate processing")
    print("   • 'status' - see current state")
    print("   • 'quit' - exit system")
    print("─" * 60)
    
    # Start the periodic processing timer
    analysis_timer = threading.Timer(ANALYSIS_INTERVAL, periodic_processing_timer)
    analysis_timer.daemon = True
    analysis_timer.start()
    
    try:
        while True:
            print("\n💬 Enter meeting log:")
            user_input = input("> ").strip()
            
            if user_input.lower() in ['quit', 'exit', 'q']:
                print("\n👋 Exiting DeepenClient Agent. Final processing...")
                if current_state["raw_meeting_logs"]:
                    trigger_periodic_processing()
                break
            
            elif user_input.lower() in ['process', 'analyze']:
                if current_state["raw_meeting_logs"]:
                    print("\n🚀 [Manual Processing Triggered - Full Analysis]")
                    trigger_periodic_processing()
                    # Reset timer
                    stop_timer()
                    last_analysis_time = time.time()
                    analysis_timer = threading.Timer(ANALYSIS_INTERVAL, periodic_processing_timer)
                    analysis_timer.daemon = True
                    analysis_timer.start()
                else:
                    print("⚠️ No raw meeting logs to process. Add some meeting logs first.")
            
            elif user_input.lower() == 'status':
                print(f"\n📊 Current Status:")
                print(f"   📝 Raw meeting logs: {len(current_state['raw_meeting_logs'])}")
                print(f"   📋 Organized notes: {'Yes' if current_state.get('organized_notes') else 'No'}")
                print(f"   🔄 Analysis completed: {'Yes' if current_state.get('analysis_json') else 'No'}")
                print(f"   ⏰ Time since last processing: {int(time.time() - last_analysis_time)}s")
                print(f"   ⏭️ Next auto-processing in: {max(0, ANALYSIS_INTERVAL - int(time.time() - last_analysis_time))}s")
                if current_state['raw_meeting_logs']:
                    print("   Recent logs:")
                    for i, log in enumerate(current_state['raw_meeting_logs'][-3:], 1):
                        idx = len(current_state['raw_meeting_logs']) - 3 + i
                        if idx > 0:
                            print(f"     {idx}. {log}")
            
            elif user_input:
                # Step 1: Add the raw meeting log
                add_meeting_log(user_input)
                print(f"✅ Meeting log added to queue")
            
            else:
                print("⚠️ Empty input. Please enter a meeting log or command.")
                
    except KeyboardInterrupt:
        print("\n\n🛑 Interrupted by user. Final processing...")
        if current_state["raw_meeting_logs"]:
            trigger_periodic_processing()
    finally:
        stop_timer()
        print(f"\n📋 Session Summary:")
        print(f"   📝 Raw logs collected: {len(current_state['raw_meeting_logs'])}")
        print(f"   📋 Notes organized: {'Yes' if current_state.get('organized_notes') else 'No'}")
        print(f"   🔄 Analysis completed: {'Yes' if current_state.get('analysis_json') else 'No'}")
        print("   Thank you for using DeepenClient Agent! 👋")

class DeepenClientAgent:
    """
    Web-compatible DeepenClient Agent class for API integration
    """
    
    def __init__(self):
        self.current_state = {
            "raw_meeting_logs": [],
            "organized_notes": "",
            "analysis_json": "{}"
        }
        self.processing_timer = None
        
        # Check if OpenAI API key is set
        if not os.getenv("OPENAI_API_KEY"):
            raise ValueError("OPENAI_API_KEY not found in environment variables.")
    
    def add_meeting_log(self, content: str):
        """Add a meeting log entry to the global state"""
        self.current_state["raw_meeting_logs"].append(content)
        return len(self.current_state["raw_meeting_logs"])
    
    def get_current_state(self) -> Dict[str, Any]:
        """Get current state for API access"""
        return self.current_state.copy()
    
    def process_meeting_logs(self) -> Dict[str, Any]:
        """
        Process current meeting logs through the LangGraph workflow
        Returns the updated state
        """
        try:
            # Create LangGraph workflow
            workflow = StateGraph(GraphState)
            workflow.add_node("process_logs", process_meeting_logs_node)
            workflow.add_node("create_summary", create_meeting_summary_node)
            workflow.add_node("generate_questions", generate_strategic_questions_node)
            workflow.add_edge("process_logs", "create_summary")
            workflow.add_edge("create_summary", "generate_questions")
            workflow.set_entry_point("process_logs")
            
            # Compile and execute
            app = workflow.compile()
            
            # Convert current state to GraphState format
            graph_state = GraphState(
                raw_meeting_logs=self.current_state["raw_meeting_logs"],
                organized_notes=self.current_state.get("organized_notes", ""),
                analysis_json=self.current_state.get("analysis_json", {})
            )
            
            # Execute the workflow
            result = app.invoke(graph_state)
            
            # Update internal state
            self.current_state.update(result)
            
            return result

        except Exception as e:
            print(f"❌ Error processing meeting logs: {e}")
            return self.current_state

    def generate_analysis_from_summary(self, summary: str) -> Dict[str, Any]:
        """
        Generate strategic analysis and questions from existing meeting summary
        This method only runs the analysis node, not the full workflow

        Args:
            summary: Existing organized meeting notes

        Returns:
            Dict containing analysis results
        """
        try:
            # Create state with existing summary
            analysis_state = GraphState(
                raw_meeting_logs=self.current_state["raw_meeting_logs"],
                organized_notes=summary,
                analysis_json={}
            )

            # Run only the analysis node
            result = generate_strategic_questions_node(analysis_state)

            # Update internal state with analysis result
            if "analysis_json" in result:
                self.current_state["analysis_json"] = result["analysis_json"]

            return result

        except Exception as e:
            print(f"❌ Error generating analysis from summary: {e}")
            return {
                "raw_meeting_logs": self.current_state["raw_meeting_logs"],
                "organized_notes": summary,
                "analysis_json": {}
            }

    def process_meeting_summary_only(self) -> Dict[str, Any]:
        """
        Process meeting logs to generate summary only (Steps 1 and 2 only)
        This method only runs: process_logs -> create_summary (no questions generation)

        Returns:
            Dict containing summary results
        """
        try:
            # Create LangGraph workflow with only first 2 steps
            workflow = StateGraph(GraphState)
            workflow.add_node("process_logs", process_meeting_logs_node)
            workflow.add_node("create_summary", create_meeting_summary_node)
            workflow.add_edge("process_logs", "create_summary")
            workflow.set_entry_point("process_logs")

            # Compile and execute
            app = workflow.compile()

            # Convert current state to GraphState format
            graph_state = GraphState(
                raw_meeting_logs=self.current_state["raw_meeting_logs"],
                organized_notes=self.current_state.get("organized_notes", ""),
                analysis_json=self.current_state.get("analysis_json", {})
            )

            # Execute the workflow (only steps 1 and 2)
            result = app.invoke(graph_state)

            # Update internal state with summary result only
            self.current_state["organized_notes"] = result.get("organized_notes", "")

            return result

        except Exception as e:
            print(f"❌ Error processing meeting summary: {e}")
            return self.current_state

    def generate_captured_context(self, meeting_summary: str) -> Dict[str, Any]:
        """
        Generate captured context from meeting summary (separate from strategic questions)
        This focuses on understanding technical keywords and concepts for sales team

        Args:
            meeting_summary: Organized meeting notes

        Returns:
            Dict containing captured context data
        """
        try:
            # Create specific prompt for captured context
            context_prompt = f"""
# 역할
당신은 "Captured Context" 생성 전문가입니다. 미팅 요약을 분석하여 세일즈 담당자가 고객의 기술적 상황을 이해할 수 있도록 핵심 컨텍스트를 추출해야 합니다.

# 임무
미팅 요약에서 다음을 추출하세요:
1. 고객이 언급한 기술적 키워드들의 정의와 맥락
2. 고객의 현재 기술 환경에 대한 이해 지원 정보
3. 세일즈가 고객 상황을 파악하기 위한 핵심 포인트

# 미팅 요약:
{meeting_summary}

# 출력 형식 (JSON):
{{
  "technical_keywords": [
    {{
      "term": "고객이 언급한 기술 키워드",
      "definition": "기술 용어의 정의",
      "customer_context": "고객이 이 기술을 언급한 맥락",
      "understanding_tip": "세일즈가 이 기술을 이해하기 위한 팁"
    }}
  ],
  "technical_environment": {{
    "current_systems": "고객의 현재 기술 시스템 설명",
    "technical_challenges": "고객이 언급한 기술적 문제점들",
    "key_insights": ["세일즈가 알아야 할 고객의 기술적 상황"]
  }},
  "sales_understanding_notes": [
    "세일즈가 고객과의 대화에서 이해해야 할 핵심 기술적 포인트들"
  ]
}}

중요: 반드시 유효한 JSON 형식으로 응답하고, 미팅 요약에 언급된 내용만 기반으로 작성하세요.
"""

            print("🔍 Generating captured context from meeting summary...")

            # Call LLM for context generation
            response = llm_json.invoke([{"role": "user", "content": context_prompt}])
            response_content = response.content

            # Parse JSON response
            try:
                context_data = json.loads(response_content)
                print("✅ Captured context generated successfully")
                return {
                    "captured_context": context_data,
                    "generated_at": datetime.now().isoformat(),
                    "source_summary": meeting_summary
                }
            except json.JSONDecodeError as e:
                print(f"❌ Failed to parse context JSON: {e}")
                return {}

        except Exception as e:
            print(f"❌ Error generating captured context: {e}")
            return {}

if __name__ == "__main__":
    """
    Main execution block with 3-step workflow system.
    
    WORKFLOW:
    1️⃣ Process Meeting Logs: LangGraph validates and cleans raw meeting logs
    2️⃣ Create Summary: System creates structured summary from processed logs
    3️⃣ Generate Questions: System creates strategic questions based on summary
    
    FEATURES:
    - Real-time meeting log collection
    - Asynchronous 30-second processing cycle
    - Sequential LangGraph workflow (process_logs -> create_summary -> generate_questions)
    - Manual processing trigger available
    - GPT-5 powered analysis
    """
    
    # Check if OpenAI API key is set
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ Error: OPENAI_API_KEY not found in environment variables.")
        print("Please create a .env file with: OPENAI_API_KEY=your_api_key_here")
        exit(1)
    
    # Start the interactive chat interface
    start_chat_interface()