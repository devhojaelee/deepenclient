"""
Phase 1: Prospect Research Multi-Agent System

Multi-agent system for comprehensive pre-meeting company research:
- DataCollector: Web research using DuckDuckGo
- IndustryAnalyst: Industry analysis and keyword extraction
- BusinessAnalyst: Business model and competitor analysis
- Evaluator: Data completeness assessment
- ProspectResearchOrchestrator: Agent coordination
"""

import json
import re
import logging
from typing import Dict, List, Any, Optional, TypedDict, Union
from datetime import datetime

from langgraph.graph import StateGraph, END

# Import utilities
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.web_research import WebResearcher
from config import Phase1Config
from database.models import Company
from langchain_openai import ChatOpenAI

# Import progress tracking function
try:
    from api_server import update_research_progress
except ImportError:
    # Fallback function for when running standalone
    def update_research_progress(company_name: str, status: str, details: str = "", keywords: list = None):
        print(f"📊 {status}: {details}")
        if keywords:
            print(f"🔑 Keywords: {', '.join(keywords)}")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# LLM Manager class (moved from utils/llm_utils.py)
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
                    logger.warning("Using fallback structure due to parsing failure")
                    return fallback_structure

                return result
            else:
                return self.generate_text_response(system_prompt, user_input)

        except Exception as e:
            logger.error(f"Analysis failed: {str(e)}")

            if expected_json:
                return fallback_structure or {}
            else:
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
            return self.parse_json_response(response.content)

        except Exception as e:
            logger.error(f"JSON generation failed: {str(e)}")
            return {}

    def parse_json_response(self, response_text: str) -> Dict[str, Any]:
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

        logger.error("Failed to parse JSON response with all strategies")
        return {}

    def generate_text_response(self, system_prompt: str, user_input: str) -> str:
        """
        Generate a text response using the text LLM

        Args:
            system_prompt: System instruction for the LLM
            user_input: User input to process

        Returns:
            Generated text response as string
        """
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_input}
            ]

            response = self.text_llm.invoke(messages)
            return response.content

        except Exception as e:
            logger.error(f"Text generation failed: {str(e)}")
            return ""


# Prompt functions (moved from utils/llm_utils.py)
def create_industry_analysis_prompt(company_data: str) -> str:
    """Create 4-stage mechanism based prompt for industry analysis"""
    # Ensure company_data is a string type
    if isinstance(company_data, list):
        company_data = '\n'.join([str(item) for item in company_data])
    elif not isinstance(company_data, str):
        company_data = str(company_data)

    return f"""You are an expert Industry Analyst implementing a 4-stage research mechanism for B2B sales intelligence.

=== 단계 3: 다중 소스 교차 검증 단계 ===
주어진 회사 데이터는 이미 식별자 탐색과 대상 특정을 거친 검증된 정보입니다.
이제 산업 분석 관점에서 교차 검증과 심층 분석을 수행하세요.

COMPANY DATA (이미 검증된 정보):
{company_data}

=== 분석 수행 지침 ===

A. 산업 분류 검증:
- 제공된 데이터에서 산업 관련 키워드와 맥락을 종합 분석
- 업종 코드, 사업 영역, 제품/서비스를 바탕으로 정확한 산업 분류
- 하위 산업과 세부 영역까지 구체적으로 식별

B. 핵심 용어 및 기술 추출:
- 해당 산업에서 중요한 기술 용어, 비즈니스 용어 식별
- 영업 담당자가 알아야 할 필수 용어들 우선순위화
- 각 용어의 비즈니스 임팩트와 맥락 설명

C. 산업 생태계 분석:
- 밸류체인 구조와 주요 플레이어들
- 시장 동향과 기술 트렌드
- 규제 환경과 진입 장벽

OUTPUT FORMAT: JSON
{{
    "industry_classification": {{
        "primary_industry": "주요 산업명",
        "sub_industry": "세부 산업 분야",
        "industry_code": "업종 코드 (있는 경우)",
        "business_domain": "구체적인 사업 영역"
    }},
    "technical_keywords": [
        {{
            "term": "기술 용어",
            "explanation": "이 회사가 해당 기술을 어떻게 활용하고 있는지, 왜 이 기술이 이 회사와 연관되는지에 대한 구체적 설명",
            "business_impact": "이 기술이 해당 회사의 비즈니스에 미치는 구체적 영향",
            "sales_relevance": "영업 상황에서의 중요도 (1-5)"
        }}
    ],
    "industry_ecosystem": {{
        "value_chain": "밸류체인에서의 위치와 역할",
        "key_players": ["주요 경쟁사", "파트너사", "공급업체"],
        "market_trends": "현재 시장 동향과 기회",
        "regulatory_factors": "규제 환경과 리스크"
    }},
    "sales_insights": {{
        "market_positioning": "시장에서의 포지셔닝",
        "competitive_advantages": "경쟁 우위 요소",
        "potential_pain_points": "잠재적 페인 포인트들",
        "opportunity_areas": "영업 기회 영역"
    }}
}}

=== 주의사항 ===
- 추측보다는 제공된 데이터 기반 분석에 집중
- 영업팀이 실제 활용할 수 있는 실용적 정보 제공
- 기술적 복잡성을 비즈니스 언어로 변환하여 설명
- **키워드 설명 시 반드시 해당 회사와의 구체적 연관성을 포함하여 작성**
- 일반적 용어 정의가 아닌, 이 특정 회사에서 해당 키워드가 어떤 의미와 역할을 갖는지 명시
- **모든 응답은 반드시 한국어로 작성하세요 (JSON 구조 제외)**
- 모든 설명, 분석, 키워드 설명은 한국어로만 출력하세요"""


