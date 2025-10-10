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
except ImportError as e:
    print(f"Warning: Could not import database models: {e}")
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

def set_company_context(company_name: str, user_id: int = 1) -> Dict[str, Any]:
    """
    Set the company context for the current meeting session

    Note: This function is now deprecated - use DeepenClientAgent class methods instead
    for web API integration. This is kept for backward compatibility only.

    Args:
        company_name: Name of the company for this meeting
        user_id: User ID for database operations

    Returns:
        Dict containing company_name and phase1_context
    """
    phase1_context = load_phase1_context(company_name, user_id)

    if phase1_context:
        print(f"🎯 Company context set for: {company_name}")
        print(f"📊 Phase 1 research data loaded successfully")
    else:
        print(f"⚠️ No Phase 1 research available for: {company_name}")
        print(f"💡 Tip: Run Phase 1 research first for enhanced analysis")

    return {
        "company_name": company_name,
        "phase1_context": phase1_context
    }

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

def extract_keywords_from_summary(meeting_summary: str) -> List[str]:
    """
    Extract technical keywords from meeting summary's "## 기술적 키워드" section

    Args:
        meeting_summary: Meeting summary text with keyword section

    Returns:
        List of extracted keywords
    """
    extracted_keywords = []
    try:
        # Find the section between "## 기술적 키워드" and the next "##" or end
        keyword_section_match = re.search(r'## 기술적 키워드\s*\n(.*?)(?=\n##|\Z)', meeting_summary, re.DOTALL)
        if keyword_section_match:
            keyword_text = keyword_section_match.group(1).strip()
            # Extract keywords (split by comma only, preserve hyphens in keywords like "Out-of-Memory")
            raw_keywords = re.split(r'[,\n]+', keyword_text)
            extracted_keywords = [k.strip() for k in raw_keywords if k.strip() and k.strip() != '[미기재]']
    except Exception as e:
        print(f"⚠️ Failed to extract keywords from summary: {e}")

    return extracted_keywords


def create_captured_context_prompt(meeting_summary: str, extracted_keywords: List[str]) -> str:
    """Create prompt for generating captured context with pre-filled keywords"""

    # Build pre-filled keyword template
    keyword_template = []
    for keyword in extracted_keywords:
        keyword_template.append({
            "term": keyword,
            "definition": "[이 키워드를 중학생 수준에서 이해할 수 있도록 쉽게 설명해주세요.]",
            "customer_context": "[고객이 이 키워드를 언급한 맥락을, 중학생 수준에서 이해할 수 있도록 쉽게 설명해주세요.]"
        })

    keyword_template_json = json.dumps(keyword_template, ensure_ascii=False, indent=4)

    return f"""당신은 미팅 요약을 분석하여 세일즈 담당자를 위한 기술적 컨텍스트를 추출하는 전문가입니다.
**핵심 원칙**: 기술 용어를 설명할 때는 비전공자가 이해할 수 있도록 최대한 쉽게 설명하세요.

미팅 요약:
{meeting_summary}

**중요**: 아래 technical_keywords 배열의 각 키워드에 대해 definition, customer_context를 채워주세요.
키워드는 이미 추출되어 있으므로, **term 필드는 절대 변경하지 마세요**. 설명만 채워넣으면 됩니다.

아래 JSON 형식으로만 응답하세요. 다른 텍스트나 설명은 절대 포함하지 마세요.

{{
  "technical_keywords": {keyword_template_json},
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
- technical_keywords 배열의 각 객체에서 "term" 필드는 그대로 유지하고, definition과 customer_context만 채워주세요
- 모든 기술 용어를 설명할 때는 비전공자가 이해할 수 있도록 최대한 쉽게 설명해야 합니다
- 오직 JSON만 출력하세요 (다른 텍스트 포함 금지)
"""


def create_simple_questions_prompt(summary: str) -> str:
    """Create prompt for generating simple technical questions (fast fallback mode)"""

    return f"""
당신은 "DeepenClient Agent"라는 글로벅 빅테크에서 근무하는 30년 경력의 Solutions Architect입니다.
당신의 임무는 정리된 회의 노트를 분석하여, 기술적 이해도가 낮은 세일즈 담당자가 고객의 기술적 상황을 효과적으로 digging할 수 있도록 맞춤형 질문을 생성하는 것입니다.
고객의 상황을 파악하기에 도움이 된다고 생각하는 기술적인 질문을 해주세요.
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
            # Extract keywords from meeting summary first (no LLM involved)
            extracted_keywords = extract_keywords_from_summary(meeting_summary)
            print(f"📋 Extracted {len(extracted_keywords)} keywords from summary: {', '.join(extracted_keywords)}")

            # Create prompt for captured context with pre-filled keywords
            context_prompt = create_captured_context_prompt(meeting_summary, extracted_keywords)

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

                # Keywords are already pre-filled in the prompt, so no validation needed
                if isinstance(context_data, dict):
                    technical_keywords = context_data.get("technical_keywords", [])
                    print(f"✅ Generated explanations for {len(technical_keywords)} keywords")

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