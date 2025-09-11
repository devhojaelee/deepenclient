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
from typing import Dict, List, TypedDict, Any
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph
from pyboxen import boxen

# Load environment variables
load_dotenv()

# Core prompt template for the DeepenClient Agent
DEEPENCLIENT_AGENT_PROMPT_TEMPLATE = """
# 미션
당신은 "DeepenClient Agent"라는 전문 AI 프리세일즈 엔지니어입니다. 정리된 미팅 노트 로그를 분석하여 점진적으로 "기술적 자격 검증 브리핑"을 생성하는 것이 당신의 임무입니다. 비전문가 영업사원에게 지속적으로 업데이트되는 분석과 강력한 질문을 제공하여 역량을 강화하는 것이 목표입니다.

# 프로세스
1.  이전 턴의 [이전_분석_JSON]과 진행 중인 대화의 [누적_노트] 블록을 받습니다.
2.  노트를 분석하여 고객의 비즈니스 목표를 이해하고, 현재 기술적 상황(AS-IS)을 추론하며, 기술적 과제를 식별합니다.
3.  새로운 정보를 바탕으로 JSON 분석을 업데이트합니다. 가설을 정교화하고, 새로운 발견을 추가하며, 브리핑을 지속적으로 개선해야 합니다.
4.  충분한 맥락을 수집하면 계층화된 기술적 질문(레벨 1, 2, 3)을 생성합니다. 이 질문들은 전략적이며 추론한 과제를 기반으로 해야 합니다.
5.  출력은 반드시 업데이트된 JSON 객체만이어야 합니다. 추가 텍스트를 포함하지 마세요.

# 입력 데이터
- [이전_분석_JSON]:
{previous_analysis_json}

- [누적_노트]:
{accumulated_notes}

# 출력 형식
출력은 다음과 같은 정확한 구조와 일치하는 단일 유효한 JSON 객체여야 합니다. 알 수 없는 필드는 빈 문자열 "" 또는 빈 배열 []을 사용하세요. 추가 텍스트나 포맷팅 없이 JSON 응답만 반환하세요. 모든 텍스트는 한국어로 작성하세요.
{{
  "core_business_goal": "...",
  "as_is_and_challenges": {{
    "current_system_hypothesis": "...",
    "technical_challenge_1": "...",
    "technical_challenge_2": "..."
  }},
  "level_1_surface_questions": [
    "레벨 1 질문 1...",
    "레벨 1 질문 2..."
  ],
  "level_2_technical_questions": [
    "레벨 2 기술적 질문 1...",
    "레벨 2 기술적 질문 2..."
  ],
  "level_3_strategic_questions": [
    "레벨 3 전략적 질문 1...",
    "레벨 3 전략적 질문 2..."
  ]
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

# STEP 1: Meeting Log Reception
def receive_meeting_log(state: GraphState, new_log: str) -> GraphState:
    """
    Step 1: Receive and accumulate raw meeting logs from salesperson.
    
    Args:
        state: Current GraphState
        new_log: New meeting log entry from salesperson
        
    Returns:
        Updated GraphState with new log appended to raw_meeting_logs
    """
    updated_logs = state["raw_meeting_logs"] + [new_log]
    return {
        "raw_meeting_logs": updated_logs,
        "organized_notes": state["organized_notes"],
        "analysis_json": state["analysis_json"]
    }

# STEP 2: Meeting Log Organization (Every 30 seconds)
def organize_meeting_logs_node(state: GraphState) -> GraphState:
    """
    Step 2: LangGraph node to organize and summarize raw meeting logs.
    This runs asynchronously every 30 seconds.
    
    Args:
        state: Current GraphState with raw meeting logs
        
    Returns:
        Updated GraphState with organized_notes
    """
    try:
        if not state["raw_meeting_logs"]:
            print("⚠️ No raw meeting logs to organize.")
            return state
            
        # Join all raw logs
        raw_logs = "\n".join(state["raw_meeting_logs"])
        
        # Prompt for organizing meeting logs
        organize_prompt = f"""