def create_business_analysis_prompt(company_data: str) -> str:
    """Create 4-stage mechanism based prompt for business model analysis"""
    # Ensure company_data is a string type
    if isinstance(company_data, list):
        company_data = '\n'.join([str(item) for item in company_data])
    elif not isinstance(company_data, str):
        company_data = str(company_data)

    return f"""You are an expert Business Analyst implementing a 4-stage research mechanism for B2B sales intelligence.

=== 단계 3: 다중 소스 교차 검증 단계 ===
주어진 회사 데이터는 이미 대상 특정을 거친 검증된 정보입니다.
이제 비즈니스 모델 관점에서 교차 검증과 수익 구조 분석을 수행하세요.

COMPANY DATA (이미 검증된 정보):
{company_data}

=== 분석 수행 지침 ===

A. 비즈니스 모델 검증:
- 제공된 데이터에서 수익 모델과 가치 제안 분석
- B2B/B2C/B2G 등 주요 고객 세그먼트 식별
- 핵심 제품/서비스 포트폴리오와 수익 기여도

B. 수익 구조 심층 분석:
- 주요 수익원과 각각의 수익 창출 메커니즘
- 수익 모델의 지속가능성과 확장성
- 계절성, 주기성 등 수익 패턴 특성

C. 경쟁 환경 분석:
- 직접 경쟁사와 간접 경쟁사 구분
- 경쟁사 대비 차별화 포인트와 경쟁 우위
- 시장 점유율과 포지셔닝 현황

D. 비즈니스 리스크 요소:
- 고객 집중도, 공급업체 의존도 등 구조적 리스크
- 기술 변화, 규제 변화에 따른 사업 영향도

OUTPUT FORMAT: JSON
{{
    "business_model_analysis": {{
        "primary_model": "주요 비즈니스 모델 (B2B/B2C/Platform/SaaS 등)",
        "value_proposition": "핵심 가치 제안",
        "target_customers": ["주요 고객 세그먼트1", "고객 세그먼트2"],
        "customer_relationship": "고객과의 관계 유형 (구독/일회성/파트너십 등)"
    }},
    "revenue_analysis": {{
        "primary_revenue_streams": [
            {{
                "stream_name": "수익원 이름",
                "description": "수익 창출 방식 상세 설명",
                "revenue_mechanism": "구체적인 수익화 메커니즘",
                "contribution_ratio": "전체 수익 대비 기여도 (추정)",
                "growth_potential": "성장 가능성 평가",
                "stability": "수익 안정성 (안정적/변동적/계절적)"
            }}
        ],
        "monetization_strategy": "전반적인 수익화 전략",
        "pricing_model": "가격 책정 방식 (고정/변동/구독/커미션 등)"
    }},
    "competitive_landscape": {{
        "direct_competitors": [
            {{
                "name": "직접 경쟁사명",
                "business_overlap": "사업 중복 영역",
                "competitive_advantage": "상대적 경쟁 우위",
                "market_position": "시장 내 포지션",
                "differentiation": "차별화 포인트"
            }}
        ],
        "indirect_competitors": [
            {{
                "name": "간접 경쟁사명",
                "threat_level": "위협 수준 (높음/보통/낮음)",
                "competitive_dynamics": "경쟁 양상"
            }}
        ],
        "competitive_moat": "경쟁 방어 요소 (브랜드/기술/네트워크효과/규모경제 등)"
    }},
    "business_insights": {{
        "growth_drivers": ["성장 동력 요소들"],
        "risk_factors": ["주요 리스크 요소들"],
        "scalability": "사업 확장성 평가",
        "partnership_opportunities": "잠재적 파트너십 기회",
        "market_expansion": "시장 확장 가능성"
    }},
    "sales_strategy_implications": {{
        "key_decision_makers": "주요 의사결정권자 유형",
        "sales_cycle_characteristics": "영업 사이클 특성",
        "value_selling_points": "가치 기반 영업 포인트",
        "potential_objections": "예상되는 영업 반대 의견들",
        "cross_selling_opportunities": "교차 판매 기회"
    }},
    "business_keywords": [
        {{
            "term": "비즈니스 핵심 용어",
            "explanation": "이 회사가 해당 용어와 어떤 관련이 있는지, 이 회사의 비즈니스 모델에서 어떤 역할을 하는지에 대한 구체적 설명",
            "context": "이 용어가 해당 회사의 비즈니스에서 사용되는 구체적 맥락",
            "sales_relevance": "영업 상황에서의 중요도 (1-5)"
        }}
    ]
}}

=== 주의사항 ===
- 공개된 정보 기반으로 객관적 분석 수행
- 영업 실무에 직접 활용 가능한 인사이트 제공
- 추정치는 명확히 표시하고 근거 제시
- business_keywords에는 해당 회사의 비즈니스 모델, 수익구조, 산업 특성을 이해하는데 필요한 핵심 용어들을 포함
- 비즈니스 모델의 지속가능성과 성장성에 초점

**중요: 모든 분석 결과는 반드시 한국어로 작성하세요. JSON의 모든 값들(primary_model, value_proposition, description, explanation 등)을 한국어로 작성하여 응답하세요.**"""


def create_company_info_extraction_prompt(search_results_text: str, company_name: str) -> str:
    """Create prompt for extracting comprehensive company information from search results"""

    return f"""당신은 웹 검색 결과에서 회사 정보를 정확하게 추출하는 전문가입니다.

주어진 검색 결과에서 '{company_name}' 회사에 대한 정보를 추출하여 JSON 형태로 정리하세요.

=== 검색 결과 데이터 ===
{search_results_text}

=== 추출 지침 ===
- 확실한 정보만 추출하고, 추측이나 가정은 피하세요
- 정보가 없거나 불확실하면 "결과없음"으로 표시
- 숫자 정보는 "약", "~명", "억원" 등의 단위 포함하여 표시
- 여러 출처에서 일치하는 정보를 우선시
- 빈 문자열이나 null 대신 명확히 "결과없음" 사용

=== 출력 형식 ===
{{
    "company_name": "공식 회사명 (가장 정확한 표기)",
    "business_description": "회사 주요 사업 설명 (2-3문장)",
    "industry": "산업/업종 분류",
    "founded_year": "설립연도",
    "headquarters": "본사 소재지",
    "ceo": "대표이사/CEO 이름",
    "employee_count": "직원 수 (예: 약 500명)",
    "revenue": "매출 규모 (예: 연매출 100억원)",
    "stock_code": "주식 코드 (상장사인 경우)",
    "website": "공식 웹사이트 URL",
    "main_products": ["주요 제품1", "주요 서비스2", "핵심 사업3"],
    "business_type": "회사 형태 (주식회사, 유한회사 등)",
    "confidence_level": "추출된 정보의 신뢰도 (높음/보통/낮음)"
}}

**중요**: 모든 정보는 한국어로 작성하고, 확실하지 않은 정보는 포함하지 마세요."""


class ProspectResearchState(TypedDict):
    """State definition for the prospect research workflow"""
    company_name: str  # Original input name
    customer_info: Dict[str, Any]  # Confirmed customer company information (includes 'confirmed_name')
    raw_web_data: Dict[str, List[Dict[str, Any]]]
    processed_web_data: Dict[str, str]
    industry_analysis: Dict[str, Any]
    business_analysis: Dict[str, Any]
    evaluation_result: Dict[str, Any]
    final_report: Dict[str, Any]
    error_messages: List[str]
    # Adaptive workflow fields
    iteration_count: int
    max_iterations: int
    needs_industry_research: bool
    needs_business_research: bool
    additional_research_data: Dict[str, List[Dict[str, Any]]]


def get_confirmed_company_name(state: ProspectResearchState) -> str:
    """Helper function to get the confirmed company name from state"""
    return state.get('customer_info', {}).get('confirmed_name', state['company_name'])


def validate_and_fix_state(state: ProspectResearchState) -> ProspectResearchState:
    """CRITICAL FIX: Ensure state['company_name'] is always a string to prevent concatenation errors"""
    if 'company_name' in state:
        company_name = state['company_name']
        logger.info(f"🔍 TYPE DEBUG - company_name type: {type(company_name)}, value: {repr(company_name)}")

        if isinstance(company_name, list):
            state['company_name'] = str(company_name[0]) if company_name else "Unknown"
            logger.error(f"🚨 FIXED: company_name was a LIST {company_name}, converted to string: {state['company_name']}")
        elif not isinstance(company_name, str):
            state['company_name'] = str(company_name)
            logger.error(f"🚨 FIXED: company_name was {type(company_name)} {repr(company_name)}, converted to string: {state['company_name']}")
        else:
            logger.info(f"✅ TYPE OK - company_name is correctly a string: {repr(company_name)}")
    return state


