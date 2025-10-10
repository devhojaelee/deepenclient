"""
Phase 2: Meeting Intelligence Agent - Real-time Meeting Analysis System

This is the Phase 2 agent that handles real-time meeting analysis with enhanced
context from Phase 1 prospect research data. It integrates with the multi-agent
prospect research system to provide contextually-aware meeting insights.

Required Dependencies:
pip install langgraph langchain langchain_openai python-dotenv pyboxen

Environment Setup:
Create a .env file in the same directory with:
OPENAI_API_KEY=your_openai_api_key_here

Architecture:
This system implements enhanced meeting analysis flows:
1. Note Accumulation: Sales rep adds notes to central state
2. Context Integration: Load Phase 1 prospect research data
3. Enhanced Analysis: Timer triggers LLM analysis with research context
4. Contextual Questions: Generate informed questions based on research
"""

import json
import os
import re
import sys
from datetime import datetime
from typing import Dict, List, TypedDict, Any, Optional, Union
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph
from pyboxen import boxen

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import Phase 1 research capability
try:
    from database.models import Company
    from config import Phase2Config
except ImportError as e:
    print(f"Warning: Could not import some utilities: {e}")
    print("Phase 1 integration will be limited.")



# Load environment variables
load_dotenv()

# LLM Manager class for robust analysis
class LLMManager:
    """Centralized LLM management for the DeepenClient system"""

    def __init__(self, model: str = "gpt-5", temperature: float = 0.0):
        """
        Initialize LLM Manager

        Args:
            model: OpenAI model to use
            temperature: Temperature for LLM responses (0.0 for consistent results)
        """
        self.model = model
        self.temperature = temperature

        # Initialize LLMs for different purposes
        self.text_llm = ChatOpenAI(
            model=self.model,
            temperature=self.temperature
        )

        self.json_llm = ChatOpenAI(
            model=self.model,
            temperature=self.temperature,
            model_kwargs={"response_format": {"type": "json_object"}}
        )

    def analyze_with_fallback(self,
                            system_prompt: str,
                            user_input: str,
                            expected_json: bool = True,
                            fallback_structure: Optional[Dict[str, Any]] = None) -> Union[str, Dict[str, Any]]:
        """
        Analyze with automatic fallback handling

        Args:
            system_prompt: System instruction
            user_input: Input to analyze
            expected_json: Whether JSON response is expected
            fallback_structure: Fallback structure if parsing fails

        Returns:
            Analysis result (string or dictionary based on expected_json)
        """
        try:
            if expected_json:
                result = self.generate_json_response(system_prompt, user_input)

                # If empty result and fallback provided, use fallback
                if not result and fallback_structure:
                    print("⚠️ Using fallback structure due to parsing failure")
                    return fallback_structure

                return result
            else:
                return self.generate_text_response(system_prompt, user_input)

        except Exception as e:
            print(f"❌ Analysis failed: {str(e)}")

            if expected_json:
                return fallback_structure or {}
            else:
                return ""

    def generate_text_response(self, system_prompt: str, user_input: str) -> str:
        """
        Generate a text response using the text LLM

        Args:
            system_prompt: System instruction for the LLM
            user_input: User input to process

        Returns:
            Generated text response
        """
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ]

            response = self.text_llm.invoke(messages)
            return response.content

        except Exception as e:
            print(f"Text generation failed: {str(e)}")
            return ""

    def generate_json_response(self, system_prompt: str, user_input: str) -> Dict[str, Any]:
        """
        Generate a JSON response using the JSON LLM

        Args:
            system_prompt: System instruction for the LLM
            user_input: User input to process

        Returns:
            Parsed JSON response as dictionary
        """
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ]

            response = self.json_llm.invoke(messages)
            return LLMManager.parse_json_response(response.content)

        except Exception as e:
            print(f"JSON generation failed: {str(e)}")
            return {}

    @staticmethod
    def parse_json_response(response_text: str) -> Dict[str, Any]:
        """
        Parse JSON response with multiple fallback strategies

        Args:
            response_text: Raw response text from LLM

        Returns:
            Parsed JSON as dictionary
        """
        # Strategy 1: Direct JSON parsing
        try:
            result = json.loads(response_text)
            return result
        except json.JSONDecodeError:
            pass

        # Strategy 2: Extract JSON from markdown code blocks
        try:
            json_match = re.search(r'```(?:json)?\s*\n(.*?)\n```', response_text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))
        except json.JSONDecodeError:
            pass

        # Strategy 3: Find largest JSON object in text
        try:
            json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
            matches = re.findall(json_pattern, response_text, re.DOTALL)
            if matches:
                # Try parsing the largest match
                largest_match = max(matches, key=len)
                return json.loads(largest_match)
        except json.JSONDecodeError:
            pass

        # Strategy 4: Simple JSON pattern extraction
        try:
            simple_pattern = r'\{.*\}'
            match = re.search(simple_pattern, response_text, re.DOTALL)
            if match:
                return json.loads(match.group())
        except json.JSONDecodeError:
            pass

        print("Failed to parse JSON response with all strategies")
        return {}