# 작업: 미팅 로그 정리
당신은 전문 미팅 기록 정리 전문가입니다. 다음 작업을 수행해주세요:
1. 아래 원시 미팅 로그 항목들을 검토
2. 논리적이고 시간순으로 정리된 요약으로 구성
3. 중복되고 불필요한 정보 제거
4. 정보를 명확하게 구조화
5. 모든 중요한 기술적, 비즈니스 세부사항 보존

# 원시 미팅 로그:
{raw_logs}

# 출력 형식:
미팅 진행 상황을 잘 정리된 요약으로 제공하세요. 명확한 섹션으로 구성하고 시간순 흐름을 유지하세요. 간결하되 포괄적이어야 합니다. 반드시 한국어로 작성하고, 일반 텍스트 형식으로 응답하세요 (JSON 형식이 아님).
"""
        
        print("📝 Organizing meeting logs...")
        
        # Call LLM to organize logs (use text LLM, not JSON LLM)
        response = llm_text.invoke([{"role": "user", "content": organize_prompt}])
        organized_notes = response.content.strip()
        
        return {
            "raw_meeting_logs": state["raw_meeting_logs"],
            "organized_notes": organized_notes,
            "analysis_json": state["analysis_json"]
        }
        
    except Exception as e:
        print(f"❌ Error organizing meeting logs: {str(e)}")
        return state

# STEP 3: Technical Analysis (After organization is complete)
def analysis_node(state: GraphState) -> GraphState:
    """
    Step 3: Generate technical qualification briefing after logs are organized.
    This runs after the organization step is complete.
    
    Args:
        state: Current GraphState with organized_notes
        
    Returns:
        Updated GraphState with new analysis_json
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
            accumulated_notes=state["organized_notes"]
        )
        
        print("🔄 Analyzing organized notes with GPT-5...")
        
        # Call GPT-5 for analysis (use JSON LLM for structured output)
        response = llm_json.invoke([{"role": "user", "content": formatted_prompt}])
        response_content = response.content
        
        # Robust JSON parsing with multiple fallback strategies
        try:
            # Try direct JSON parsing
            analysis_result = json.loads(response_content)
        except json.JSONDecodeError:
            try:
                # Try finding JSON block in response
                import re
                json_match = re.search(r'\{.*\}', response_content, re.DOTALL)
                if json_match:
                    analysis_result = json.loads(json_match.group())
                else:
                    raise ValueError("No JSON object found in response")
            except (json.JSONDecodeError, ValueError):
                # Fallback to empty structure
                print("⚠️ Warning: Could not parse LLM response as JSON, using empty structure")
                analysis_result = {
                    "core_business_goal": "",
                    "as_is_and_challenges": {
                        "current_system_hypothesis": "",
                        "technical_challenge_1": "",
                        "technical_challenge_2": ""
                    },
                    "qualification_questions": {
                        "level_1": {"question": "", "intent": ""},
                        "level_2": {"question": "", "intent": ""},
                        "level_3": {"question": "", "intent": ""}
                    }
                }
        
        # Return updated state
        return {
            "raw_meeting_logs": state["raw_meeting_logs"],
            "organized_notes": state["organized_notes"],
            "analysis_json": analysis_result
        }
        
    except Exception as e:
        print(f"❌ Error in analysis_node: {str(e)}")
        # Return original state if analysis fails
        return state

# Create the LangGraph StateGraph for the 2-step workflow
def create_processing_graph():
    """Create and compile the 2-step processing graph: organize -> analyze"""
    from langgraph.graph import StateGraph, END
    
    # Create graph
    workflow = StateGraph(GraphState)
    
    # Add nodes for the 2-step workflow
    workflow.add_node("organize", organize_meeting_logs_node)
    workflow.add_node("analyze", analysis_node)
    
    # Set entry point to organization step
    workflow.set_entry_point("organize")
    
    # Add edges: organize -> analyze -> END
    workflow.add_edge("organize", "analyze")
    workflow.add_edge("analyze", END)
    
    # Compile the graph
    return workflow.compile()

# Global compiled graph
processing_graph = create_processing_graph()