class CustomerInfoCollector:
    """Agent responsible for confirming and collecting customer company information"""

    def __init__(self, web_researcher: WebResearcher, model: str = "gpt-4o-mini", temperature: float = 0.0):
        self.web_researcher = web_researcher
        # Use GPT-4o mini for basic information collection and verification
        self.llm_manager = LLMManager(model=model, temperature=temperature)
        self.agent_name = "CustomerInfoCollector"
        self.model_info = f"{model} (optimized for information verification)"

    def collect_customer_info(self, state: ProspectResearchState) -> ProspectResearchState:
        """
        Collect and confirm customer company information using pre-provided form data

        Args:
            state: Current research state with company name and pre-provided info

        Returns:
            Updated state with confirmed customer information
        """
        try:
            logger.info(f"🏢 CustomerInfoCollector: ENTRY - company_name type: {type(state.get('company_name'))}, value: {repr(state.get('company_name'))}")
            # CRITICAL FIX: Validate state before processing
            state = validate_and_fix_state(state)
            logger.info(f"🏢 CustomerInfoCollector: Processing company info for {state['company_name']}")
            update_research_progress(state['company_name'], "🏢 회사 정보 수집 중", "기본 회사 정보를 확인하고 있습니다")

            # Use pre-provided information from web form
            pre_provided_info = state.get('customer_info', {})

            # Build search queries based on provided information
            search_queries = [state['company_name']]

            if pre_provided_info.get('website'):
                search_queries.append(f"site:{pre_provided_info['website']}")

            if pre_provided_info.get('stock_code'):
                search_queries.append(f"{state['company_name']} {pre_provided_info['stock_code']}")

            if pre_provided_info.get('industry'):
                search_queries.append(f"{state['company_name']} {pre_provided_info['industry']}")

            if pre_provided_info.get('location'):
                search_queries.append(f"{state['company_name']} {pre_provided_info['location']}")

            # Perform basic search for verification
            search_results = []
            for query in search_queries[:3]:  # Limit to 3 queries
                try:
                    results = self.web_researcher.search_query(query, max_results=5)
                    search_results.extend(results)
                except Exception as e:
                    logger.warning(f"Search failed for query '{query}': {str(e)}")

            # Build confirmed company info structure (웹 프론트엔드 호환 구조)
            customer_info = {
                "confirmed_name": state['company_name'],
                "original_query": state['company_name'],
                "official_name": pre_provided_info.get('company_name', state['company_name']),
                "stock_code": pre_provided_info.get('stock_code', ''),
                "industry": pre_provided_info.get('industry', ''),
                "headquarters": pre_provided_info.get('location', ''),
                "official_website": pre_provided_info.get('website', ''),
                "ceo": pre_provided_info.get('ceo', ''),
                "company_type": pre_provided_info.get('company_type', ''),
                "additional_info": pre_provided_info.get('additional_info', ''),
                "verification_data": search_results,
                "confidence_score": "높음",
                "search_timestamp": datetime.now().isoformat(),
                "data_sources": [item.get('url', '') for item in search_results[:5]],
                "enhanced_search": True,
                "pre_provided": True,
                # 웹 프론트엔드 호환성을 위한 nested 구조 추가
                "identification_analysis": {
                    "identified_company": {
                        "official_name": pre_provided_info.get('company_name', state['company_name']),
                        "industry": pre_provided_info.get('industry', ''),
                        "stock_code": pre_provided_info.get('stock_code', ''),
                        "headquarters": pre_provided_info.get('location', ''),
                        "website": pre_provided_info.get('website', ''),
                        "ceo": pre_provided_info.get('ceo', ''),
                        "company_type": pre_provided_info.get('company_type', ''),
                        "description": pre_provided_info.get('additional_info', ''),
                        "confidence_level": "높음"
                    }
                }
            }

            # Extract comprehensive company information from search results using LLM
            if search_results:
                # Convert search results to text for LLM analysis
                search_text = self.web_researcher.extract_search_text(search_results[:10])  # Use top 10 results

                # Use LLM to extract structured company information
                extraction_prompt = create_company_info_extraction_prompt(search_text, state['company_name'])
                llm_manager = LLMManager(model="gpt-4o-mini", temperature=0.0)

                try:
                    extracted_info = llm_manager.analyze_with_fallback(
                        system_prompt=extraction_prompt,
                        user_input=f"위 검색 결과에서 {state['company_name']} 회사의 정보를 추출해주세요.",
                        expected_json=True,
                        fallback_structure={
                            "company_name": state['company_name'],
                            "business_description": "결과없음",
                            "industry": "결과없음",
                            "founded_year": "결과없음",
                            "headquarters": "결과없음",
                            "ceo": "결과없음",
                            "employee_count": "결과없음",
                            "revenue": "결과없음",
                            "stock_code": "결과없음",
                            "website": "결과없음",
                            "main_products": ["결과없음"],
                            "business_type": "결과없음",
                            "confidence_level": "낮음"
                        }
                    )

                    # Merge extracted information with customer_info
                    extracted_info = extracted_info if isinstance(extracted_info, dict) else {}

                    # Update customer_info with extracted data (prioritize extracted over pre-provided)
                    customer_info.update({
                        "official_name": extracted_info.get("company_name", customer_info["official_name"]),
                        "business_description": extracted_info.get("business_description", "결과없음"),
                        "industry": extracted_info.get("industry", customer_info["industry"] or "결과없음"),
                        "founded_year": extracted_info.get("founded_year", "결과없음"),
                        "headquarters": extracted_info.get("headquarters", customer_info["headquarters"] or "결과없음"),
                        "ceo": extracted_info.get("ceo", customer_info["ceo"] or "결과없음"),
                        "employee_count": extracted_info.get("employee_count", "결과없음"),
                        "revenue": extracted_info.get("revenue", "결과없음"),
                        "stock_code": extracted_info.get("stock_code", customer_info["stock_code"] or "결과없음"),
                        "official_website": extracted_info.get("website", customer_info["official_website"] or "결과없음"),
                        "main_products": extracted_info.get("main_products", ["결과없음"]),
                        "company_type": extracted_info.get("business_type", customer_info["company_type"] or "결과없음"),
                        "confidence_level": extracted_info.get("confidence_level", "보통")
                    })

                    # Update nested structure for web compatibility
                    customer_info["identification_analysis"]["identified_company"].update({
                        "official_name": customer_info["official_name"],
                        "business_description": customer_info["business_description"],
                        "industry": customer_info["industry"],
                        "founded_year": customer_info["founded_year"],
                        "headquarters": customer_info["headquarters"],
                        "ceo": customer_info["ceo"],
                        "employee_count": customer_info["employee_count"],
                        "revenue": customer_info["revenue"],
                        "stock_code": customer_info["stock_code"],
                        "website": customer_info["official_website"],
                        "main_products": customer_info["main_products"],
                        "company_type": customer_info["company_type"],
                        "confidence_level": customer_info["confidence_level"]
                    })

                    logger.info(f"✅ CustomerInfoCollector: Extracted comprehensive info for {state['company_name']} (confidence: {customer_info['confidence_level']})")

                except Exception as e:
                    logger.warning(f"Failed to extract company info via LLM: {str(e)}")

                best_match = search_results[0]
                customer_info.update({
                    "description": best_match.get('description', ''),
                    "primary_source": best_match.get('url', ''),
                    "reliability": "High" if len(search_results) >= 5 else "Medium"
                })

            state['customer_info'] = customer_info

            # Output confirmed company information as JSON
            print("\n" + "="*50)
            print("🏢 CONFIRMED COMPANY INFORMATION")
            print("="*50)
            print(json.dumps(customer_info, ensure_ascii=False, indent=2))
            print("="*50)

            logger.info(f"✅ CustomerInfoCollector: Processing complete for '{state['company_name']}' with {len(search_results)} verification sources")
            update_research_progress(state['company_name'], "✅ 회사 정보 수집 완료", f"{len(search_results)}개 검증 소스 확인")

            logger.info(f"🏢 CustomerInfoCollector: EXIT - company_name type: {type(state.get('company_name'))}, value: {repr(state.get('company_name'))}")

        except Exception as e:
            error_msg = f"Customer info collection failed: {str(e)}"
            logger.error(error_msg)
            state['error_messages'].append(error_msg)

            # Simple fallback using basic info
            state['customer_info'] = {
                "confirmed_name": state['company_name'],
                "original_query": state['company_name'],
                "verification_data": [],
                "confidence_score": "낮음",
                "reliability": "Low",
                "enhanced_search": False,
                "error": error_msg
            }

        return state