class GraphState(TypedDict):
    """Enhanced state definition for the Meeting Intelligence system"""
    raw_meeting_logs: List[str]  # Raw meeting logs from salesperson
    organized_notes: str  # Organized and summarized notes
    analysis_json: Dict[str, Any]  # Current analysis result from LLM
    # Phase 1 integration fields
    company_name: str  # Company being analyzed
    phase1_context: Dict[str, Any]  # Phase 1 research data for context
    enhanced_analysis: Dict[str, Any]  # Analysis enhanced with Phase 1 context

# Global state to simulate the central state management
current_state: GraphState = {
    "raw_meeting_logs": [],
    "organized_notes": "",
    "analysis_json": {},
    "company_name": "",
    "phase1_context": {},
    "enhanced_analysis": {}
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

# Initialize LLM Manager for robust analysis
try:
    llm_manager = LLMManager()
except Exception as e:
    llm_manager = None
    print(f"Warning: LLMManager initialization failed: {str(e)}")
    print("System will use fallback mode with basic error handling")


# Phase 1 Integration Functions
def load_phase1_context(company_name: str, user_id: int = 1) -> Dict[str, Any]:
    """
    Load Phase 1 research data for the specified company

    Args:
        company_name: Name of the company to load research for
        user_id: User ID for database lookup

    Returns:
        Dictionary containing Phase 1 research data
    """
    try:
        if not Company:
            print("⚠️ Database not available, Phase 1 context disabled")
            return {}

        companies = Company.get_user_companies(user_id)

        for company in companies:
            if company['company_name'].lower() == company_name.lower():
                research_data = json.loads(company['research_data'])
                print(f"✅ Loaded Phase 1 context for {company_name}")
                return research_data

        print(f"⚠️ No Phase 1 research found for {company_name}")
        return {}

    except Exception as e:
        print(f"❌ Failed to load Phase 1 context: {str(e)}")
        return {}

def enhance_meeting_logs_with_context(raw_logs: List[str], phase1_context: Dict[str, Any]) -> str:
    """
    Enhance meeting logs with Phase 1 research context

    Args:
        raw_logs: Raw meeting logs
        phase1_context: Phase 1 research data

    Returns:
        Enhanced meeting summary with context
    """
    if not phase1_context:
        return "\n".join(raw_logs)

    try:
        # Extract key information from Phase 1 research
        company_name = phase1_context.get("company_name", "Unknown Company")
        industry_analysis = phase1_context.get("industry_analysis", {})
        business_analysis = phase1_context.get("business_analysis", {})

        context_summary = f"""
=== PHASE 1 RESEARCH CONTEXT ===
Company: {company_name}

Industry Context:
- Industry: {industry_analysis.get('industry', 'Not available')}
- Key Keywords: {', '.join(industry_analysis.get('key_keywords', []))}

Business Context:
- Business Model: {business_analysis.get('business_model', 'Not available')}
- Revenue Streams: {', '.join(business_analysis.get('revenue_streams', []))}
- Competitors: {', '.join([c.get('name', 'Unknown') for c in business_analysis.get('competitors', [])])}

=== MEETING LOGS ===
"""

        meeting_logs = "\n".join(raw_logs)
        return context_summary + meeting_logs

    except Exception as e:
        print(f"❌ Failed to enhance meeting logs: {str(e)}")
        return "\n".join(raw_logs)

def generate_contextual_questions(analysis_json: Dict[str, Any], phase1_context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate questions enhanced with Phase 1 research context

    Args:
        analysis_json: Current meeting analysis
        phase1_context: Phase 1 research data

    Returns:
        Enhanced analysis with contextual questions
    """
    if not phase1_context:
        return analysis_json

    try:
        # Create prompt for contextual question generation
        system_prompt = """You are an expert B2B sales intelligence analyst. Generate technical questions based on:

1. Current meeting analysis
2. Phase 1 research context about the company

Focus on questions that leverage the research context to dig deeper into pain points and technical challenges.

OUTPUT FORMAT: JSON with enhanced questions organized by levels (1, 2, 3)"""

        context_data = f"""
MEETING ANALYSIS:
{json.dumps(analysis_json, ensure_ascii=False, indent=2)}

PHASE 1 RESEARCH CONTEXT:
{json.dumps(phase1_context, ensure_ascii=False, indent=2)}
"""

        # Use LLMManager with fallback for robustness
        if llm_manager:
            enhanced_analysis = llm_manager.analyze_with_fallback(
                system_prompt=system_prompt,
                user_input=context_data,
                expected_json=True,
                fallback_structure=analysis_json  # Return original if fails
            )
        else:
            # Fallback to basic method
            response = llm_json.invoke([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": context_data}
            ])
            enhanced_analysis = LLMManager.parse_json_response(response.content) or analysis_json

        # Merge with existing analysis
        if enhanced_analysis and enhanced_analysis != analysis_json:
            analysis_json.update(enhanced_analysis)

        return analysis_json

    except Exception as e:
        print(f"❌ Failed to generate contextual questions: {str(e)}")
        return analysis_json

def set_company_context(company_name: str, user_id: int = 1):
    """
    Set the company context for the current meeting session

    Args:
        company_name: Name of the company for this meeting
        user_id: User ID for database operations
    """
    global current_state

    current_state["company_name"] = company_name
    current_state["phase1_context"] = load_phase1_context(company_name, user_id)

    if current_state["phase1_context"]:
        print(f"🎯 Company context set for: {company_name}")
        print(f"📊 Phase 1 research data loaded successfully")
    else:
        print(f"⚠️ No Phase 1 research available for: {company_name}")
        print(f"💡 Tip: Run Phase 1 research first for enhanced analysis")

# Phase 2 Multi-Agent System Classes

class LogProcessor:
    """Agent responsible for meeting log processing and validation"""

    @staticmethod
    def process_meeting_logs_node(state: GraphState) -> GraphState:
        """
        Step 1: Process and validate meeting logs within LangGraph workflow.

        Args:
            state: Current GraphState with raw meeting logs

        Returns:
            Updated GraphState with processed meeting logs
        """
        try:
            print("⚙️ Step 1: LogProcessor - Processing meeting logs...")

            if not state["raw_meeting_logs"]:
                print("⚠️ No raw meeting logs to process.")
                return state

            # Basic processing and validation
            processed_logs = []
            for log in state["raw_meeting_logs"]:
                if log.strip():  # Remove empty logs
                    processed_logs.append(log.strip())

            print(f"✅ LogProcessor: Processed {len(processed_logs)} meeting logs")

            return {
                "raw_meeting_logs": processed_logs,
                "organized_notes": state["organized_notes"],
                "analysis_json": state["analysis_json"],
                "company_name": state.get("company_name", ""),
                "phase1_context": state.get("phase1_context", {}),
                "enhanced_analysis": state.get("enhanced_analysis", {})
            }

        except Exception as e:
            print(f"❌ LogProcessor Error: {str(e)}")
            return state

class SummaryOrganizer:
    """Agent responsible for creating structured meeting summaries"""

    @staticmethod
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

            print("📝 Step 2: SummaryOrganizer - Creating meeting summary...")

            # Basic summary creation without Phase 1 context (handled by ContextualAnalyst)
            enhanced_logs = "\n".join(state["raw_meeting_logs"])

            # Get current date and time
            current_datetime = datetime.now().strftime("%Y년 %m월 %d일 %H:%M")

            # Prompt for organizing meeting logs in structured template format
            organize_prompt = f"""
# 작업: 미팅 로그 정리
당신은 전문 미팅 기록 정리 전문가입니다. 아래 원시 미팅 로그를 분석하여 구조화된 템플릿에 정보를 채워넣어 주세요.

# 미팅 로그:
{enhanced_logs}

# 출력 형식 (반드시 아래 템플릿을 사용하여 정보를 채워넣으세요):

## 회의 정보
- 일시: {current_datetime}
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

            # Call LLM to organize logs (use text LLM, not JSON LLM)
            response = llm_text.invoke([{"role": "user", "content": organize_prompt}])
            organized_notes = response.content.strip()

            print(f"✅ SummaryOrganizer: Created structured meeting summary")

            return {
                "raw_meeting_logs": state["raw_meeting_logs"],
                "organized_notes": organized_notes,
                "analysis_json": state["analysis_json"],
                "company_name": state.get("company_name", ""),
                "phase1_context": state.get("phase1_context", {}),
                "enhanced_analysis": state.get("enhanced_analysis", {})
            }

        except Exception as e:
            print(f"❌ SummaryOrganizer Error: {str(e)}")
            return state


class ContextualAnalyst:
    """Agent responsible for Phase 1 context integration and enhanced analysis"""

    @staticmethod
    def contextual_analysis_node(state: GraphState) -> GraphState:
        """
        Step 3: Integrate Phase 1 context with meeting summary for enhanced analysis.

        Args:
            state: Current GraphState with organized_notes and optional phase1_context

        Returns:
            Updated GraphState with enhanced_analysis
        """
        try:
            print("🎯 Step 3: ContextualAnalyst - Integrating Phase 1 context...")

            if not state["organized_notes"]:
                print("⚠️ No organized notes available for contextual analysis.")
                return state

            # Check if Phase 1 context is available
            if state.get("phase1_context"):
                enhanced_analysis = ContextualAnalyst._enhance_with_phase1_context(
                    state["organized_notes"],
                    state["phase1_context"]
                )
                print("✅ ContextualAnalyst: Enhanced analysis with Phase 1 research context")
            else:
                # Perform basic technical analysis without Phase 1 context
                enhanced_analysis = ContextualAnalyst._basic_technical_analysis(state["organized_notes"])
                print("✅ ContextualAnalyst: Performed basic technical analysis (no Phase 1 context)")

            return {
                "raw_meeting_logs": state["raw_meeting_logs"],
                "organized_notes": state["organized_notes"],
                "analysis_json": state["analysis_json"],
                "company_name": state.get("company_name", ""),
                "phase1_context": state.get("phase1_context", {}),
                "enhanced_analysis": enhanced_analysis
            }

        except Exception as e:
            print(f"❌ ContextualAnalyst Error: {str(e)}")
            return state

    @staticmethod
    def _enhance_with_phase1_context(organized_notes: str, phase1_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enhance meeting notes with Phase 1 research context

        Args:
            organized_notes: Structured meeting summary
            phase1_context: Phase 1 research data

        Returns:
            Enhanced analysis with Phase 1 integration
        """
        try:
            # Create prompt for enhanced contextual analysis using centralized utility
            system_prompt, context_summary = create_contextual_analysis_prompt(organized_notes, phase1_context)

            # Use LLMManager with fallback for robustness
            if llm_manager:
                enhanced_analysis = llm_manager.analyze_with_fallback(
                    system_prompt=system_prompt,
                    user_input=context_summary,
                    expected_json=True,
                    fallback_structure={
                        "contextual_insights": "Phase 1 context analysis failed",
                        "enhanced_questions": [],
                        "research_integration": "Limited integration due to analysis failure"
                    }
                )
            else:
                # Fallback to basic method
                response = llm_json.invoke([
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": context_summary}
                ])
                enhanced_analysis = LLMManager.parse_json_response(response.content)

            return enhanced_analysis if enhanced_analysis else {}

        except Exception as e:
            print(f"❌ Failed to enhance with Phase 1 context: {str(e)}")
            return {}

    @staticmethod
    def _basic_technical_analysis(organized_notes: str) -> Dict[str, Any]:
        """
        Perform basic technical analysis without Phase 1 context

        Args:
            organized_notes: Structured meeting summary

        Returns:
            Basic technical analysis results
        """
        try:
            # Create prompt for basic technical analysis using centralized utility
            system_prompt, analysis_input = create_basic_technical_analysis_prompt(organized_notes)

            # Use LLMManager with fallback for robustness
            if llm_manager:
                basic_analysis = llm_manager.analyze_with_fallback(
                    system_prompt=system_prompt,
                    user_input=analysis_input,
                    expected_json=True,
                    fallback_structure={
                        "technical_keywords": [],
                        "technical_environment": {
                            "current_systems": "Unable to determine from meeting notes",
                            "technical_challenges": "Analysis failed",
                            "key_insights": []
                        },
                        "sales_understanding_notes": ["Basic technical analysis failed"]
                    }
                )
            else:
                # Fallback to basic method
                response = llm_json.invoke([
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": analysis_input}
                ])
                basic_analysis = LLMManager.parse_json_response(response.content)

            return basic_analysis if basic_analysis else {}

        except Exception as e:
            print(f"❌ Failed to perform basic technical analysis: {str(e)}")
            return {}


# Prompt Templates for Meeting Intelligence

def create_technical_questions_prompt(previous_analysis_json: str, organized_notes: str, enhanced_context: str = "") -> str:
    """Create prompt for generating technical questions based on meeting analysis"""

    base_prompt = f"""
# 역할
당신은 "DeepenClient Agent"라는 글로벅 빅테크에서 근무하는 30년 경력의 Solutions Architect입니다. 당신의 임무는 정리된 회의 노트를 분석하여, 기술적 이해도가 낮은 세일즈 담당자가 고객의 기술적 상황을 효과적으로 digging할 수 있도록 맞춤형 질문을 생성하는 것입니다.

# 핵심 임무
1. 고객의 현재 기술 스택을 명확히 파악한다.
2. 고객이 기술적으로 어떤 문제를 겪고있는지, 그리고 그 문제를 왜 해결하려고 하는지 파악한다.
3. 고객의 기술적 문제를 다각도로 이해하기 위해 필요한 질문들을 생성한다.

# 이전 분석 결과 (JSON):
{previous_analysis_json}

# 현재 정리된 미팅 노트:
{organized_notes}

- 이전 분석이 있다면 새로운 정보를 통합하여 개선된 분석을 제공하세요

# 출력 형식
반드시 아래 JSON 형식으로만 응답하세요. 다른 텍스트는 포함하지 마세요.

{{
    "core_business_goal": "고객의 핵심 비즈니스 목표 요약",
    "as_is_and_challenges": {{
        "current_system_hypothesis": "현재 시스템에 대한 가설",
        "technical_challenge_1": "첫 번째 기술적 도전과제",
        "technical_challenge_2": "두 번째 기술적 도전과제"
    }},
    "level_1_surface_questions": [
        "표면적 질문들 - 기본적인 정보 확인용",
        "예: 현재 어떤 기술을 사용하고 계신가요?"
    ],
    "level_2_technical_questions": [
        "기술적 깊이 질문들 - 구체적인 기술적 문제 파악용",
        "예: 현재 시스템에서 어떤 병목현상을 겪고 계신가요?"
    ],
    "level_3_technical_questions": [
        "기술적 심화 질문들 - 비즈니스 임팩트와 연결된 심화 기술 질문",
        "예: 이 기술적 문제가 비즈니스에 어떤 영향을 미치고 있나요?"
    ]
}}

중요사항:
- 모든 응답은 한국어로 작성
- 각 레벨별 질문은 최소 1개, 최대 5개 생성
- 질문은 고객의 구체적 상황에 맞춰 맞춤형으로 생성
- JSON 형식을 정확히 준수
"""

    if enhanced_context:
        base_prompt += enhanced_context

    return base_prompt


def create_captured_context_prompt(meeting_summary: str) -> str:
    """Create prompt for generating captured context with technical keywords for sales teams"""

    # Extract keywords from "## 기술적 키워드" section in meeting summary
    extracted_keywords = []
    try:
        import re
        # Find the section between "## 기술적 키워드" and the next "##" or end
        keyword_section_match = re.search(r'## 기술적 키워드\s*\n(.*?)(?=\n##|\Z)', meeting_summary, re.DOTALL)
        if keyword_section_match:
            keyword_text = keyword_section_match.group(1).strip()
            # Extract keywords (split by comma, newline, or bullet points)
            raw_keywords = re.split(r'[,\n•\-]+', keyword_text)
            extracted_keywords = [k.strip() for k in raw_keywords if k.strip() and k.strip() != '[미기재]']
    except Exception as e:
        print(f"⚠️ Failed to extract keywords from summary: {e}")

    # Build mandatory keywords instruction
    mandatory_keywords_instruction = ""
    if extracted_keywords:
        keywords_list = ", ".join(extracted_keywords)
        mandatory_keywords_instruction = f"""

**필수 설명 키워드**: 미팅 요약의 "기술적 키워드" 섹션에서 추출된 다음 키워드들을 반드시 모두 설명해야 합니다:
{keywords_list}

위 키워드들은 technical_keywords 배열에 반드시 포함되어야 합니다. 누락하지 마세요!
"""

    return f"""당신은 미팅 요약을 분석하여 세일즈 담당자를 위한 기술적 컨텍스트를 추출하는 전문가입니다.

**핵심 원칙**: 기술 용어를 설명할 때는 비전공자가 이해할 수 있도록 최대한 쉽게 설명하세요.
{mandatory_keywords_instruction}

미팅 요약:
{meeting_summary}

아래 JSON 형식으로만 응답하세요. 다른 텍스트나 설명은 절대 포함하지 마세요.

JSON 스키마:

{{
  "technical_keywords": [
    {{
      "term": "고객이 언급한 기술 키워드",
      "definition": "기술 용어의 정의 (전문 용어 사용 최소화, 쉬운 설명)",
      "customer_context": "고객이 이 기술을 언급한 맥락",
      "understanding_tip": "세일즈가 이 기술을 이해하기 위한 팁 (쉬운 용어로)"
    }}
  ],
  "technical_environment": {{
    "current_systems": "고객의 현재 기술 시스템 설명 (쉬운 용어로)",
    "technical_challenges": "고객이 언급한 기술적 문제점들 (쉬운 용어로)",
    "key_insights": ["세일즈가 알아야 할 고객의 기술적 상황"]
  }},
  "sales_understanding_notes": [
    "세일즈가 고객과의 대화에서 이해해야 할 핵심 기술적 포인트들"
  ]
}}

중요:
- 반드시 위의 JSON 스키마를 정확히 따라주세요
- 다른 설명 텍스트 없이 오직 JSON만 출력하세요
- 모든 문자열은 따옴표로 감싸주세요
- 미팅 요약의 "기술적 키워드" 섹션에 있는 모든 키워드를 반드시 설명하세요
- 모든 기술 용어를 설명할 때는, 비전공자가 이해할 수 있도록 최대한 쉽게 설명해야합니다
- technical_keywords 배열에는 최소 1개 이상의 키워드를 포함하세요
"""


def create_simple_questions_prompt(summary: str) -> str:
    """Create prompt for generating simple technical questions (fast fallback mode)"""

    return f"""
당신은 전세계 최고의 technical presales engineer입니다.
다음 미팅 요약을 바탕으로 고객에게 물어봐야 할 핵심 질문을 생성해주세요.
기술을 전혀 모르는 영업 담당자가 읽는다고 생각하고, 최대한 쉽고 일반적인 용어를 사용하고, 줄임말은 지양합니다.
그리고 질문의 앞뒤 논리가 일관되어야 합니다.
**중요** : 미팅의 내용과 동떨어진 질문은 아닌지 한번 더 생각하세요.

미팅 요약:
{summary}

JSON 형태로 응답:
{{"questions": ["질문1", "질문2", "질문3", "질문4", "질문5"]}}

다만 질문의 갯수는 필요에 따라 증감할 수 있습니다.
"""


def create_contextual_analysis_prompt(organized_notes: str, phase1_context: Dict[str, Any]) -> str:
    """Create prompt for Phase 1 context integration and enhanced analysis"""

    # Extract key information from Phase 1 research
    company_name = phase1_context.get("company_name", "Unknown Company")
    industry_analysis = phase1_context.get("industry_analysis", {})
    business_analysis = phase1_context.get("business_analysis", {})

    # Create comprehensive context summary
    context_summary = f"""
=== PHASE 1 RESEARCH CONTEXT ===
Company: {company_name}

Industry Context:
- Industry: {industry_analysis.get('industry', 'Not available')}
- Key Keywords: {', '.join(industry_analysis.get('key_keywords', []))}
- Industry Overview: {industry_analysis.get('industry_overview', 'Not available')}

Business Context:
- Business Model: {business_analysis.get('business_model', 'Not available')}
- Revenue Streams: {', '.join(business_analysis.get('revenue_streams', []))}
- Competitors: {', '.join([c.get('name', 'Unknown') for c in business_analysis.get('competitors', [])])}

=== MEETING SUMMARY ===
{organized_notes}
"""

    system_prompt = """You are an expert B2B sales intelligence analyst. Analyze the meeting summary with Phase 1 research context to generate enhanced insights.

Focus on:
1. How the meeting discussion relates to the company's industry and business model
2. Technical challenges in context of their business environment
3. Strategic opportunities based on industry knowledge
4. Competitive considerations from research data

OUTPUT FORMAT: JSON with enhanced contextual analysis"""

    return system_prompt, context_summary


def create_basic_technical_analysis_prompt(organized_notes: str) -> str:
    """Create prompt for basic technical analysis without Phase 1 context"""

    system_prompt = """You are a technical business analyst. Analyze the meeting summary to extract:

1. Technical keywords and concepts mentioned
2. Current technical environment assessment
3. Business pain points and technical challenges
4. Key insights for sales team understanding

OUTPUT FORMAT: JSON with technical analysis findings"""

    return system_prompt, organized_notes

class QuestionGenerator:
    """Agent responsible for generating technical questions based on enhanced analysis"""

    @staticmethod
    def generate_technical_questions_node(state: GraphState) -> GraphState:
        """
        Step 4: Generate technical questions based on enhanced analysis.

        Args:
            state: Current GraphState with organized_notes and enhanced_analysis

        Returns:
            Updated GraphState with analysis_json containing technical questions
        """
        try:
            if not state["organized_notes"]:
                print("⚠️ No organized notes available for question generation.")
                return state

            print("❓ Step 4: QuestionGenerator - Generating technical questions...")

            # Use enhanced analysis from ContextualAnalyst if available
            enhanced_analysis = state.get("enhanced_analysis", {})

            # Format the prompt template using organized notes and enhanced analysis
            analysis_json = state["analysis_json"] if isinstance(state["analysis_json"], dict) else {}
            previous_analysis = json.dumps(analysis_json, ensure_ascii=False, indent=2)

            # Include enhanced analysis in the context
            if enhanced_analysis:
                enhanced_context = f"""

=== ENHANCED CONTEXTUAL ANALYSIS ===
{json.dumps(enhanced_analysis, ensure_ascii=False, indent=2)}
"""
            else:
                enhanced_context = ""

            # Create simple questions prompt using centralized utility
            formatted_prompt = create_simple_questions_prompt(state["organized_notes"])

            print("🔍 Analyzing meeting content with enhanced context for technical insights...")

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
                print("✅ QuestionGenerator: Successfully parsed JSON response")
                print(f"🔍 Parsed JSON keys: {list(analysis_result.keys()) if isinstance(analysis_result, dict) else 'Not a dict'}")
            except (json.JSONDecodeError, ValueError) as e:
                print(f"⚠️ QuestionGenerator Warning: Could not parse LLM response as JSON ({str(e)}), using empty structure")
                analysis_result = {
                    "questions": []
                }

            # Return updated state with all fields
            return {
                "raw_meeting_logs": state["raw_meeting_logs"],
                "organized_notes": state["organized_notes"],
                "analysis_json": analysis_result,
                "company_name": state.get("company_name", ""),
                "phase1_context": state.get("phase1_context", {}),
                "enhanced_analysis": state.get("enhanced_analysis", {})
            }

        except Exception as e:
            print(f"❌ QuestionGenerator Error: {str(e)}")
            print(f"❌ Error type: {type(e)}")
            print(f"❌ State keys: {list(state.keys())}")
            import traceback
            print(f"❌ Full traceback: {traceback.format_exc()}")
            # Return original state if analysis fails
            return state

# Create the LangGraph StateGraph for the 4-agent workflow
def create_processing_graph():
    """Create and compile the 4-agent processing graph:
    process_logs -> create_summary -> contextual_analysis -> generate_questions"""
    from langgraph.graph import StateGraph, END

    # Create graph
    workflow = StateGraph(GraphState)

    # Add nodes for the 4-agent workflow
    workflow.add_node("process_logs", LogProcessor.process_meeting_logs_node)
    workflow.add_node("create_summary", SummaryOrganizer.create_meeting_summary_node)
    workflow.add_node("contextual_analysis", ContextualAnalyst.contextual_analysis_node)
    workflow.add_node("generate_questions", QuestionGenerator.generate_technical_questions_node)

    # Set entry point to log processing step
    workflow.set_entry_point("process_logs")

    # Add edges: process_logs -> create_summary -> contextual_analysis -> generate_questions -> END
    workflow.add_edge("process_logs", "create_summary")
    workflow.add_edge("create_summary", "contextual_analysis")
    workflow.add_edge("contextual_analysis", "generate_questions")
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
    
    print("\n🚀 STARTING 4-AGENT ANALYSIS WORKFLOW...")

    # Run the 4-agent processing graph (process_logs -> create_summary -> contextual_analysis -> generate_questions)
    # Each agent will print its own progress message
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
            display_text += "❓ 적응형 기술 질문:\n"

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

# CLI interface removed - this agent is now only used through web API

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
            workflow.add_node("process_logs", LogProcessor.process_meeting_logs_node)
            workflow.add_node("create_summary", SummaryOrganizer.create_meeting_summary_node)
            workflow.add_node("contextual_analysis", ContextualAnalyst.contextual_analysis_node)
            workflow.add_node("generate_questions", QuestionGenerator.generate_technical_questions_node)
            workflow.add_edge("process_logs", "create_summary")
            workflow.add_edge("create_summary", "contextual_analysis")
            workflow.add_edge("contextual_analysis", "generate_questions")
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
        Generate technical analysis and questions from existing meeting summary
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
            result = QuestionGenerator.generate_technical_questions_node(analysis_state)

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

    def generate_simple_technical_questions(self, summary: str) -> List[str]:
        """
        Generate simple technical questions directly from summary without complex analysis
        Fast fallback for when full analysis times out

        Args:
            summary: Meeting summary text

        Returns:
            List of technical questions
        """
        try:
            print("⚡ Generating simple technical questions (fast mode)...")

            # Create simple questions prompt using centralized utility
            simple_prompt = create_simple_questions_prompt(summary)

            # Quick generation with text LLM
            response = self.text_llm.invoke(simple_prompt)
            response_text = response.content if hasattr(response, 'content') else str(response)

            # Try to parse JSON
            import json
            import re

            # Simple JSON extraction
            json_match = re.search(r'\{[^{}]*"questions"[^{}]*\[[^\]]*\][^{}]*\}', response_text, re.DOTALL)
            if json_match:
                try:
                    data = json.loads(json_match.group(0))
                    if "questions" in data:
                        questions = data["questions"]
                        print(f"✅ Generated {len(questions)} simple technical questions")
                        return questions[:8]
                except:
                    pass

            print("⚠️ Fallback: Using default technical questions")
            return [
                "이 프로젝트를 추진하게 된 주요 배경과 목표는 무엇인가요?",
                "현재 시스템의 한계점이나 개선이 필요한 부분은 무엇인가요?",
                "성공적인 구현을 위한 핵심 성공 지표(KPI)는 무엇인가요?",
                "프로젝트 진행 시 예상되는 주요 리스크나 우려사항이 있나요?",
                "의사결정 프로세스와 승인 절차는 어떻게 되나요?",
                "예산 범위와 일정에 대한 제약사항이 있나요?",
                "기존 시스템과의 통합이나 데이터 마이그레이션이 필요한가요?"
            ]

        except Exception as e:
            print(f"❌ Error in simple question generation: {e}")
            return [
                "현재 직면하고 있는 주요 과제는 무엇인가요?",
                "이 프로젝트의 성공을 어떻게 측정하실 예정인가요?",
                "의사결정에 참여하는 주요 이해관계자는 누구인가요?",
                "프로젝트 예산과 일정은 어떻게 되나요?",
                "기술적 요구사항이나 제약사항이 있나요?"
            ]


    def process_meeting_summary_only(self) -> Dict[str, Any]:
        """
        Process meeting logs to generate summary only (Steps 1 and 2 only)
        This method only runs: process_logs -> create_summary (no questions generation)

        Returns:
            Dict containing summary results
        """
        try:
            # Create LangGraph workflow with only first 2 agents
            workflow = StateGraph(GraphState)
            workflow.add_node("process_logs", LogProcessor.process_meeting_logs_node)
            workflow.add_node("create_summary", SummaryOrganizer.create_meeting_summary_node)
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
        Generate captured context from meeting summary (separate from technical questions)
        This focuses on understanding technical keywords and concepts for sales team

        Args:
            meeting_summary: Organized meeting notes

        Returns:
            Dict containing captured context data
        """
        try:
            # Create specific prompt for captured context
            # Create prompt for captured context using centralized utility
            context_prompt = create_captured_context_prompt(meeting_summary)


            # Call LLM for context generation
            response = llm_json.invoke([{"role": "user", "content": context_prompt}])
            response_content = response.content

            print(f"🔍 LLM Response Content (first 500 chars): {response_content[:500]}")

            # Enhanced JSON extraction with multiple fallback strategies
            def extract_json_from_response(content):
                """Extract JSON from LLM response with enhanced fallback strategies"""
                print(f"🔍 Raw LLM response: {content}")

                # Remove <thinking> blocks if present
                thinking_pattern = r'<thinking>.*?</thinking>'
                content_without_thinking = re.sub(thinking_pattern, '', content, flags=re.DOTALL)
                content_without_thinking = content_without_thinking.strip()

                # Strategy 1: Direct JSON parsing
                try:
                    result = json.loads(content_without_thinking)
                    print("✅ Strategy 1: Direct JSON parsing successful")
                    return result
                except json.JSONDecodeError:
                    pass

                # Strategy 2: Extract from markdown code blocks
                code_block_patterns = [
                    r'```json\s*({.*?})\s*```',
                    r'```\s*({.*?})\s*```'
                ]
                for pattern in code_block_patterns:
                    match = re.search(pattern, content_without_thinking, re.DOTALL)
                    if match:
                        try:
                            result = json.loads(match.group(1))
                            print("✅ Strategy 2: Code block extraction successful")
                            return result
                        except json.JSONDecodeError:
                            continue

                # Strategy 3: Find largest JSON object
                json_matches = re.findall(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content_without_thinking, re.DOTALL)
                for match in sorted(json_matches, key=len, reverse=True):
                    try:
                        result = json.loads(match)
                        print("✅ Strategy 3: Largest JSON object extraction successful")
                        return result
                    except json.JSONDecodeError:
                        continue

                # Strategy 4: Find any JSON-like pattern
                simple_json_match = re.search(r'\{.*\}', content_without_thinking, re.DOTALL)
                if simple_json_match:
                    try:
                        result = json.loads(simple_json_match.group())
                        print("✅ Strategy 4: Simple JSON pattern successful")
                        return result
                    except json.JSONDecodeError:
                        pass

                print("❌ All JSON extraction strategies failed")
                raise ValueError("No valid JSON object found in response")

            # Robust JSON parsing with multiple fallback strategies
            try:
                context_data = extract_json_from_response(response_content)
                print("✅ Captured context generated successfully")
                print(f"🔍 Context data keys: {list(context_data.keys()) if isinstance(context_data, dict) else 'Not a dict'}")
                return {
                    "captured_context": context_data,
                    "generated_at": datetime.now().isoformat(),
                    "source_summary": meeting_summary
                }
            except (json.JSONDecodeError, ValueError) as e:
                print(f"⚠️ Warning: Could not parse LLM response as JSON ({str(e)}), using empty structure")
                print(f"🔍 Raw response: {response_content}")
                return {
                    "captured_context": {},
                    "generated_at": datetime.now().isoformat(),
                    "source_summary": meeting_summary
                }

        except Exception as e:
            print(f"❌ Error generating captured context: {e}")
            return {}

# This module is now designed for web API integration only.
# Use DeepenClientAgent class through api_server.py for web interface access.