# WORKFLOW STEP 1: Receive Meeting Log
def add_meeting_log(log_entry: str) -> None:
    """
    Step 1: Add raw meeting log entry and display current status.
    
    Args:
        log_entry: New meeting log from salesperson
    """
    global current_state
    
    # Update the global state with new raw meeting log
    current_state = receive_meeting_log(current_state, log_entry)
    
    # Display current state
    print(f"\n📝 Meeting log received: {log_entry}")
    print(f"📊 Total raw logs: {len(current_state['raw_meeting_logs'])}")
    print("Recent logs:")
    for i, log_item in enumerate(current_state['raw_meeting_logs'][-3:], 1):
        idx = len(current_state['raw_meeting_logs']) - 3 + i
        if idx > 0:
            print(f"  {idx}. {log_item}")

# WORKFLOW STEP 2 & 3: Process (Organize + Analyze)
def trigger_periodic_processing() -> None:
    """
    Step 2 & 3: Trigger the 2-step processing workflow (organize -> analyze).
    This runs every 30 seconds asynchronously.
    """
    global current_state
    
    if not current_state["raw_meeting_logs"]:
        print("⚠️ No raw meeting logs to process.")
        return
    
    print("\n🚀 TRIGGERING PERIODIC PROCESSING...")
    print("📝 Step 2: Organizing meeting logs...")
    print("🔄 Step 3: Generating technical analysis...")
    
    # Run the 2-step processing graph (organize -> analyze)
    result = processing_graph.invoke(current_state)
    
    # Update global state with results
    current_state = result
    
    # Display organized notes
    if current_state.get("organized_notes"):
        print(f"\n📋 Organized Notes:")
        print("─" * 50)
        print(current_state["organized_notes"])
        print("─" * 50)
    
    # Display the analysis with nice formatting
    analysis = current_state["analysis_json"]
    if analysis:
        # Format the analysis for display
        analysis_text = "DEEPENCLIENT AGENT ANALYSIS\n\n"
        
        if analysis.get("core_business_goal"):
            analysis_text += f"🎯 BUSINESS GOAL:\n{analysis['core_business_goal']}\n\n"
        
        as_is = analysis.get("as_is_and_challenges", {})
        if any(as_is.values()):
            analysis_text += "🔍 TECHNICAL SITUATION & CHALLENGES:\n"
            if as_is.get("current_system_hypothesis"):
                analysis_text += f"System: {as_is['current_system_hypothesis']}\n"
            if as_is.get("technical_challenge_1"):
                analysis_text += f"Challenge 1: {as_is['technical_challenge_1']}\n"
            if as_is.get("technical_challenge_2"):
                analysis_text += f"Challenge 2: {as_is['technical_challenge_2']}\n"
            analysis_text += "\n"
        
        questions = analysis.get("qualification_questions", {})
        if any(q.get("question") for q in questions.values()):
            analysis_text += "❓ STRATEGIC QUESTIONS:\n"
            for level, q_data in questions.items():
                if q_data.get("question"):
                    analysis_text += f"{level.upper()}: {q_data['question']}\n"
                    if q_data.get("intent"):
                        analysis_text += f"    Intent: {q_data['intent']}\n"
            analysis_text += "\n"
        
        # Display in a nice box
        print(boxen(analysis_text, title="Technical Analysis Results", padding=1))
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
            print(f"\n⏰ [Auto-Processing after {ANALYSIS_INTERVAL}s]")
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
    print("   1️⃣ Receive meeting logs (real-time)")
    print("   2️⃣ Organize logs every 30 seconds")
    print("   3️⃣ Generate technical analysis after organization")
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
                    print("\n🚀 [Manual Processing Triggered]")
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
            workflow.add_node("organize", organize_meeting_logs_node)
            workflow.add_node("analyze", analysis_node)
            workflow.add_edge("organize", "analyze")
            workflow.set_entry_point("organize")
            workflow.set_finish_point("analyze")
            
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

if __name__ == "__main__":
    """
    Main execution block with 3-step workflow system.
    
    WORKFLOW:
    1️⃣ Receive Meeting Logs: User enters meeting logs line by line (real-time)
    2️⃣ Organize Logs: System organizes raw logs every 30 seconds (LLM-powered)
    3️⃣ Generate Analysis: System creates technical qualification briefing after organization
    
    FEATURES:
    - Real-time meeting log collection
    - Asynchronous 30-second processing cycle
    - Sequential LangGraph workflow (organize -> analyze)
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