class DataCollector:
    """Agent responsible for collecting company data from web sources"""

    def __init__(self, web_researcher: WebResearcher):
        self.web_researcher = web_researcher

    def collect_company_data(self, state: ProspectResearchState) -> ProspectResearchState:
        """
        Collect comprehensive company data using web research

        Args:
            state: Current research state with company name

        Returns:
            Updated state with raw web data
        """
        try:
            logger.info(f"🔍 DataCollector: ENTRY - company_name type: {type(state.get('company_name'))}, value: {repr(state.get('company_name'))}")
            # CRITICAL FIX: Validate state before processing
            state = validate_and_fix_state(state)
            confirmed_name = get_confirmed_company_name(state)
            logger.info(f"🔍 DataCollector: Starting research for {confirmed_name}")
            update_research_progress(state['company_name'], "🔍 웹 데이터 수집 중", f"{confirmed_name}에 대한 종합 조사를 시작합니다")

            # Perform comprehensive web research
            research_results = self.web_researcher.comprehensive_company_research(confirmed_name)

            # Extract text summaries for LLM processing
            text_summaries = {}
            for category, results in research_results.items():
                text_summaries[category] = self.web_researcher.extract_search_text(results)
                logger.info(f"🔍 DataCollector: text_summaries[{category}] type: {type(text_summaries[category])}")

            # Update state
            state['raw_web_data'] = research_results
            state['processed_web_data'] = text_summaries

            logger.info(f"🔍 DataCollector: processed_web_data keys: {list(text_summaries.keys())}")
            for key, value in text_summaries.items():
                logger.info(f"🔍 DataCollector: processed_web_data[{key}] type: {type(value)}, preview: {repr(value[:100]) if isinstance(value, str) else repr(value)}")

            total_results = sum(len(results) for results in research_results.values())
            logger.info(f"✅ DataCollector: Collected data for {len(research_results)} categories")
            update_research_progress(state['company_name'], "✅ 웹 데이터 수집 완료", f"{len(research_results)}개 카테고리, 총 {total_results}개 데이터 수집")

            logger.info(f"🔍 DataCollector: EXIT - company_name type: {type(state.get('company_name'))}, value: {repr(state.get('company_name'))}")

        except Exception as e:
            error_msg = f"DataCollector failed: {str(e)}"
            logger.error(error_msg)
            state['error_messages'].append(error_msg)

        return state

    def targeted_industry_research(self, state: ProspectResearchState) -> ProspectResearchState:
        """
        Perform targeted industry research based on evaluation feedback

        Args:
            state: Current research state with evaluation results

        Returns:
            Updated state with additional industry data
        """
        try:
            logger.info(f"🔍 DataCollector: Performing targeted industry research for {state['company_name']}")

            # Specific industry research queries based on evaluation feedback
            industry_queries = [
                f"{state['company_name']} 산업 트렌드 2024",
                f"{state['company_name']} 업종 분석 시장점유율",
                f"{state['company_name']} 산업 도전과제 기회",
                f"{state['company_name']} 시장 포지션 경쟁구도"
            ]

            additional_data = []
            for query in industry_queries:
                try:
                    results = self.web_researcher.search_query(query, max_results=3)
                    additional_data.extend(results)
                except Exception as e:
                    logger.warning(f"Failed to search for '{query}': {str(e)}")

            # Store additional research data
            if 'targeted_industry' not in state['additional_research_data']:
                state['additional_research_data']['targeted_industry'] = []
            state['additional_research_data']['targeted_industry'].extend(additional_data)

            # Update processed data with additional industry information
            additional_text = self.web_researcher.extract_search_text(additional_data)
            if 'industry_data' in state['processed_web_data']:
                existing_data = state['processed_web_data']['industry_data']
                # Ensure existing_data is a string
                if isinstance(existing_data, list):
                    existing_data = str(existing_data)
                elif not isinstance(existing_data, str):
                    existing_data = ""
                state['processed_web_data']['industry_data'] = existing_data + f"\n\n--- ADDITIONAL INDUSTRY RESEARCH ---\n{additional_text}"
            else:
                state['processed_web_data']['industry_data'] = f"--- ADDITIONAL INDUSTRY RESEARCH ---\n{additional_text}"

            logger.info(f"✅ DataCollector: Added {len(additional_data)} additional industry data points")

        except Exception as e:
            error_msg = f"Targeted industry research failed: {str(e)}"
            logger.error(error_msg)
            state['error_messages'].append(error_msg)

        return state

    def targeted_business_research(self, state: ProspectResearchState) -> ProspectResearchState:
        """
        Perform targeted business research based on evaluation feedback

        Args:
            state: Current research state with evaluation results

        Returns:
            Updated state with additional business data
        """
        try:
            logger.info(f"🔍 DataCollector: Performing targeted business research for {state['company_name']}")

            # Specific business research queries based on evaluation feedback
            business_queries = [
                f"{state['company_name']} 비즈니스 모델 수익구조",
                f"{state['company_name']} 재무실적 매출 수익",
                f"{state['company_name']} 제품 서비스 포트폴리오",
                f"{state['company_name']} 주요 고객 파트너십"
            ]

            additional_data = []
            for query in business_queries:
                try:
                    results = self.web_researcher.search_query(query, max_results=3)
                    additional_data.extend(results)
                except Exception as e:
                    logger.warning(f"Failed to search for '{query}': {str(e)}")

            # Store additional research data
            if 'targeted_business' not in state['additional_research_data']:
                state['additional_research_data']['targeted_business'] = []
            state['additional_research_data']['targeted_business'].extend(additional_data)

            # Update processed data with additional business information
            additional_text = self.web_researcher.extract_search_text(additional_data)
            if 'business_model_data' in state['processed_web_data']:
                existing_data = state['processed_web_data']['business_model_data']
                # Ensure existing_data is a string
                if isinstance(existing_data, list):
                    existing_data = str(existing_data)
                elif not isinstance(existing_data, str):
                    existing_data = ""
                state['processed_web_data']['business_model_data'] = existing_data + f"\n\n--- ADDITIONAL BUSINESS RESEARCH ---\n{additional_text}"
            else:
                state['processed_web_data']['business_model_data'] = f"--- ADDITIONAL BUSINESS RESEARCH ---\n{additional_text}"

            logger.info(f"✅ DataCollector: Added {len(additional_data)} additional business data points")

        except Exception as e:
            error_msg = f"Targeted business research failed: {str(e)}"
            logger.error(error_msg)
            state['error_messages'].append(error_msg)

        return state


class IndustryAnalyst:
    """Agent responsible for industry analysis and keyword extraction"""

    def __init__(self, model: str = "gpt-4o-mini", temperature: float = 0.0):
        # Use GPT-4o mini for cost efficiency in keyword extraction
        self.llm_manager = LLMManager(model=model, temperature=temperature)
        self.agent_name = "IndustryAnalyst"
        self.model_info = f"{model} (optimized for fast keyword extraction)"

    def analyze_industry(self, state: ProspectResearchState) -> ProspectResearchState:
        """
        Analyze industry data and extract key insights

        Args:
            state: Current research state with processed web data

        Returns:
            Updated state with industry analysis
        """
        try:
            logger.info(f"📊 IndustryAnalyst: ENTRY - company_name type: {type(state.get('company_name'))}, value: {repr(state.get('company_name'))}")
            # CRITICAL FIX: Validate state before processing
            state = validate_and_fix_state(state)
            logger.info(f"📊 IndustryAnalyst: Analyzing industry for {state['company_name']} using {self.model_info}")
            update_research_progress(state['company_name'], "📊 산업 분석 중", f"산업 분류 및 키워드 추출을 진행합니다 ({self.model_info})")

            # Combine industry-related data
            industry_data = state['processed_web_data'].get('industry_data', '')
            business_data = state['processed_web_data'].get('business_model_data', '')

            # Ensure data is string type (강화된 타입 체크)
            if industry_data is None:
                industry_data = ''
            elif isinstance(industry_data, list):
                industry_data = '\n'.join([str(item) for item in industry_data])
            elif not isinstance(industry_data, str):
                industry_data = str(industry_data)

            if business_data is None:
                business_data = ''
            elif isinstance(business_data, list):
                business_data = '\n'.join([str(item) for item in business_data])
            elif not isinstance(business_data, str):
                business_data = str(business_data)

            combined_data = f"Industry Data:\n{industry_data}\n\nBusiness Data:\n{business_data}"

            # Create analysis prompt
            system_prompt = create_industry_analysis_prompt(combined_data)

            # DEFENSIVE FIX: Ensure company_name is always a string
            company_name = state['company_name']
            if isinstance(company_name, list):
                company_name = str(company_name[0]) if company_name else "Unknown"
            elif not isinstance(company_name, str):
                company_name = str(company_name)

            user_input = f"Analyze the industry information for {company_name} and provide structured insights."

            # Generate analysis
            fallback_structure = {
                "industry": f"Unknown industry for {company_name}",
                "key_keywords": ["business", "company", "industry"],
                "keyword_explanations": {
                    "business": "Commercial enterprise or company",
                    "company": "Business organization"
                },
                "industry_overview": f"Industry analysis for {state['company_name']} requires more data."
            }

            logger.info(f"🔍 TYPE DEBUG - About to call LLM for {company_name}")
            analysis_result = self.llm_manager.analyze_with_fallback(
                system_prompt=system_prompt,
                user_input=user_input,
                expected_json=True,
                fallback_structure=fallback_structure
            )

            logger.info(f"🔍 TYPE DEBUG - LLM returned: type={type(analysis_result)}")
            logger.info(f"🔍 TYPE DEBUG - LLM key_keywords: type={type(analysis_result.get('key_keywords'))}, value={repr(analysis_result.get('key_keywords'))}")

            # Validate and enhance results
            analysis_result = self._validate_industry_analysis(analysis_result, company_name)

            state['industry_analysis'] = analysis_result
            logger.info(f"✅ IndustryAnalyst: Completed analysis for {state['company_name']}")
            logger.info(f"📊 IndustryAnalyst: EXIT - company_name type: {type(state.get('company_name'))}, value: {repr(state.get('company_name'))}")

            # Extract keywords for progress update
            keywords = analysis_result.get('technical_keywords', [])
            keyword_list = []
            if isinstance(keywords, list):
                for kw in keywords[:5]:  # Show first 5 keywords
                    if isinstance(kw, dict):
                        keyword_list.append(kw.get('term', ''))
                    else:
                        keyword_list.append(str(kw))

            update_research_progress(state['company_name'], "✅ 산업 분석 완료",
                                   f"산업 분류 및 기술 키워드 추출 완료", keywords=keyword_list)

        except Exception as e:
            error_msg = f"IndustryAnalyst failed: {str(e)}"
            logger.error(error_msg)

            # EMERGENCY DEBUG: Show exactly what state looks like when error occurs
            logger.error(f"DEBUG - state['company_name'] type: {type(state.get('company_name'))}")
            logger.error(f"DEBUG - state['company_name'] value: {state.get('company_name')}")
            logger.error(f"DEBUG - Full state keys: {list(state.keys())}")

            import traceback
            logger.error(f"FULL TRACEBACK: {traceback.format_exc()}")

            state['error_messages'].append(error_msg)

            # Provide minimal fallback
            # CRITICAL FIX: Use validated company_name from state
            fallback_company_name = str(state.get('company_name', 'Unknown'))
            if isinstance(state.get('company_name'), list):
                fallback_company_name = str(state['company_name'][0]) if state['company_name'] else "Unknown"

            state['industry_analysis'] = {
                "industry": f"Analysis pending for {fallback_company_name}",
                "key_keywords": [],
                "keyword_explanations": {},
                "industry_overview": "Industry analysis could not be completed."
            }

        return state

    def _validate_industry_analysis(self, analysis: Dict[str, Any], company_name: str) -> Dict[str, Any]:
        """Validate and enhance industry analysis results"""

        # Ensure required fields exist
        required_fields = ["industry", "key_keywords", "keyword_explanations", "industry_overview"]
        for field in required_fields:
            if field not in analysis:
                analysis[field] = ""

        # Initialize explanations dictionary (dynamic processing approach)
        explanations = {}

        # Dynamic keyword processing - handle both simple and complex structures
        keywords = []

        # Try technical_keywords first (detailed structure)
        technical_keywords = analysis.get("technical_keywords", [])
        if technical_keywords:
            logger.info(f"🔍 Found technical_keywords: {len(technical_keywords)} items")
            for item in technical_keywords:
                if isinstance(item, dict) and "term" in item:
                    term = item["term"]
                    keywords.append(term)
                    # Store detailed explanation if available
                    if term not in explanations:
                        explanations[term] = item.get("explanation", f"Key term related to {company_name}'s industry")
                elif isinstance(item, str):
                    keywords.append(item)
        else:
            # Fallback to simple key_keywords structure
            keywords = analysis.get("key_keywords", [])

        # CRITICAL FIX: Ensure keywords is always a list, not a string
        logger.info(f"🔍 TYPE DEBUG - _validate_industry_analysis keywords: type={type(keywords)}, value={repr(keywords)}")

        if isinstance(keywords, str):
            # If LLM returned a string instead of list, convert to list
            original_keywords = keywords
            keywords = [keywords] if keywords else []
            logger.error(f"🚨 FIXED: key_keywords was a STRING '{original_keywords}', converted to list: {keywords}")
        elif keywords is None:
            # LLM returned None instead of list
            keywords = []
            logger.error(f"🚨 FIXED: key_keywords was None, converted to empty list: {keywords}")
        elif not isinstance(keywords, list):
            keywords = []
            logger.error(f"🚨 FIXED: key_keywords was {type(keywords)} {repr(keywords)}, converted to empty list")

        if len(keywords) < Phase1Config.INDUSTRY_ANALYSIS_MIN_KEYWORDS:
            # Add generic keywords if too few
            generic_keywords = ["business", "industry", "market"]
            analysis["key_keywords"] = keywords + generic_keywords[:Phase1Config.INDUSTRY_ANALYSIS_MIN_KEYWORDS - len(keywords)]

        elif len(keywords) > Phase1Config.INDUSTRY_ANALYSIS_MAX_KEYWORDS:
            # Trim to max allowed
            analysis["key_keywords"] = keywords[:Phase1Config.INDUSTRY_ANALYSIS_MAX_KEYWORDS]

        # Final processing for remaining keywords (fallback case)
        for keyword in keywords:
            if isinstance(keyword, str) and keyword not in explanations:
                explanations[keyword] = f"Key term related to {company_name}'s industry"

        # Update analysis with processed keywords
        analysis["key_keywords"] = keywords
        analysis["keyword_explanations"] = explanations

        return analysis


class BusinessAnalyst:
    """Agent responsible for business model and competitor analysis"""

    def __init__(self, model: str = "gpt-4o", temperature: float = 0.0):
        # Use GPT-4o for complex business analysis and competitor research
        self.llm_manager = LLMManager(model=model, temperature=temperature)
        self.agent_name = "BusinessAnalyst"
        self.model_info = f"{model} (optimized for complex business analysis)"

    def analyze_business_model(self, state: ProspectResearchState) -> ProspectResearchState:
        """
        Analyze business model and competitive landscape

        Args:
            state: Current research state with processed web data

        Returns:
            Updated state with business analysis
        """
        try:
            # CRITICAL FIX: Validate state before processing
            state = validate_and_fix_state(state)
            logger.info(f"💼 BusinessAnalyst: Analyzing business model for {state['company_name']} using {self.model_info}")
            update_research_progress(state['company_name'], "💼 비즈니스 분석 중", f"수익 모델 및 경쟁사 분석을 진행합니다 ({self.model_info})")

            # Combine business-related data
            business_data = state['processed_web_data'].get('business_model_data', '')
            revenue_data = state['processed_web_data'].get('revenue_data', '')
            competitor_data = state['processed_web_data'].get('competitor_data', '')

            # Ensure all data is string type (강화된 타입 체크)
            if business_data is None:
                business_data = ''
            elif isinstance(business_data, list):
                business_data = '\n'.join([str(item) for item in business_data])
            elif not isinstance(business_data, str):
                business_data = str(business_data)

            if revenue_data is None:
                revenue_data = ''
            elif isinstance(revenue_data, list):
                revenue_data = '\n'.join([str(item) for item in revenue_data])
            elif not isinstance(revenue_data, str):
                revenue_data = str(revenue_data)

            if competitor_data is None:
                competitor_data = ''
            elif isinstance(competitor_data, list):
                competitor_data = '\n'.join([str(item) for item in competitor_data])
            elif not isinstance(competitor_data, str):
                competitor_data = str(competitor_data)

            combined_data = f"""Business Model Data:
{business_data}

Revenue Data:
{revenue_data}

Competitor Data:
{competitor_data}"""

            # Create analysis prompt
            system_prompt = create_business_analysis_prompt(combined_data)

            # DEFENSIVE FIX: Ensure company_name is always a string
            company_name = state['company_name']
            if isinstance(company_name, list):
                company_name = str(company_name[0]) if company_name else "Unknown"
            elif not isinstance(company_name, str):
                company_name = str(company_name)

            user_input = f"Analyze the business model and competitive landscape for {company_name}."

            # Generate analysis
            fallback_structure = {
                "business_model": f"Business model analysis for {company_name}",
                "revenue_streams": ["primary_business"],
                "revenue_explanations": {
                    "primary_business": f"Main business operations of {company_name}"
                },
                "competitors": []
            }

            analysis_result = self.llm_manager.analyze_with_fallback(
                system_prompt=system_prompt,
                user_input=user_input,
                expected_json=True,
                fallback_structure=fallback_structure
            )

            # Validate and enhance results
            analysis_result = self._validate_business_analysis(analysis_result, state['company_name'])

            state['business_analysis'] = analysis_result
            logger.info(f"✅ BusinessAnalyst: Completed analysis for {state['company_name']}")

            # Extract revenue streams for progress update
            revenue_streams = analysis_result.get('revenue_analysis', {}).get('primary_revenue_streams', [])
            revenue_list = []
            if isinstance(revenue_streams, list):
                for stream in revenue_streams[:3]:  # Show first 3 revenue streams
                    if isinstance(stream, dict):
                        revenue_list.append(stream.get('stream_name', ''))
                    else:
                        revenue_list.append(str(stream))

            update_research_progress(state['company_name'], "✅ 비즈니스 분석 완료",
                                   f"수익 모델 및 경쟁 환경 분석 완료", keywords=revenue_list)

        except Exception as e:
            error_msg = f"BusinessAnalyst failed: {str(e)}"
            logger.error(error_msg)
            state['error_messages'].append(error_msg)

            # Provide minimal fallback
            # CRITICAL FIX: Use validated company_name from state
            fallback_company_name = str(state.get('company_name', 'Unknown'))
            if isinstance(state.get('company_name'), list):
                fallback_company_name = str(state['company_name'][0]) if state['company_name'] else "Unknown"

            state['business_analysis'] = {
                "business_model": f"Business model analysis pending for {fallback_company_name}",
                "revenue_streams": [],
                "revenue_explanations": {},
                "competitors": []
            }

        return state

    def _validate_business_analysis(self, analysis: Dict[str, Any], company_name: str) -> Dict[str, Any]:
        """Validate and enhance business analysis results"""

        # CRITICAL FIX: Convert LLM response structure to expected format
        # LLM returns: business_model_analysis, revenue_analysis, etc.
        # We need: business_model, revenue_streams, revenue_explanations, competitors

        if "business_model_analysis" in analysis:
            # Extract business model from nested structure
            bma = analysis.get("business_model_analysis", {})
            analysis["business_model"] = bma.get("primary_model", "") or bma.get("value_proposition", "")

        if "revenue_analysis" in analysis:
            # Extract revenue streams from nested structure
            ra = analysis.get("revenue_analysis", {})
            analysis["revenue_streams"] = ra.get("primary_revenue_streams", []) or []
            analysis["revenue_explanations"] = {}

        if "competitive_landscape" in analysis:
            # Extract competitors from nested structure
            cl = analysis.get("competitive_landscape", {})
            competitors_data = cl.get("main_competitors", []) or cl.get("competitors", [])
            analysis["competitors"] = competitors_data

        # CRITICAL FIX: Handle business_keywords (similar to technical_keywords in IndustryAnalyst)
        if "business_keywords" in analysis:
            business_keywords = analysis.get("business_keywords", [])
            # Store in explanations for web display
            explanations = analysis.get("revenue_explanations", {})
            for item in business_keywords:
                if isinstance(item, dict) and "term" in item:
                    term = item["term"]
                    if term not in explanations:
                        explanations[term] = item.get("explanation", f"비즈니스 용어: {term}")
            analysis["revenue_explanations"] = explanations

        # Ensure required fields exist
        required_fields = ["business_model", "revenue_streams", "revenue_explanations", "competitors"]
        for field in required_fields:
            if field not in analysis:
                if field == "revenue_streams":
                    analysis[field] = []
                elif field == "competitors":
                    analysis[field] = []
                elif field == "revenue_explanations":
                    analysis[field] = {}
                else:
                    analysis[field] = ""

        # Validate revenue streams
        revenue_streams = analysis.get("revenue_streams", [])

        # CRITICAL FIX: Ensure revenue_streams is always a list, not a string
        if isinstance(revenue_streams, str):
            # If LLM returned a string instead of list, convert to list
            revenue_streams = [revenue_streams] if revenue_streams else []
            logger.warning(f"FIXED: revenue_streams was a string, converted to list: {revenue_streams}")
        elif not isinstance(revenue_streams, list):
            revenue_streams = []
            logger.warning(f"FIXED: revenue_streams was {type(revenue_streams)}, converted to empty list")

        if len(revenue_streams) < Phase1Config.BUSINESS_ANALYSIS_MIN_REVENUE_STREAMS:
            analysis["revenue_streams"] = revenue_streams + [f"{company_name}_primary_business"]

        # Ensure explanations exist for all revenue streams
        explanations = analysis.get("revenue_explanations", {})

        # CRITICAL FIX: Handle both string and dict revenue streams
        processed_streams = []
        for stream in analysis["revenue_streams"]:
            if isinstance(stream, dict):
                # If stream is a dict, extract the name/key
                stream_name = stream.get("stream_name") or stream.get("name") or str(stream)
                processed_streams.append(stream_name)
                if stream_name not in explanations:
                    explanations[stream_name] = stream.get("description") or f"Revenue generated through {stream_name} activities"
            elif isinstance(stream, str):
                # If stream is already a string, use it directly
                processed_streams.append(stream)
                if stream not in explanations:
                    explanations[stream] = f"Revenue generated through {stream} activities"

        # Update with processed streams
        analysis["revenue_streams"] = processed_streams

        analysis["revenue_explanations"] = explanations

        # Validate competitors list
        competitors = analysis.get("competitors", [])
        if len(competitors) > Phase1Config.BUSINESS_ANALYSIS_MAX_COMPETITORS:
            analysis["competitors"] = competitors[:Phase1Config.BUSINESS_ANALYSIS_MAX_COMPETITORS]

        # Ensure competitor objects have required fields
        validated_competitors = []
        for competitor in analysis["competitors"]:
            if isinstance(competitor, dict):
                validated_competitor = {
                    "name": competitor.get("name", "Unknown Competitor"),
                    "description": competitor.get("description", "Competitor description not available"),
                    "competitive_position": competitor.get("competitive_position", "Position not specified")
                }
                validated_competitors.append(validated_competitor)

        analysis["competitors"] = validated_competitors

        return analysis


class Evaluator:
    """Agent responsible for evaluating data completeness and quality"""

    def __init__(self, model: str = "gpt-4o-mini", temperature: float = 0.0):
        # Use GPT-4o mini for efficient evaluation tasks
        self.llm_manager = LLMManager(model=model, temperature=temperature)
        self.agent_name = "Evaluator"
        self.model_info = f"{model} (optimized for evaluation and scoring)"

    def evaluate_research_completeness(self, state: ProspectResearchState) -> ProspectResearchState:
        """
        Evaluate the completeness and quality of collected research

        Args:
            state: Current research state with analysis results

        Returns:
            Updated state with evaluation results
        """
        try:
            # CRITICAL FIX: Validate state before processing
            state = validate_and_fix_state(state)
            logger.info(f"🔍 Evaluator: Assessing research completeness for {state['company_name']} using {self.model_info}")
            update_research_progress(state['company_name'], "🔍 연구 품질 평가 중", f"데이터 완성도 및 품질을 평가합니다 ({self.model_info})")

            # Calculate completeness score
            completeness_score = self._calculate_completeness_score(state)

            # Identify missing areas
            missing_areas = self._identify_missing_areas(state)

            # Generate recommendations
            recommendations = self._generate_recommendations(completeness_score, missing_areas, state)

            evaluation_result = {
                "completeness_score": completeness_score,
                "missing_areas": missing_areas,
                "recommendations": recommendations,
                "evaluation_timestamp": datetime.now().isoformat(),
                "meets_minimum_requirements": completeness_score >= Phase1Config.EVALUATION_MIN_COMPLETENESS_SCORE,
                "iteration_count": state['iteration_count']
            }

            state['evaluation_result'] = evaluation_result
            logger.info(f"✅ Evaluator: Completeness score {completeness_score:.2f} for {state['company_name']}")
            update_research_progress(state['company_name'], "✅ 연구 품질 평가 완료",
                                   f"완성도 점수: {completeness_score:.1f}/1.0")

        except Exception as e:
            error_msg = f"Evaluator failed: {str(e)}"
            logger.error(error_msg)
            state['error_messages'].append(error_msg)

            # Provide minimal evaluation
            state['evaluation_result'] = {
                "completeness_score": 0.5,
                "missing_areas": ["evaluation_error"],
                "recommendations": "Evaluation could not be completed",
                "meets_minimum_requirements": False
            }

        return state

    def _calculate_completeness_score(self, state: ProspectResearchState) -> float:
        """Calculate research completeness score (0.0 to 1.0)"""

        total_weight = 0
        achieved_weight = 0

        # Industry analysis completeness (weight: 30%)
        industry_weight = 0.3
        total_weight += industry_weight
        if state['industry_analysis'] and state['industry_analysis'].get("industry"):
            industry_score = 0
            if state['industry_analysis'].get("key_keywords"):
                industry_score += 0.3
            if state['industry_analysis'].get("keyword_explanations"):
                industry_score += 0.4
            if state['industry_analysis'].get("industry_overview"):
                industry_score += 0.3
            achieved_weight += industry_weight * industry_score

        # Business analysis completeness (weight: 30%)
        business_weight = 0.3
        total_weight += business_weight
        if state['business_analysis'] and state['business_analysis'].get("business_model"):
            business_score = 0
            if state['business_analysis'].get("revenue_streams"):
                business_score += 0.4
            if state['business_analysis'].get("revenue_explanations"):
                business_score += 0.3
            if state['business_analysis'].get("competitors"):
                business_score += 0.3
            achieved_weight += business_weight * business_score

        # Web data completeness (weight: 25%)
        web_data_weight = 0.25
        total_weight += web_data_weight
        if state['processed_web_data']:
            web_data_score = len(state['processed_web_data']) / 4.0  # 4 expected categories
            achieved_weight += web_data_weight * min(web_data_score, 1.0)

        # Error penalty (weight: 15%)
        error_weight = 0.15
        total_weight += error_weight
        if not state['error_messages']:
            achieved_weight += error_weight

        return achieved_weight / total_weight if total_weight > 0 else 0.0

    def _identify_missing_areas(self, state: ProspectResearchState) -> List[str]:
        """Identify areas where data is missing or insufficient"""

        missing_areas = []

        # Check required categories
        for category in Phase1Config.EVALUATION_REQUIRED_CATEGORIES:
            if category == 'industry_analysis' and not state['industry_analysis'].get("industry"):
                missing_areas.append("industry_analysis")
            elif category == 'business_analysis' and not state['business_analysis'].get("business_model"):
                missing_areas.append("business_analysis")
            elif category == 'competitor_data' and not state['business_analysis'].get("competitors"):
                missing_areas.append("competitor_data")

        # Check web data categories
        expected_web_categories = ['industry_data', 'business_model_data', 'competitor_data', 'revenue_data']
        for category in expected_web_categories:
            if category not in state['processed_web_data'] or not state['processed_web_data'][category]:
                missing_areas.append(f"web_{category}")

        return missing_areas

    def _generate_recommendations(self, score: float, missing_areas: List[str], state: ProspectResearchState) -> str:
        """Generate recommendations based on evaluation"""

        if score >= 0.9:
            return "Excellent research completeness. Ready for Phase 2 analysis."
        elif score >= Phase1Config.EVALUATION_MIN_COMPLETENESS_SCORE:
            return f"Good research quality. Consider addressing: {', '.join(missing_areas[:3])}"
        else:
            return f"Research needs improvement. Priority areas: {', '.join(missing_areas[:3])}"

class ProspectResearchOrchestrator:
    """Main orchestrator for the multi-agent prospect research system"""

    def __init__(self, user_id: int = 1):
        """
        Initialize the prospect research orchestrator

        Args:
            user_id: User ID for database operations
        """
        self.user_id = user_id

        # Initialize utilities
        self.web_researcher = WebResearcher()
        self.llm_manager = LLMManager()  # Default for orchestrator

        # Initialize agents with optimized models for each task
        self.customer_info_collector = CustomerInfoCollector(
            self.web_researcher,
            model="gpt-4o-mini",  # Basic information verification
            temperature=0.0
        )
        self.data_collector = DataCollector(self.web_researcher)
        self.industry_analyst = IndustryAnalyst(
            model="gpt-4o-mini",  # Fast keyword extraction
            temperature=0.0
        )
        self.business_analyst = BusinessAnalyst(
            model="gpt-4o",       # Complex business analysis
            temperature=0.0
        )
        self.evaluator = Evaluator(
            model="gpt-4o-mini",  # Efficient evaluation
            temperature=0.0
        )

        # Build workflow graph
        self.workflow = self._build_workflow()

    def _build_workflow(self):
        """Build the adaptive LangGraph workflow for prospect research"""

        # Create state graph
        workflow = StateGraph(ProspectResearchState)

        # Add nodes
        workflow.add_node("customer_info", self.customer_info_collector.collect_customer_info)
        workflow.add_node("data_collection", self.data_collector.collect_company_data)
        workflow.add_node("industry_analysis", self.industry_analyst.analyze_industry)
        workflow.add_node("business_analysis", self.business_analyst.analyze_business_model)
        workflow.add_node("evaluation", self.evaluator.evaluate_research_completeness)
        workflow.add_node("synthesis", self._synthesize_final_report)


        # Set entry point
        workflow.set_entry_point("customer_info")
        workflow.add_edge("customer_info", "data_collection")
        workflow.add_edge("data_collection", "industry_analysis")
        workflow.add_edge("industry_analysis", "business_analysis")
        workflow.add_edge("business_analysis", "evaluation")

        # Direct workflow from evaluation to synthesis
        workflow.add_edge("evaluation", "synthesis")

        # Set finish point
        workflow.set_finish_point("synthesis")

        return workflow.compile()





    def _synthesize_final_report(self, state: ProspectResearchState) -> ProspectResearchState:
        """Synthesize all analysis into final report"""

        try:
            # CRITICAL FIX: Validate state before processing
            state = validate_and_fix_state(state)
            logger.info(f"📋 Synthesizing final report for {state['company_name']}")
            update_research_progress(state['company_name'], "📋 최종 보고서 작성 중", "모든 분석 결과를 종합하여 보고서를 생성합니다")

            final_report = {
                "company_name": state['company_name'],
                "customer_info": state['customer_info'],
                "research_metadata": {
                    "data_collector_status": "completed" if state['raw_web_data'] else "failed",
                    "industry_analyst_status": "completed" if state['industry_analysis'] else "failed",
                    "business_analyst_status": "completed" if state['business_analysis'] else "failed",
                    "evaluator_assessment": state['evaluation_result'].get("recommendations", "unknown"),
                    "completeness_score": state['evaluation_result'].get("completeness_score", 0.0),
                    "customer_reliability": state['customer_info'].get('reliability', 'Unknown'),
                    "timestamp": datetime.now().isoformat()
                },
                "industry_analysis": state['industry_analysis'],
                "business_analysis": state['business_analysis'],
                "evaluation_result": state['evaluation_result'],
                "error_messages": state['error_messages']
            }

            state['final_report'] = final_report

            # Save to database
            self._save_to_database(final_report)

            logger.info(f"✅ Final report synthesized for {state['company_name']}")
            update_research_progress(state['company_name'], "🎉 조사 완료!", "모든 분석이 완료되어 데이터베이스에 저장되었습니다")

        except Exception as e:
            error_msg = f"Report synthesis failed: {str(e)}"
            logger.error(error_msg)
            state['error_messages'].append(error_msg)

        return state

    def _save_to_database(self, report: Dict[str, Any]):
        """Save research report to database"""

        try:
            research_data = {
                "company_name": report["company_name"],
                "sales_insight": "Phase 1 prospect research completed",
                "narrative_report": f"Research completed for {report['company_name']}",
                **report  # Include full report in research_data
            }

            company_id = Company.create_or_update_company(self.user_id, research_data)
            logger.info(f"💾 Research saved to database with ID: {company_id}")

        except Exception as e:
            logger.error(f"Database save failed: {str(e)}")

    def research_company(self, company_name: str) -> Dict[str, Any]:
        """
        Research a company using the multi-agent system

        Args:
            company_name: Name of the company to research

        Returns:
            Final research report
        """
        logger.info(f"🚀 Starting prospect research for: {company_name}")

        # Initialize state
        initial_state = ProspectResearchState(
            company_name=company_name,
            customer_info={},
            raw_web_data={},
            processed_web_data={},
            industry_analysis={},
            business_analysis={},
            evaluation_result={},
            final_report={},
            error_messages=[],
            iteration_count=0,
            max_iterations=2,
            needs_industry_research=False,
            needs_business_research=False,
            additional_research_data={}
        )

        try:
            # Execute workflow
            final_state = self.workflow.invoke(initial_state)

            logger.info(f"✅ Prospect research completed for {company_name}")
            return final_state['final_report']

        except Exception as e:
            logger.error(f"Prospect research failed for {company_name}: {str(e)}")
            return {
                "company_name": company_name,
                "error": str(e),
                "status": "failed"
            }

    def get_research_status(self, company_name: str) -> Dict[str, Any]:
        """Get status of ongoing or completed research"""

        try:
            # Query database for existing research
            companies = Company.get_user_companies(self.user_id)

            for company in companies:
                if company['company_name'] == company_name:
                    research_data = json.loads(company['research_data'])
                    return {
                        "company_name": company_name,
                        "status": "completed",
                        "completeness_score": research_data.get("evaluation_result", {}).get("completeness_score", 0.0),
                        "last_updated": company['updated_at']
                    }

            return {
                "company_name": company_name,
                "status": "not_found",
                "message": "No research found for this company"
            }

        except Exception as e:
            logger.error(f"Status check failed: {str(e)}")
            return {
                "company_name": company_name,
                "status": "error",
                "error": str(e)
            }


# Convenience function for direct usage
def research_prospect(company_name: str, user_id: int = 1) -> Dict[str, Any]:
    """
    Convenience function to research a prospect company

    Args:
        company_name: Name of the company to research
        user_id: User ID for database operations

    Returns:
        Research report dictionary
    """
    orchestrator = ProspectResearchOrchestrator(user_id)
    return orchestrator.research_company(company_name)


def collect_company_details():
    """Interactive function to collect comprehensive company information"""
    print("🏢 DeepenClient 회사 정보 수집")
    print("=" * 50)
    print("정확한 조사를 위해 회사 정보를 입력해주세요.")
    print("(알고 있는 정보만 입력하시면 됩니다. 모르는 항목은 엔터로 건너뛰세요)\n")

    # Collect company information
    company_info = {}

    # Essential information
    while True:
        company_name = input("📝 회사명 (필수): ").strip()
        if company_name:
            company_info['company_name'] = company_name
            break
        print("⚠️  회사명은 필수입니다. 다시 입력해주세요.")

    # Optional detailed information
    website = input("🌐 홈페이지 주소 (예: samsung.com): ").strip()
    if website:
        company_info['website'] = website

    industry = input("🏭 업종/산업 (예: 반도체, IT서비스, 제조업): ").strip()
    if industry:
        company_info['industry'] = industry

    location = input("📍 본사 위치 (예: 서울, 수원, 부산): ").strip()
    if location:
        company_info['location'] = location

    stock_code = input("📈 주식 종목코드 (예: 005930): ").strip()
    if stock_code:
        company_info['stock_code'] = stock_code

    company_type = input("🏢 기업 형태 (예: 대기업, 중소기업, 스타트업): ").strip()
    if company_type:
        company_info['company_type'] = company_type

    ceo_name = input("👤 대표자명 (예: 김철수): ").strip()
    if ceo_name:
        company_info['ceo'] = ceo_name

    additional_info = input("📋 추가 정보 (제품명, 사업분야 등): ").strip()
    if additional_info:
        company_info['additional_info'] = additional_info

    # Confirmation
    print("\n" + "=" * 50)
    print("📋 입력하신 정보:")
    print("=" * 50)
    for key, value in company_info.items():
        key_names = {
            'company_name': '회사명',
            'website': '홈페이지',
            'industry': '업종',
            'location': '위치',
            'stock_code': '종목코드',
            'company_type': '기업형태',
            'ceo': '대표자',
            'additional_info': '추가정보'
        }
        print(f"• {key_names[key]}: {value}")

    while True:
        confirm = input("\n이 정보로 조사를 시작하시겠습니까? (y/n): ").strip().lower()
        if confirm in ['y', 'yes', '네', 'ㅇ']:
            return company_info
        elif confirm in ['n', 'no', '아니오', 'ㄴ']:
            print("정보를 다시 입력해주세요.\n")
            return collect_company_details()
        else:
            print("y(예) 또는 n(아니오)로 답해주세요.")


if __name__ == "__main__":
    import sys

    # Check if company name provided as argument
    if len(sys.argv) == 2:
        # Simple mode: just company name
        company_name = sys.argv[1]
        company_details = {'company_name': company_name}
        print(f"🚀 Starting prospect research for: {company_name}")
    else:
        # Interactive mode: collect detailed information
        print("🏢 DeepenClient Prospect Research System")
        print("=" * 50)
        company_details = collect_company_details()
        print(f"\n🚀 Starting detailed prospect research...")

    # Create orchestrator and run research
    orchestrator = ProspectResearchOrchestrator()

    try:
        # Pass detailed company information to the orchestrator
        state = ProspectResearchState(
            company_name=company_details['company_name'],
            customer_info=company_details,  # Pre-populate with collected info
            raw_web_data={},
            processed_web_data={},
            industry_analysis={},
            business_analysis={},
            evaluation_result={},
            final_report={},
            error_messages=[],
            iteration_count=0,
            max_iterations=2,
            needs_industry_research=False,
            needs_business_research=False,
            additional_research_data={}
        )

        result = orchestrator.workflow.invoke(state)

        print("\n=== RESEARCH RESULT ===")
        print(json.dumps(result.get('final_report', result), indent=2, ensure_ascii=False))

    except Exception as e:
        print(f"Research failed: {str(e)}")
        sys.exit(1)