import os
import datetime
import json
from typing import TypedDict, List, Annotated, Dict
from operator import add
import re

from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_ollama import ChatOllama
from ddgs import DDGS
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

# 설정 정보 출력 여부를 추적하는 전역 변수
_config_displayed = False

# --- LLM 설정 함수 ---
def get_llm(model_type="light", temperature=0.1):
    """
    환경 변수에 따라 OpenAI 또는 Ollama LLM을 반환하는 함수
    
    Args:
        model_type: "light" (빠른 분석용) 또는 "heavy" (복잡한 분석용)
        temperature: 창의성 수준 (0.0 ~ 1.0)
    
    Returns:
        LangChain LLM 객체
    """
    global _config_displayed
    provider = os.getenv("LLM_PROVIDER", "openai").lower()
    
    if provider == "ollama":
        base_url = os.getenv("OLLAMA_BASE_URL", "http://hojaelee.com:15000")
        model_name = os.getenv("OLLAMA_MODEL", "deepseek-r1:8b")
        api_key = os.getenv("OLLAMA_API_KEY")
        
        # 설정 정보는 처음 한 번만 출력
        if not _config_displayed:
            print(f"   🦙 Using Ollama: {model_name}")
            print(f"   🔗 Base URL: {base_url}")
            print(f"   🔑 API Key: {'***' + api_key[-8:] if api_key else 'None'}")
            _config_displayed = True
        
        # API 키가 있는 경우 헤더에 추가
        ollama_kwargs = {
            "model": model_name,
            "base_url": base_url,
            "temperature": temperature
        }
        
        if api_key:
            # ChatOllama의 client_kwargs를 통한 인증 설정
            ollama_kwargs["client_kwargs"] = {
                "headers": {"Authorization": f"Bearer {api_key}"}
            }
        
        return ChatOllama(**ollama_kwargs)
    else:  # OpenAI가 기본값
        if model_type == "light":
            model_name = "gpt-4o-mini"
        else:  # heavy
            model_name = "gpt-4-turbo"
            
        # 설정 정보는 처음 한 번만 출력
        if not _config_displayed:
            print(f"   🤖 Using OpenAI: {model_name}")
            _config_displayed = True
        return ChatOpenAI(
            model=model_name,
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            temperature=temperature
        )

# --- 상태(State) 객체 타입 정의 ---
# (기존과 동일)
class IndustryReport(TypedDict):
    industry_classification: str
    core_products_services: List[str]
    business_model: str
    key_terminology: List[Dict[str, str]]
    competitive_landscape: str
    recent_strategic_moves: str
    summary: str

class FinancialReport(TypedDict):
    financial_health_summary: str
    revenue_signal: str
    investment_signal: str
    major_investors: List[str]

class HrReport(TypedDict):
    organization_size: any
    key_hiring_areas: List[str]
    leadership_focus: str
    organizational_change_signal: str
    recruitment_trends: str ## 개선점: hr_analyst_node의 JSON 형식과 일치시키기 위해 추가

class DataSource(TypedDict):
    source_type: str
    urls: List[str]
    collection_time: str
    reliability: str
    query_breakdown: Dict[str, int] ## 개선점: collector_node의 출력 형식과 일치시키기 위해 추가
    url_dates: Dict[str, str]  # URL별 게시일자 정보 매핑


class Phase1Report(TypedDict):
    """Phase 1 전용 출력 형식: 미팅 전 고객 회사 분석"""
    industry_keywords: List[Dict[str, str]]  # 키워드와 설명
    industry_overview: str  # 고객이 속한 산업 설명
    business_keywords: List[Dict[str, str]]  # 비즈니스 관련 키워드
    business_model: str  # 고객의 비즈니스 모델
    revenue_structure: str  # 수익 구조 설명
    competitors: List[Dict[str, str]]  # 경쟁사 정보 (이름, 설명)

class AgentState(TypedDict):
    company_name: str
    official_names: dict  # 정확한 영문명 및 관련 정보 저장
    search_content: str
    industry_report: IndustryReport
    financial_report: FinancialReport
    hr_report: HrReport
    phase1_report: Phase1Report  # Phase 1 전용 보고서
    final_insight: str
    intermediate_steps: Annotated[List[str], add]
    data_sources: Annotated[List[DataSource], add]
    narrative_report: str
    queries: List[str]
    decision: str
    data_gaps: List[str]
    collection_iteration: int
    targeted_search_queries: List[str]


# --- 새로운 LLM 기반 헬퍼 함수들 ---

def extract_json_from_text(text: str) -> dict:
    """텍스트에서 JSON을 추출하는 함수 (Ollama의 실제 출력 패턴 대응)"""
    import re
    
    text = text.strip()
    
    # 1. Ollama의 <think> 태그 제거
    if '<think>' in text:
        # <think>...</think> 부분 제거
        text = re.sub(r'<think>.*?</think>', '', text, flags=re.DOTALL)
        text = text.strip()
    
    # 2. ```json 코드 블록에서 JSON 추출 (Ollama의 주요 패턴)
    json_match = re.search(r'```json\s*(.*?)\s*```', text, re.DOTALL)
    if json_match:
        json_text = json_match.group(1).strip()
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            pass
    
    # 3. 일반 코드 블록에서 JSON 추출
    code_match = re.search(r'```\s*(.*?)\s*```', text, re.DOTALL)
    if code_match:
        json_text = code_match.group(1).strip()
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            pass
    
    # 4. 순수 JSON 시도 (OpenAI의 주요 패턴)
    if text.startswith('{') and text.endswith('}'):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            pass
    
    # 5. 중괄호로 둘러싸인 첫 번째 JSON 찾기
    start_idx = text.find('{')
    if start_idx != -1:
        # 균형잡힌 중괄호를 찾기 위한 간단한 파서
        count = 0
        for i, char in enumerate(text[start_idx:], start_idx):
            if char == '{':
                count += 1
            elif char == '}':
                count -= 1
                if count == 0:
                    json_text = text[start_idx:i+1]
                    try:
                        return json.loads(json_text)
                    except json.JSONDecodeError:
                        break
    
    # 6. 실패시 예외 발생
    raise json.JSONDecodeError(f"No valid JSON found in text: {text[:200]}...", "", 0)

def get_official_company_name(company_name: str, search_data: str) -> dict:
    """검색 데이터를 분석하여 정확한 영문 회사명을 찾는 함수"""
    llm = get_llm("light", temperature=0.1)
    
    prompt = f"""
검색 결과를 분석하여 '{company_name}'의 정확한 영문 회사명을 찾아주세요.

=== 검색 데이터 ===
{search_data[:3000]}

다음 우선순위로 영문명을 찾아주세요:
1. 회사 공식 웹사이트의 영문명
2. 회사 공식 문서나 보도자료의 영문명  
3. 신뢰할 수 있는 기업 데이터베이스의 영문명
4. 공식 SNS나 LinkedIn 프로필의 영문명

중요: 발음 기반 추측이 아닌, 실제 검색 결과에서 확인된 공식 영문명만 사용하세요.

JSON 응답:
{{
    "korean_name": "원래 한글명",
    "official_english_name": "공식 영문명 (검색에서 확인된 경우만)",
    "confidence": "high/medium/low",
    "source": "어디서 찾았는지 (웹사이트/보도자료/기업DB 등)",
    "alternative_names": ["다른 영문명들이 있다면 리스트"]
}}

영문명을 찾지 못했다면:
{{
    "korean_name": "원래 한글명",
    "official_english_name": null,
    "confidence": "none",
    "source": "not_found",
    "alternative_names": []
}}
"""
    
    try:
        response = llm.invoke(prompt)
        # 강화된 JSON 파싱 시도
        result = extract_json_from_text(response.content)
        return result
    except Exception as e:
        print(f"   ⚠️ 영문명 검색 오류: {e}")
        return {
            "korean_name": company_name,
            "official_english_name": None,
            "confidence": "none",
            "source": "parsing_error",
            "alternative_names": []
        }

def analyze_company_with_llm(basic_data: str, company_name: str) -> dict:
    """사전 검색 결과로 회사 특성 분석 (LLM 기반)"""
    llm = get_llm("light", temperature=0.1)
    
    prompt = f"""
'{company_name}'에 대한 기본 정보를 분석해서 회사 특성을 파악하고 검색 전략을 수립하세요.

=== 기본 수집 데이터 ===
{basic_data[:4000]}

다음 관점에서 분석:
1. 회사 규모 (스타트업/중견/대기업/글로벌)
2. 업종 (IT/제조/서비스/금융/바이오 등)  
3. 사업 형태 (B2B/B2C/플랫폼 등)
4. 정보 공개 수준 (상장/비상장/신생기업)

JSON 응답:
{{
    "company_type": "스타트업/중견기업/대기업/글로벌기업",
    "industry": "IT서비스/제조업/금융/바이오/기타",
    "business_model": "B2B/B2C/플랫폼/기타", 
    "info_level": "풍부/보통/제한적",
    "search_focus": ["우선검색영역1", "우선검색영역2", "우선검색영역3"]
}}
"""
    
    try:
        # OpenAI의 경우만 response_format 사용
        if os.getenv('LLM_PROVIDER', 'openai').lower() == 'openai':
            llm_with_json = llm.bind(response_format={"type": "json_object"})
        else:
            llm_with_json = llm
        response = llm_with_json.invoke(prompt)
        
        # 새로운 JSON 추출 함수 사용
        profile = extract_json_from_text(response.content)
        
        print(f"   🏢 회사 특성: {profile.get('company_type')} | {profile.get('industry')} | {profile.get('business_model')}")
        return profile
    except Exception as e:
        print(f"   ⚠️ 회사 특성 분석 실패: {e}")
        try:
            print(f"   📝 원본 응답 (전체): {response.content}")
            print(f"   📝 응답 타입: {type(response.content)}")
            print(f"   📝 응답 길이: {len(response.content) if response.content else 0}")
        except NameError:
            print("   📝 응답 받기 전에 오류 발생 (타임아웃 등)")
        return {"company_type": "중견기업", "industry": "기타", "search_focus": ["general", "business", "news"]}

def generate_smart_queries_with_llm(company_name: str, company_profile: dict, official_names: dict = None) -> List[str]:
    """회사 특성에 맞춤화된 스마트 쿼리 생성 (LLM 기반) - 정확한 영문명 활용"""
    llm = get_llm("light", temperature=0.1)
    
    # 영문명 정보 준비
    english_name = ""
    if official_names and official_names.get('official_english_name'):
        english_name = official_names['official_english_name']
        name_instruction = f"""
=== 중요: 정확한 회사명 사용 ===
한글명: {company_name}
공식 영문명: {english_name}
신뢰도: {official_names.get('confidence', 'unknown')}
출처: {official_names.get('source', 'unknown')}

검색 쿼리에서는 반드시 이 공식 영문명 '{english_name}'을 사용하세요.
발음 기반 추측이나 변형된 영문명을 사용하지 마세요."""
    else:
        name_instruction = f"""
=== 회사명 주의사항 ===
'{company_name}'의 정확한 영문명을 찾지 못했습니다.
검색 쿼리에서는 한글명을 주로 사용하고, 영문 검색이 필요한 경우 매우 신중하게 접근하세요."""
    
    prompt = f"""
'{company_name}' 특성에 맞는 효율적인 검색 쿼리 8-12개를 생성하세요.

{name_instruction}

=== 회사 특성 ===
유형: {company_profile.get('company_type', 'Unknown')}
업종: {company_profile.get('industry', 'Unknown')}
사업모델: {company_profile.get('business_model', 'Unknown')}
우선영역: {', '.join(company_profile.get('search_focus', []))}

전략:
- 스타트업: 투자유치, 창립자, 최신동향 중심
- 대기업: 사업부문, 실적, 전략방향 중심
- IT기업: 기술스택, 제품, 개발자채용 중심
- 제조업: 제품라인, 공장, 협력사 중심

JSON 응답:
{{
    "queries": [
        "검색쿼리1",
        "검색쿼리2",
        ...
    ]
}}
"""
    
    try:
        # OpenAI의 경우만 response_format 사용
        if os.getenv('LLM_PROVIDER', 'openai').lower() == 'openai':
            llm_with_json = llm.bind(response_format={"type": "json_object"})
        else:
            llm_with_json = llm
        response = llm_with_json.invoke(prompt)
        
        # 새로운 JSON 추출 함수 사용
        result = extract_json_from_text(response.content)
        
        queries = result.get("queries", [])
        if not queries:
            print("   ⚠️ 쿼리 배열이 비어있음")
            raise ValueError("Empty queries array")
            
        print(f"   🎯 생성된 맞춤 쿼리: {len(queries)}개")
        return queries[:12]
    except Exception as e:
        print(f"   ⚠️ 스마트 쿼리 생성 실패: {e}")
        try:
            print(f"   📝 원본 응답 (일부): {response.content[:300]}...")
            print(f"   📝 응답 타입: {type(response.content)}")
        except NameError:
            print("   📝 응답 받기 전에 오류 발생 (타임아웃 등)")
        # 기본 쿼리로 fallback
        return [
            f'"{company_name}" 회사소개 OR about',
            f'"{company_name}" 사업분야 OR business',
            f'"{company_name}" 최근 뉴스 OR news 2024',
            f'"{company_name}" 서비스 OR products',
            f'"{company_name}" 매출 OR revenue',
            f'"{company_name}" 채용 OR careers'
        ]

def verify_search_result_relevance(result: dict, company_name: str, company_profile: dict) -> dict:
    """검색 결과가 타겟 회사와 실제로 관련있는지 검증하고 관련성 점수 반환"""
    llm = get_llm("light", temperature=0.1)
    
    title = result.get('title', '')
    content = result.get('content', '')[:2000]  # 처음 2000자만 사용
    url = result.get('url', '')
    publication_date = result.get('publication_date', 'unknown')
    
    prompt = f"""
다음 검색 결과가 '{company_name}' 회사와 실제로 관련된 내용인지 검증하세요.

=== 타겟 회사 정보 ===
회사명: {company_name}
회사 유형: {company_profile.get('company_type', 'Unknown')}
업종: {company_profile.get('industry', 'Unknown')}
사업모델: {company_profile.get('business_model', 'Unknown')}

=== 검증할 검색 결과 ===
제목: {title}
URL: {url}
게시일: {publication_date}
내용: {content}

검증 기준:
1. 회사명 일치 (동명의 다른 회사가 아닌가?)
2. 업종 일치 (타겟 회사의 사업분야와 관련있는가?)
3. 지역/국가 일치 (같은 지역의 회사인가?)
4. 내용 관련성 (타겟 회사의 실제 사업/활동과 관련있는가?)

JSON 응답:
{{
    "relevance_score": 0.85,  // 관련성 점수 0.0-1.0
    "is_relevant": true,      // 관련 있음 여부
    "confidence": 0.9,        // 판단 신뢰도
    "reasons": ["일치하는 요소들"],
    "concerns": ["의심스러운 요소들"],
    "recency_bonus": 0.1      // 최신성 보너스 0.0-0.2
}}
"""
    
    try:
        # OpenAI의 경우만 response_format 사용
        if os.getenv('LLM_PROVIDER', 'openai').lower() == 'openai':
            llm_with_json = llm.bind(response_format={"type": "json_object"})
        else:
            llm_with_json = llm
        response = llm_with_json.invoke(prompt)
        
        verification = extract_json_from_text(response.content)
        
        # 최신성 보너스 계산 (게시일자 기반)
        recency_bonus = calculate_recency_bonus(publication_date)
        verification['recency_bonus'] = recency_bonus
        
        # 최종 점수에 최신성 보너스 적용
        base_score = verification.get('relevance_score', 0.5)
        verification['final_score'] = min(1.0, base_score + recency_bonus)
        
        return verification
    except Exception as e:
        print(f"   ⚠️ 관련성 검증 실패: {e}")
        return {
            "relevance_score": 0.5,
            "is_relevant": True,  # 기본값으로 관련있음으로 처리
            "confidence": 0.3,
            "reasons": [],
            "concerns": ["검증 실패"],
            "recency_bonus": 0.0,
            "final_score": 0.5
        }

def calculate_recency_bonus(publication_date: str) -> float:
    """게시일자 기반 최신성 보너스 계산"""
    if not publication_date or publication_date == 'unknown':
        return 0.0
    
    try:
        # 다양한 날짜 형식 처리
        date_formats = [
            "%Y-%m-%d",
            "%Y.%m.%d", 
            "%Y/%m/%d",
            "%m/%d/%Y",
            "%d.%m.%Y"
        ]
        
        pub_date = None
        for fmt in date_formats:
            try:
                pub_date = datetime.datetime.strptime(publication_date, fmt)
                break
            except ValueError:
                continue
        
        if not pub_date:
            return 0.0
        
        # 현재 시간과의 차이 계산
        now = datetime.datetime.now()
        days_diff = (now - pub_date).days
        
        # 최신성 보너스 계산
        if days_diff <= 30:  # 1개월 이내
            return 0.2
        elif days_diff <= 90:  # 3개월 이내
            return 0.15
        elif days_diff <= 180:  # 6개월 이내
            return 0.1
        elif days_diff <= 365:  # 1년 이내
            return 0.05
        else:
            return 0.0
            
    except Exception as e:
        print(f"   ⚠️ 날짜 파싱 오류: {e}")
        return 0.0

def extract_keywords_from_search_results(results: List[dict], company_name: str) -> dict:
    """검색 결과에서 핵심 키워드를 추출하여 정교화된 검색을 위한 정보 생성"""
    llm = get_llm("light", temperature=0.1)
    
    # 검색 결과에서 제목과 내용 추출 (처음 5개만 사용)
    result_summaries = []
    for i, result in enumerate(results[:5]):
        title = result.get('title', '')
        content = result.get('content', '')[:500]  # 처음 500자만
        result_summaries.append(f"결과 {i+1}: {title}\n내용: {content}\n")
    
    combined_results = "\n".join(result_summaries)
    
    prompt = f"""
'{company_name}'에 대한 검색 결과에서 핵심 키워드와 정보를 추출해주세요.

=== 검색 결과 ===
{combined_results}

다음을 추출하세요:
1. 핵심 키워드: 회사와 관련된 중요한 키워드들
2. 제품/서비스명: 실제 제품이나 서비스 이름들
3. 임원/인물: 언급된 주요 인물들
4. 파트너사/고객사: 언급된 다른 회사들
5. 기술스택: IT 관련 기술이나 도구들
6. 지역정보: 본사, 지사, 서비스 지역 등
7. 부족한 정보: 더 찾아야 할 정보 영역들

JSON 응답:
{{
    "core_keywords": ["핵심키워드1", "핵심키워드2"],
    "products_services": ["제품명1", "서비스명1"],
    "key_people": ["CEO이름", "임원이름"],
    "partner_companies": ["파트너사1", "고객사1"], 
    "tech_stack": ["기술1", "도구1"],
    "locations": ["서울", "판교"],
    "missing_info": ["부족한영역1", "부족한영역2"],
    "refinement_suggestions": ["정교화검색어1", "정교화검색어2"]
}}
"""
    
    try:
        # OpenAI의 경우만 response_format 사용
        if os.getenv('LLM_PROVIDER', 'openai').lower() == 'openai':
            llm_with_json = llm.bind(response_format={"type": "json_object"})
        else:
            llm_with_json = llm
        response = llm_with_json.invoke(prompt)
        
        keywords_info = extract_json_from_text(response.content)
        
        print(f"   🔍 추출된 핵심 키워드: {len(keywords_info.get('core_keywords', []))}개")
        print(f"   📦 제품/서비스: {len(keywords_info.get('products_services', []))}개")
        print(f"   👥 주요 인물: {len(keywords_info.get('key_people', []))}개")
        
        return keywords_info
    except Exception as e:
        print(f"   ⚠️ 키워드 추출 실패: {e}")
        return {
            "core_keywords": [],
            "products_services": [],
            "key_people": [],
            "partner_companies": [],
            "tech_stack": [],
            "locations": [],
            "missing_info": ["기본 정보", "최신 동향"],
            "refinement_suggestions": []
        }

def generate_refined_queries(company_name: str, keywords_info: dict, company_profile: dict) -> List[str]:
    """추출된 키워드를 바탕으로 정교화된 검색 쿼리 생성"""
    refined_queries = []
    
    # 제품/서비스 기반 쿼리
    for product in keywords_info.get('products_services', [])[:3]:
        refined_queries.append(f'"{company_name}" "{product}" 특징 OR 기능')
        
    # 핵심 키워드 기반 쿼리  
    for keyword in keywords_info.get('core_keywords', [])[:2]:
        refined_queries.append(f'"{company_name}" "{keyword}" 2024')
        
    # 주요 인물 기반 쿼리
    for person in keywords_info.get('key_people', [])[:2]:
        refined_queries.append(f'"{company_name}" "{person}" 인터뷰 OR 발언')
        
    # 파트너사/경쟁사 기반 쿼리
    for partner in keywords_info.get('partner_companies', [])[:2]:
        refined_queries.append(f'"{company_name}" "{partner}" 협력 OR 제휴')
        
    # 지역 기반 쿼리
    for location in keywords_info.get('locations', [])[:1]:
        refined_queries.append(f'"{company_name}" {location} 사무실 OR 지사')
        
    # 부족한 정보 기반 보완 쿼리
    for missing in keywords_info.get('missing_info', [])[:2]:
        refined_queries.append(f'"{company_name}" {missing} 최신')
        
    # 추천 검색어 직접 추가
    for suggestion in keywords_info.get('refinement_suggestions', [])[:3]:
        refined_queries.append(suggestion)
    
    # 중복 제거 및 개수 제한
    unique_queries = list(dict.fromkeys(refined_queries))
    return unique_queries[:8]  # 최대 8개

def validate_collected_data(search_results: List[dict], company_name: str, company_profile: dict) -> dict:
    """수집된 데이터의 전체적인 품질과 일관성을 검증"""
    llm = get_llm("light", temperature=0.1)
    
    # 검색 결과 요약 생성
    result_summaries = []
    for i, result in enumerate(search_results[:10]):  # 최대 10개만 검토
        title = result.get('title', '')
        content = result.get('content', '')[:300]  # 처음 300자만
        verification_score = result.get('verification', {}).get('final_score', 0.5)
        result_summaries.append(f"결과 {i+1} (점수: {verification_score:.2f}): {title}\n내용: {content}\n")
    
    combined_summaries = "\n".join(result_summaries)
    
    prompt = f"""
'{company_name}'에 대해 수집된 검색 데이터의 전체적인 품질과 일관성을 검증하세요.

=== 타겟 회사 정보 ===
회사명: {company_name}
회사 유형: {company_profile.get('company_type', 'Unknown')}
업종: {company_profile.get('industry', 'Unknown')}
사업모델: {company_profile.get('business_model', 'Unknown')}

=== 수집된 검색 결과들 ===
{combined_summaries}

검증 기준:
1. 일관성: 모든 결과가 같은 회사를 다루고 있는가?
2. 신뢰성: 정보의 출처가 믿을만한가?
3. 최신성: 최근 정보가 충분히 포함되어 있는가?
4. 완전성: B2B 영업에 필요한 정보가 충분한가?
5. 정확성: 명백히 잘못된 정보는 없는가?

JSON 응답:
{{
    "overall_quality": 0.85,          // 전체 품질 점수 0.0-1.0
    "consistency_score": 0.9,         // 일관성 점수
    "reliability_score": 0.8,         // 신뢰성 점수
    "recency_score": 0.7,             // 최신성 점수
    "completeness_score": 0.8,        // 완전성 점수
    "accuracy_score": 0.95,           // 정확성 점수
    "data_issues": ["이슈1", "이슈2"], // 발견된 문제점들
    "quality_summary": "품질 평가 요약",
    "recommendations": ["개선사항1", "개선사항2"],
    "confidence": 0.85                // 검증 결과의 신뢰도
}}
"""
    
    try:
        # OpenAI의 경우만 response_format 사용
        if os.getenv('LLM_PROVIDER', 'openai').lower() == 'openai':
            llm_with_json = llm.bind(response_format={"type": "json_object"})
        else:
            llm_with_json = llm
        response = llm_with_json.invoke(prompt)
        
        validation_result = extract_json_from_text(response.content)
        
        overall_quality = validation_result.get('overall_quality', 0.5)
        print(f"   📊 데이터 품질 검증 완료: {overall_quality:.2f}/1.0")
        print(f"   📈 세부 점수 - 일관성: {validation_result.get('consistency_score', 0.5):.2f}, "
              f"신뢰성: {validation_result.get('reliability_score', 0.5):.2f}, "
              f"최신성: {validation_result.get('recency_score', 0.5):.2f}")
        
        if validation_result.get('data_issues'):
            print(f"   ⚠️ 발견된 이슈: {', '.join(validation_result.get('data_issues', []))}")
            
        return validation_result
    except Exception as e:
        print(f"   ⚠️ 데이터 검증 실패: {e}")
        return {
            "overall_quality": 0.5,
            "consistency_score": 0.5,
            "reliability_score": 0.5,
            "recency_score": 0.5,
            "completeness_score": 0.5,
            "accuracy_score": 0.5,
            "data_issues": ["검증 실패"],
            "quality_summary": "검증 과정에서 오류 발생",
            "recommendations": ["다시 검증 필요"],
            "confidence": 0.3
        }

def filter_low_quality_data(search_results: List[dict], validation_result: dict, min_quality_threshold: float = 0.3) -> List[dict]:
    """품질이 낮은 데이터를 필터링"""
    
    # 전체 품질이 너무 낮으면 모든 데이터 유지 (데이터가 없는 것보다는 나음)
    overall_quality = validation_result.get('overall_quality', 0.5)
    if overall_quality < 0.4:
        print(f"   ⚠️ 전체 데이터 품질이 낮음 ({overall_quality:.2f}), 모든 데이터 유지")
        return search_results
    
    # 개별 검색 결과 필터링
    filtered_results = []
    for result in search_results:
        verification = result.get('verification', {})
        final_score = verification.get('final_score', 0.5)
        
        # 최소 품질 기준을 통과한 결과만 유지
        if final_score >= min_quality_threshold:
            filtered_results.append(result)
        else:
            print(f"   🗑️ 낮은 품질로 필터됨: {result.get('title', '')[:40]}... (점수: {final_score:.2f})")
    
    print(f"   ✅ 품질 필터링 완료: {len(filtered_results)}/{len(search_results)}개 결과 유지")
    return filtered_results

def evaluate_data_quality_with_llm(web_data: str, company_name: str) -> dict:
    """LLM이 수집된 데이터의 완성도를 종합 평가"""
    llm = get_llm("light", temperature=0.1)
    
    # 데이터가 너무 길면 요약
    data_summary = web_data[:10000] if len(web_data) > 10000 else web_data
    
    prompt = f"""
'{company_name}'에 대해 수집된 데이터를 B2B 영업 관점에서 완성도를 평가하세요.

=== 수집된 데이터 ===
{data_summary}

다음 영역별로 데이터 충분성 평가:
1. 회사 기본정보 (사업분야, 규모, 위치)
2. 비즈니스 모델 (수익구조, 주요 제품/서비스)  
3. 시장 위치 (업계 포지션, 경쟁사)
4. 최신 동향 (최근 뉴스, 변화, 성장)
5. 조직 정보 (직원수, 채용, 조직구조)
6. 재무/투자 (매출, 투자유치, 성장성)

JSON 응답:
{{
    "overall_score": 0.75,  // 전체 완성도 0.0-1.0
    "summary": "데이터 품질 종합 평가",
    "sufficient_areas": ["충분한 영역들"],
    "missing_areas": ["부족한 영역들"], 
    "needs_more_search": true,  // 추가 검색 필요 여부
    "priority_gaps": ["우선보완영역1", "우선보완영역2"]
}}
"""
    
    try:
        # OpenAI의 경우만 response_format 사용
        if os.getenv('LLM_PROVIDER', 'openai').lower() == 'openai':
            llm_with_json = llm.bind(response_format={"type": "json_object"})
        else:
            llm_with_json = llm
        response = llm_with_json.invoke(prompt)
        
        # 새로운 JSON 추출 함수 사용
        analysis = extract_json_from_text(response.content)
        
        score = analysis.get("overall_score", 0.5)
        print(f"   📊 데이터 완성도: {score:.2f}/1.0")
        if analysis.get("missing_areas"):
            print(f"   ❌ 부족 영역: {', '.join(analysis.get('missing_areas', []))}")
        
        return analysis
    except Exception as e:
        print(f"   ⚠️ 데이터 품질 평가 실패: {e}")
        return {
            "overall_score": 0.6,
            "needs_more_search": True,
            "missing_areas": ["general_info"],
            "priority_gaps": ["company_details"]
        }

def generate_gap_queries_with_llm(company_name: str, missing_areas: List[str], current_data: str = "") -> List[str]:
    """부족한 영역에 특화된 보완 쿼리 생성 (LLM 기반)"""
    llm = get_llm("light", temperature=0.1)
    
    prompt = f"""
'{company_name}'의 데이터 수집에서 다음 영역이 부족합니다. 이를 보완할 3-6개의 정확한 검색 쿼리를 생성하세요.

부족한 영역: {', '.join(missing_areas)}

요구사항:
- 부족한 영역만 정확히 타겟팅
- 신뢰할만한 소스 위주 (공식발표, 언론보도, 업계리포트)
- 일반적 정보보다는 구체적이고 깊이있는 정보

JSON 응답:
{{
    "targeted_queries": [
        "보완 쿼리1",
        "보완 쿼리2",
        ...
    ]
}}
"""
    
    try:
        # OpenAI의 경우만 response_format 사용
        if os.getenv('LLM_PROVIDER', 'openai').lower() == 'openai':
            llm_with_json = llm.bind(response_format={"type": "json_object"})
        else:
            llm_with_json = llm
        response = llm_with_json.invoke(prompt)
        
        # JSON 추출 시도 (더 강화된 처리)
        response_text = response.content.strip()
        
        # JSON이 markdown 코드블록으로 감싸져 있는 경우 처리
        if response_text.startswith('```json'):
            response_text = response_text.split('```json')[1].split('```')[0].strip()
        elif response_text.startswith('```'):
            response_text = response_text.split('```')[1].split('```')[0].strip()
        
        # 중괄호로 둘러싸인 JSON 부분만 추출
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}') + 1
        if start_idx != -1 and end_idx != 0:
            json_text = response_text[start_idx:end_idx]
        else:
            json_text = response_text
            
        # JSON 유효성 검사 및 파싱
        try:
            result = json.loads(json_text)
        except json.JSONDecodeError as json_err:
            print(f"   ⚠️ 보완 쿼리 JSON 파싱 실패: {json_err}")
            print(f"   📝 파싱 시도한 텍스트: {json_text[:100]}...")
            raise json_err
        
        queries = result.get("targeted_queries", [])
        print(f"   🔧 생성된 보완 쿼리: {len(queries)}개")
        return queries[:6]
    except Exception as e:
        print(f"   ⚠️ 보완 쿼리 생성 실패: {e}")
        return []

# --- 헬퍼 함수 및 신규 노드 ---

def extract_publication_date_with_llm(title: str, content: str, url: str) -> str:
    """LLM을 사용하여 웹 콘텐츠에서 게시일자 추출"""
    llm = get_llm("light", temperature=0.0)
    
    # 텍스트가 너무 길면 앞부분만 사용
    content_sample = content[:1000] if len(content) > 1000 else content
    
    prompt = f"""
다음 웹 콘텐츠에서 게시일자를 찾아주세요. 가능한 정확한 날짜를 추출하되, 없으면 추정도 가능합니다.

URL: {url}
제목: {title}
내용: {content_sample}

다음 우선순위로 날짜를 찾아주세요:
1. 명시적 게시일자 (Published, 작성일, 등록일 등)
2. 뉴스 기사의 보도일자
3. URL에 포함된 날짜 패턴 (/2024/03/ 등)
4. 내용에서 언급된 최신 날짜

JSON 응답:
{{
    "publication_date": "YYYY-MM-DD 형식 또는 YYYY-MM 또는 YYYY",
    "confidence": "high/medium/low/none",
    "source": "어디서 찾았는지 (제목/내용/URL/추정)"
}}

날짜를 전혀 찾을 수 없다면:
{{
    "publication_date": "unknown",
    "confidence": "none", 
    "source": "not_found"
}}
"""
    
    try:
        response = llm.invoke(prompt)
        date_info = extract_json_from_text(response.content)
        return date_info.get("publication_date", "unknown")
    except Exception as e:
        print(f"   ⚠️ 날짜 추출 오류 ({url[:50]}...): {e}")
        return "unknown"

def execute_search_duckduckgo(query: str, max_results: int = 3) -> List[dict]:
    """DuckDuckGo로 검색을 수행하는 fallback 함수 - 게시일자 정보 포함"""
    try:
        with DDGS() as ddgs:
            results = []
            for result in ddgs.text(query, max_results=max_results):
                title = result.get('title', '')
                url = result.get('href', '')
                content = result.get('body', '')
                
                # LLM으로 게시일자 추출
                publication_date = extract_publication_date_with_llm(title, content, url)
                
                results.append({
                    'title': title,
                    'url': url,
                    'content': content,
                    'publication_date': publication_date
                })
            return results
    except Exception as e:
        print(f"   🔴 DuckDuckGo 검색 오류: {e}")
        return []

def execute_multi_query_search(company_name: str, queries: List[str]) -> tuple[str, List[dict], Dict[str, str]]:
    """주어진 쿼리 목록으로 DuckDuckGo 검색을 수행 - 게시일자 정보 포함"""
    print(f"\n>> 🔍 총 {len(queries)}개의 검색 쿼리를 실행합니다...")
    all_results = []
    url_dates = {}  # URL별 게시일자 매핑
    
    # ## 개선점: 쿼리에서 회사 이름이 중복되지 않도록 처리
    unique_queries = list(dict.fromkeys(queries))
    
    for query in unique_queries:
        print(f"   - 검색 중: {query}")
        try:
            duckduckgo_results = execute_search_duckduckgo(query, max_results=3)
            if duckduckgo_results:
                all_results.extend(duckduckgo_results)
                # URL별 게시일자 정보 수집
                for result in duckduckgo_results:
                    url = result.get('url', '')
                    publication_date = result.get('publication_date', 'unknown')
                    if url and publication_date != 'unknown':
                        url_dates[url] = publication_date
                        print(f"     📅 {url[:50]}... → {publication_date}")
                print(f"     ✅ DuckDuckGo에서 {len(duckduckgo_results)}개 결과 수집")
            else:
                print(f"     🔴 검색 결과 없음")
        except Exception as e:
            print(f"   🔴 DuckDuckGo 검색 오류 ({query}): {e}")
            continue
    
    unique_results = {res['url']: res for res in all_results}.values()
    
    search_content = "\n\n".join(
        [f"Title: {res.get('title', '')}\nURL: {res.get('url', '')}\nPublication Date: {res.get('publication_date', 'unknown')}\nContent: {res.get('content', '')}" 
         for res in unique_results]
    )
    return search_content, list(unique_results), url_dates

def data_collector_node(state: AgentState) -> dict:
    """LLM 기반 스마트 데이터 수집 노드 - 회사 특성에 맞춤화된 효율적 검색"""
    print("\n>> 🧠 스마트 데이터 수집기: LLM 기반 맞춤형 검색을 시작합니다...")
    company_name = state.get("company_name", "")
    
    # 0단계: 기본 정보로 회사 특성 및 정확한 영문명 파악
    print(f"   📡 0단계: '{company_name}' 기본 특성 및 정확한 영문명 파악 중...")
    initial_discovery_queries = [
        f'"{company_name}" 회사 OR company OR 기업',
        f'"{company_name}" 사업분야 OR business OR 서비스',
        f'"{company_name}" 공식 홈페이지 OR website OR 영문명',
        f'"{company_name}" 영문 회사명 OR english name OR official name'
    ]
    initial_discovery_data, initial_discovery_results, initial_discovery_url_dates = execute_multi_query_search(company_name, initial_discovery_queries)
    
    # 0.5단계: 정확한 영문명 확인
    print(f"   🔍 0.5단계: 정확한 영문 회사명 확인 중...")
    official_names = get_official_company_name(company_name, initial_discovery_data)
    
    if official_names.get('official_english_name'):
        print(f"   ✅ 공식 영문명 확인: {official_names['official_english_name']} (신뢰도: {official_names.get('confidence', 'unknown')})")
    else:
        print(f"   ⚠️  정확한 영문명을 찾지 못함, 한글명 위주로 검색 진행")
    
    # LLM이 회사 특성 분석
    company_profile = analyze_company_with_llm(initial_discovery_data, company_name)
    
    # 1단계: 회사 특성에 맞춤화된 스마트 쿼리 생성 (정확한 영문명 활용)
    print(f"   🎯 1단계: 정확한 영문명을 활용한 맞춤형 검색 쿼리 생성 중...")
    targeted_analysis_queries = generate_smart_queries_with_llm(company_name, company_profile, official_names)
    
    # 실제 검색 실행
    detailed_research_data, detailed_research_results, detailed_research_url_dates = execute_multi_query_search(company_name, targeted_analysis_queries)
    
    # 1.5단계: 검색 결과 관련성 검증 및 필터링
    print(f"   🔍 1.5단계: 검색 결과 관련성 검증 및 최신성 평가 중...")
    verified_results = []
    verification_scores = []
    
    for result in detailed_research_results:
        verification = verify_search_result_relevance(result, company_name, company_profile)
        if verification.get('is_relevant', True) and verification.get('final_score', 0.5) >= 0.3:
            result['verification'] = verification
            verified_results.append(result)
            verification_scores.append(verification.get('final_score', 0.5))
            print(f"     ✅ {result.get('title', '')[:50]}... (점수: {verification.get('final_score', 0.5):.2f})")
        else:
            print(f"     ❌ 필터됨: {result.get('title', '')[:50]}... (점수: {verification.get('final_score', 0.5):.2f})")
    
    print(f"   📊 검증 결과: {len(verified_results)}/{len(detailed_research_results)}개 결과가 관련성 기준 통과")
    
    # 2단계: 키워드 추출 및 정교화된 재검색
    print(f"   🔧 2단계: 키워드 추출 및 정교화된 재검색 시작...")
    if verified_results:
        keywords_info = extract_keywords_from_search_results(verified_results, company_name)
        refined_queries = generate_refined_queries(company_name, keywords_info, company_profile)
        
        if refined_queries:
            print(f"   🎯 정교화된 쿼리 {len(refined_queries)}개로 재검색 실행...")
            refined_search_data, refined_search_results, refined_url_dates = execute_multi_query_search(company_name, refined_queries)
            
            # 재검색 결과도 검증
            additional_verified_results = []
            for result in refined_search_results:
                verification = verify_search_result_relevance(result, company_name, company_profile)
                if verification.get('is_relevant', True) and verification.get('final_score', 0.5) >= 0.4:
                    result['verification'] = verification
                    additional_verified_results.append(result)
            
            print(f"   📊 재검색 검증: {len(additional_verified_results)}/{len(refined_search_results)}개 결과 통과")
            
            # 모든 검증된 결과 통합
            all_verified_results = verified_results + additional_verified_results
            all_refined_url_dates = {**detailed_research_url_dates, **refined_url_dates}
        else:
            print(f"   ⚠️ 정교화 쿼리 생성 실패, 기본 결과 사용")
            all_verified_results = verified_results
            all_refined_url_dates = detailed_research_url_dates
            refined_search_data = ""
    else:
        print(f"   ⚠️ 검증된 결과 없음, 기본 결과 사용")
        all_verified_results = detailed_research_results
        all_refined_url_dates = detailed_research_url_dates
        refined_search_data = ""
    
    # 전체 데이터 통합 (검증된 결과만 사용)
    verified_search_content = "\n\n".join([
        f"Title: {res.get('title', '')}\n"
        f"URL: {res.get('url', '')}\n"
        f"Publication Date: {res.get('publication_date', 'unknown')}\n"
        f"Relevance Score: {res.get('verification', {}).get('final_score', 0.5):.2f}\n"
        f"Content: {res.get('content', '')}"
        for res in all_verified_results
    ])
    
    combined_search_content = initial_discovery_data + "\n\n=== 검증된 상세 정보 ===\n" + verified_search_content
    if refined_search_data:
        combined_search_content += "\n\n=== 정교화 검색 결과 ===\n" + refined_search_data
        
    combined_search_results = initial_discovery_results + all_verified_results
    
    # 3단계: 최종 데이터 품질 검증 및 필터링
    print(f"   🔍 3단계: 최종 데이터 품질 검증 및 저품질 데이터 제거...")
    validation_result = validate_collected_data(all_verified_results, company_name, company_profile)
    
    # 품질이 낮은 데이터 필터링
    final_filtered_results = filter_low_quality_data(all_verified_results, validation_result, min_quality_threshold=0.35)
    
    # 최종 검증된 결과로 업데이트
    if final_filtered_results:
        combined_search_results = initial_discovery_results + final_filtered_results
        # 최종 검증된 내용만으로 검색 콘텐츠 재구성
        final_search_content = "\n\n".join([
            f"Title: {res.get('title', '')}\n"
            f"URL: {res.get('url', '')}\n"
            f"Publication Date: {res.get('publication_date', 'unknown')}\n"
            f"Relevance Score: {res.get('verification', {}).get('final_score', 0.5):.2f}\n"
            f"Content: {res.get('content', '')}"
            for res in final_filtered_results
        ])
        combined_search_content = initial_discovery_data + "\n\n=== 최종 검증된 정보 ===\n" + final_search_content
    else:
        print(f"   ⚠️ 모든 검증된 결과가 필터링됨, 기본 결과 사용")
    
    # URL별 게시일자 정보 통합
    all_url_dates = {**initial_discovery_url_dates, **all_refined_url_dates}
    
    current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    source_urls = [res.get('url', '') for res in combined_search_results if res.get('url')]
    total_queries = len(initial_discovery_queries) + len(targeted_analysis_queries)
    
    # 게시일자 통계 계산
    dated_sources = len([url for url in source_urls if url in all_url_dates])
    
    print(f"   ✅ 총 {total_queries}개 쿼리로 {len(source_urls)}개 소스에서 데이터 수집 완료")
    print(f"   📅 게시일자 확인: {dated_sources}/{len(source_urls)}개 소스")
    
    # 검증 통계 계산
    verification_stats = {
        "total_searched": len(initial_discovery_results) + len(detailed_research_results),
        "verified_results": len(verified_results) if 'verified_results' in locals() else 0,
        "refined_results": len(additional_verified_results) if 'additional_verified_results' in locals() else 0,
        "final_filtered": len(final_filtered_results) if 'final_filtered_results' in locals() else 0
    }

    data_source = { 
        "source_type": "Enhanced Smart Data Collection with Verification (DuckDuckGo)", 
        "urls": source_urls, 
        "collection_time": current_time, 
        "reliability": "Very High (AI-verified, recency-weighted, quality-filtered)",
        "company_profile": company_profile,
        "query_breakdown": {
            "initial_discovery": len(initial_discovery_queries),
            "targeted_analysis": len(targeted_analysis_queries),
            "refined_queries": len(refined_queries) if 'refined_queries' in locals() else 0,
            "total_queries": total_queries
        },
        "verification_stats": verification_stats,
        "data_quality": validation_result if 'validation_result' in locals() else {},
        "url_dates": all_url_dates
    }
        
    return {
        "search_content": combined_search_content, 
        "data_sources": [data_source], 
        "collection_iteration": 1,
        "official_names": official_names  # 정확한 영문명 정보 저장
    }


# --- 전문가 분석가 노드 ---

def industry_analyst_node(state: AgentState) -> dict:
    iteration = state.get("collection_iteration", 1)
    print(f"\n>> 💡 산업 분석가 (반복: {iteration})")
    company_name = state.get("company_name", "")
    search_content = state.get("search_content", "")
    
    ## 개선점 1: 불필요한 재검색 로직 완전 삭제. 항상 최신 search_content를 사용.
    if not search_content.strip():
        print("   - 산업 분석 정보 부족, 다음 단계로 넘어갑니다.")
        return {}

    ## 개선점 2: 기존 분석 결과가 있으면, 업데이트하도록 프롬프트 수정
    previous_report_json = "null"
    if state.get("industry_report"):
        previous_report_json = json.dumps(state.get("industry_report"), ensure_ascii=False)
        print("   - 기존 산업 보고서를 기반으로 분석을 업데이트합니다.")

    llm = get_llm("light", temperature=0.2)
    prompt = f"""You are a senior business intelligence analyst. Your task is to analyze the provided search results about {company_name} and create or update a business intelligence report.
Your response must be a single, valid JSON object.

**Previous Report (Update this if not null):**
{previous_report_json}

**Search Results (Use this to create or update the report):**
{search_content}

Based on all available information, provide a concise analysis in the following JSON format. If updating, focus on filling in missing or incomplete fields. All text must be in Korean.
{{
    "industry_classification": "회사가 속한 구체적인 산업 분야 (예: 클라우드 기반 B2B SaaS, AI 반도체)",
    "core_products_services": ["회사의 핵심 제품 또는 서비스 목록"],
    "business_model": "회사의 주요 수익 모델. 어떻게 돈을 버는지 명확히 설명. (예: SaaS 구독료(월/년), 솔루션 구축 프로젝트 비용, 사용량 기반 과금, 광고 수익 등)",
    "key_terminology": [
        {{"term": "이 비즈니스를 이해하는데 필요한 첫 번째 핵심 용어", "definition": "해당 용어에 대한 초심자도 이해할 수 있는 쉬운 설명"}},
        {{"term": "두 번째 핵심 용어", "definition": "해당 용어에 대한 설명. (예: MRR - 월간 반복 매출로, SaaS 비즈니스의 안정성을 보여주는 핵심 지표)"}}
    ],
    "competitive_landscape": "주요 경쟁사와 비교했을 때 {company_name}의 시장 내 위치 및 차별점",
    "recent_strategic_moves": "금년도에 있었던 주요 파트너십, 신제품 출시, M&A 등 전략적 움직임 요약",
    "summary": "위 정보들을 종합하여 현재 비즈니스 상황에 대한 1-2 문장 요약"
}}"""
    try:
        # OpenAI의 경우만 response_format 사용
        if os.getenv('LLM_PROVIDER', 'openai').lower() == 'openai':
            llm_with_json_mode = llm.bind(response_format={"type": "json_object"})
        else:
            llm_with_json_mode = llm
        response = llm_with_json_mode.invoke(prompt)
        
        # JSON 추출 시도 (더 강화된 처리)
        response_text = response.content.strip()
        
        # JSON이 markdown 코드블록으로 감싸져 있는 경우 처리
        if response_text.startswith('```json'):
            response_text = response_text.split('```json')[1].split('```')[0].strip()
        elif response_text.startswith('```'):
            response_text = response_text.split('```')[1].split('```')[0].strip()
        
        # 중괄호로 둘러싸인 JSON 부분만 추출
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}') + 1
        if start_idx != -1 and end_idx != 0:
            json_text = response_text[start_idx:end_idx]
        else:
            json_text = response_text
            
        # JSON 유효성 검사 및 파싱
        try:
            report = json.loads(json_text)
        except json.JSONDecodeError as json_err:
            print(f"   ⚠️ 산업 분석 JSON 파싱 실패: {json_err}")
            print(f"   📝 파싱 시도한 텍스트: {json_text[:100]}...")
            raise json_err
            
        judgment = f"[산업 분석가 판단 #{iteration}]: '{report.get('industry_classification', 'N/A')}' 분야의 비즈니스 모델 분석 완료."
        return {"industry_report": report, "intermediate_steps": [judgment]}
    except Exception as e:
        print(f"   🔴 산업 분석 오류: {str(e)}")
        try:
            print(f"   📝 원본 응답 (전체): {response.content}")
            print(f"   📝 응답 타입: {type(response.content)}")
            print(f"   📝 응답 길이: {len(response.content) if response.content else 0}")
        except NameError:
            print("   📝 응답 받기 전에 오류 발생 (연결 실패 등)")
        return {"intermediate_steps": [f"[산업 분석가 오류 #{iteration}]: 데이터 분석 실패."]}

def financial_analyst_node(state: AgentState) -> dict:
    iteration = state.get("collection_iteration", 1)
    print(f">> 💰 재무 분석가 (반복: {iteration})")
    search_content = state.get("search_content", "")
    
    ## 개선점: 불필요한 재검색 로직 제거 및 기존 보고서 업데이트 로직 적용
    if not search_content.strip():
        print("   - 재무 분석 정보 부족, 다음 단계로 넘어갑니다.")
        return {}
    
    previous_report_json = "null"
    if state.get("financial_report"):
        previous_report_json = json.dumps(state.get("financial_report"), ensure_ascii=False)
        print("   - 기존 재무 보고서를 기반으로 분석을 업데이트합니다.")

    llm = get_llm("light", temperature=0.3)
    prompt = f"""You are a financial analyst focused on corporate health. From the search results for {state.get('company_name')}, extract or update critical financial signals.
Your response must be a single, valid JSON object.

**Previous Report (Update this if not null):**
{previous_report_json}

**Search Results (Use this to create or update the report):**
{search_content}

Respond in the following JSON format. All text should be in Korean. If updating, focus on filling '정보 없음' or empty fields.
{{
    "financial_health_summary": "최근 재무 상태에 대한 정성적 평가 (예: '안정적 성장세', '신규 투자 유치를 통한 확장 국면', '수익성 개선에 집중')",
    "revenue_signal": "매출 관련 최신 동향이나 발표 내용. 구체적 수치가 없으면 관련 동향을 서술.",
    "investment_signal": "최근 투자 유치, M&A, 또는 주요 투자 활동. 없다면 '정보 없음'으로 표기.",
    "major_investors": ["언급된 주요 투자사나 주주 목록. 없다면 빈 배열([])로 표기."]
}}"""
    try:
        # OpenAI의 경우만 response_format 사용
        if os.getenv('LLM_PROVIDER', 'openai').lower() == 'openai':
            llm_with_json_mode = llm.bind(response_format={"type": "json_object"})
        else:
            llm_with_json_mode = llm
        response = llm_with_json_mode.invoke(prompt)
        
        # JSON 추출 시도 (더 강화된 처리)
        response_text = response.content.strip()
        
        # JSON이 markdown 코드블록으로 감싸져 있는 경우 처리
        if response_text.startswith('```json'):
            response_text = response_text.split('```json')[1].split('```')[0].strip()
        elif response_text.startswith('```'):
            response_text = response_text.split('```')[1].split('```')[0].strip()
        
        # 중괄호로 둘러싸인 JSON 부분만 추출
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}') + 1
        if start_idx != -1 and end_idx != 0:
            json_text = response_text[start_idx:end_idx]
        else:
            json_text = response_text
            
        # JSON 유효성 검사 및 파싱
        try:
            report = json.loads(json_text)
        except json.JSONDecodeError as json_err:
            print(f"   ⚠️ 재무 분석 JSON 파싱 실패: {json_err}")
            print(f"   📝 파싱 시도한 텍스트: {json_text[:100]}...")
            raise json_err
            
        judgment = f"[재무 분석가 판단 #{iteration}]: 재무 건전성 요약 - '{report.get('financial_health_summary', '분석 완료')}'"
        return {"financial_report": report, "intermediate_steps": [judgment]}
    except Exception as e:
        print(f"   🔴 재무 분석 오류: {str(e)}")
        try:
            print(f"   📝 원본 응답 (전체): {response.content}")
            print(f"   📝 응답 타입: {type(response.content)}")
            print(f"   📝 응답 길이: {len(response.content) if response.content else 0}")
        except NameError:
            print("   📝 응답 받기 전에 오류 발생 (연결 실패 등)")
        return {"intermediate_steps": [f"[재무 분석가 오류 #{iteration}]: 데이터 분석 실패."]}

def hr_analyst_node(state: AgentState) -> dict:
    iteration = state.get("collection_iteration", 1)
    print(f">> 👥 HR 분석가 (반복: {iteration})")
    search_content = state.get("search_content", "")
    
    ## 개선점: 불필요한 재검색 로직 제거 및 기존 보고서 업데이트 로직 적용
    if not search_content.strip():
        print("   - HR 분석 정보 부족, 다음 단계로 넘어갑니다.")
        return {}
        
    previous_report_json = "null"
    if state.get("hr_report"):
        previous_report_json = json.dumps(state.get("hr_report"), ensure_ascii=False)
        print("   - 기존 HR 보고서를 기반으로 분석을 업데이트합니다.")

    llm = get_llm("light", temperature=0.3)
    prompt = f"""You are an HR and organizational strategy analyst. Your goal is to understand {state.get('company_name')}'s business expansion and strategic direction by analyzing hiring patterns.
Your response must be a single, valid JSON object.

**Previous Report (Update this if not null):**
{previous_report_json}

**Search Results (from job portals, news, etc.):**
{search_content}

Analyze all information to extract or update insights in the JSON format below. All text must be in Korean.
{{
    "organization_size": "직원 수 또는 회사 규모에 대한 정보 (예: '500명 이상', '전년 대비 20% 증가'). 없다면 '정보 없음'",
    "key_hiring_areas": ["최근 집중적으로 채용하는 분야나 직무 (예: 'AI/ML 엔지니어', 'B2B 세일즈 전문가')."],
    "leadership_focus": "CEO나 주요 경영진이 최근 강조하는 비즈니스 전략이나 성장 방향 관련 메시지.",
    "organizational_change_signal": "최근 조직 개편, 주요 임원 영입, 사업부 신설 등 비즈니스 확장을 나타내는 변화의 신호.",
    "recruitment_trends": "최근 채용 규모 변화, 신규 사업 관련 채용 증가 등 비즈니스 성장을 나타내는 채용 트렌드 요약."
}}"""
    try:
        # OpenAI의 경우만 response_format 사용
        if os.getenv('LLM_PROVIDER', 'openai').lower() == 'openai':
            llm_with_json_mode = llm.bind(response_format={"type": "json_object"})
        else:
            llm_with_json_mode = llm
        response = llm_with_json_mode.invoke(prompt)
        
        # JSON 추출 시도 (더 강화된 처리)
        response_text = response.content.strip()
        
        # JSON이 markdown 코드블록으로 감싸져 있는 경우 처리
        if response_text.startswith('```json'):
            response_text = response_text.split('```json')[1].split('```')[0].strip()
        elif response_text.startswith('```'):
            response_text = response_text.split('```')[1].split('```')[0].strip()
        
        # 중괄호로 둘러싸인 JSON 부분만 추출
        start_idx = response_text.find('{')
        end_idx = response_text.rfind('}') + 1
        if start_idx != -1 and end_idx != 0:
            json_text = response_text[start_idx:end_idx]
        else:
            json_text = response_text
            
        # JSON 유효성 검사 및 파싱
        try:
            report = json.loads(json_text)
        except json.JSONDecodeError as json_err:
            print(f"   ⚠️ HR 분석 JSON 파싱 실패: {json_err}")
            print(f"   📝 파싱 시도한 텍스트: {json_text[:100]}...")
            raise json_err
            
        judgment = f"[HR 분석가 판단 #{iteration}]: 비즈니스 성장 중심 조직 분석 완료. 핵심 채용 분야: '{', '.join(report.get('key_hiring_areas', ['N/A']))}'"
        return {"hr_report": report, "intermediate_steps": [judgment]}
    except Exception as e:
        print(f"   🔴 HR 분석 오류: {str(e)}")
        try:
            print(f"   📝 원본 응답 (전체): {response.content}")
            print(f"   📝 응답 타입: {type(response.content)}")
            print(f"   📝 응답 길이: {len(response.content) if response.content else 0}")
        except NameError:
            print("   📝 응답 받기 전에 오류 발생 (연결 실패 등)")
        return {"intermediate_steps": [f"[HR 분석가 오류 #{iteration}]: 데이터 분석 실패."]}

# sales_strategist_node, supervisor_node 등 나머지 코드는 기존 로직이 훌륭하여 그대로 사용합니다.
# (기존과 동일)
def strategy_analyst_node(state: AgentState) -> dict:
    print(">> 🎯 전략 분석가: 모든 데이터 종합 및 전략 수립 중...")
    company_name = state.get("company_name", "")
    context = f"""
[Industry Report]: {json.dumps(state.get('industry_report', {}), ensure_ascii=False)}
[Financial Report]: {json.dumps(state.get('financial_report', {}), ensure_ascii=False)}
[HR Report]: {json.dumps(state.get('hr_report', {}), ensure_ascii=False)}
"""
    llm = get_llm("light", temperature=0.7)
    prompt = f"""
You are an elite B2B sales strategist, like a 'Chief of Staff' for a top sales engineer preparing for a critical meeting with {company_name}.
Based on the intelligence reports below, generate a highly actionable strategic briefing in Korean. Your goal is to arm the sales engineer with insights that lead to a meaningful conversation.

**Intelligence Reports:**
{context}

**STRATEGIC BRIEFING DOCUMENT (Generate in Korean):**

- **[Executive Summary]**: What is the single most important thing we need to know about {company_name} right now in one sentence?

- **[Company's Current Story]**: Synthesize all reports into a coherent narrative. What is the story of their recent journey? (e.g., "After securing Series B funding, they are aggressively expanding their AI engineering team to tackle the enterprise market, but seem to be facing scalability challenges.")

- **[Hypothesized Pain Points & Our Solution Angle]**:
  - **Technical Pain**: Based on their hiring and products, what technical challenges might they face? How can our solution be framed as a remedy?
  - **Business Pain**: Based on their financial and market position, what business pressures exist? How does our solution alleviate this pressure?
  - **Strategic Pain**: Based on leadership messages and strategic moves, what long-term goals might be at risk? How do we align with their strategic vision?

- **[Conversation Starters & Questions]**:
  - **Powerful Opening Question**: A single, insightful question that shows we've done our homework. (e.g., "최근 AI 엔지니어링 팀을 빠르게 확장하고 계신 것으로 압니다. 엔터프라이즈 고객을 지원하기 위한 인프라 확장 과정에서 가장 큰 허들은 무엇이었나요?")
  - **For an Engineer**: A technical question to build rapport.
  - **For a Manager**: A business-oriented question about their team's goals.

- **[Critical Information Gaps & Next Steps]**:
  CRITICAL: Based on the criteria below, identify what crucial information is still missing. If all criteria are met, state "추가 조사가 필요 없음.". Otherwise, list the specific information gaps.

  **'결정적 정보(Crucial Information)'의 판단 기준:**
  A piece of information is considered a 'critical gap' if you CANNOT answer one or more of the following questions based on the provided reports.
  1.  **WHO makes decisions?** (기술 구매와 관련된 핵심 의사결정권자나 영향력 있는 팀이 누구인지 파악되는가?)
  2.  **WHAT is their current environment?** (그들의 현재 프로덕션 환경을 구성하는 구체적인 기술 스택(클라우드, DB, 프로그래밍 언어 등)이 무엇인지 유추할 수 있는가?)
  3.  **WHY do they need help?** (그들이 겪고 있을 비즈니스 또는 기술적 Pain Point를 구체적인 사례나 수치로 표현할 수 있는가?)
  4.  **HOW do we connect?** (우리의 솔루션이 그들의 최우선 사업 목표나 KPI와 어떻게 직접적으로 연결되는지 설명할 수 있는가?)

  Example Gaps:
  - '핵심 의사결정권자인 CTO의 이름과 최근 관심사가 파악되지 않음.'
  - '현재 사용 중인 클라우드 서비스(AWS/Azure/GCP)와 데이터베이스 종류를 알 수 없음.'
"""
    try:
        response = llm.invoke(prompt)
        return {"strategic_business_briefing": response.content}
    except Exception as e:
        print(f"   🔴 최종 보고서 생성 오류: {str(e)}")
        return {"strategic_business_briefing": "최종 보고서 생성 중 오류가 발생했습니다."}

def evaluator_node(state: AgentState) -> dict:
    """LLM 기반 스마트 감독관: 데이터 품질 종합 평가 + 지능적 보완 결정"""
    print(">> 🧠 품질 평가자: LLM 기반 데이터 품질 평가 중...")
    company_name = state["company_name"]
    collected_research_data = state.get("search_content", "")
    collection_iteration_count = state.get("collection_iteration", 0)
    max_collection_attempts = 2
    
    # LLM이 전체 데이터 품질을 종합 평가
    quality_analysis = evaluate_data_quality_with_llm(collected_research_data, company_name)
    overall_score = quality_analysis.get("overall_score", 0.5)
    missing_data_areas = quality_analysis.get("missing_areas", [])
    requires_additional_search = quality_analysis.get("needs_more_search", True)
    
    print(f"   📊 전체 데이터 완성도: {overall_score:.2f}/1.0")
    
    # 종료 조건 체크
    if overall_score >= 0.8 or not requires_additional_search or collection_iteration_count > max_collection_attempts:
        if collection_iteration_count > max_collection_attempts:
            reason = f"최대 반복 횟수({max_collection_attempts}) 도달"
        elif overall_score >= 0.8:
            reason = f"데이터 품질 충분 ({overall_score:.2f})"
        else:
            reason = "LLM 판단: 추가 검색 불필요"
            
        print(f"   ✅ 결정: {reason}. 분석을 종료합니다.")
        evaluator_message = f"[품질 평가자]: {reason}으로 분석 완료"
        return {"decision": "end", "intermediate_steps": [evaluator_message]}
    
    # 추가 수집 필요한 경우
    print(f"   🔧 부족한 영역: {', '.join(missing_data_areas)}")
    
    # LLM이 부족한 영역에 특화된 쿼리 생성
    gap_filling_queries = generate_gap_queries_with_llm(company_name, missing_data_areas, collected_research_data)
    
    if not gap_filling_queries:
        print("   ⚠️ 보완 쿼리 생성 실패, 분석 종료")
        return {"decision": "end", "intermediate_steps": ["보완 쿼리 생성 실패로 종료"]}
    
    evaluator_message = f"[품질 평가자]: 데이터 품질 {overall_score:.2f}, 부족 영역({', '.join(missing_data_areas)}) 보완 필요"
    
    return {
        "decision": "continue",
        "data_gaps": missing_data_areas,
        "collection_iteration": collection_iteration_count + 1,
        "targeted_search_queries": gap_filling_queries,
        "quality_analysis": quality_analysis,
        "intermediate_steps": [evaluator_message]
    }

def phase1_analyst_node(state: AgentState) -> dict:
    """Phase 1 전용: 미팅 전 고객 회사 분석 보고서 생성"""
    print(">> 📋 Phase 1 분석가: 미팅 전 고객 분석 보고서 작성 중...")
    company_name = state.get("company_name", "")
    industry_report = state.get("industry_report", {})
    
    # 기존 분석 데이터 활용
    full_context = f"""
**Company Name**: {company_name}
**Industry Analysis**: {json.dumps(industry_report, ensure_ascii=False, indent=2)}
"""
    
    llm = get_llm("default", temperature=0.3)
    phase1_prompt = f"""
당신은 B2B 세일즈 팀을 위한 전문 비즈니스 분석가입니다. 미팅 전 고객 회사에 대한 핵심 정보를 정리해주세요.

{full_context}

**Mission**: {company_name}에 대한 Phase 1 분석 보고서를 JSON 형태로 작성하세요.

다음 형식으로 정확히 출력하세요:

```json
{{
    "industry_keywords": [
        {{"keyword": "키워드명", "explanation": "해당 산업에서 이 키워드가 의미하는 바"}},
        {{"keyword": "키워드명2", "explanation": "설명2"}}
    ],
    "industry_overview": "고객이 속한 산업에 대한 종합적 설명 (시장 규모, 주요 트렌드, 성장성 등)",
    "business_keywords": [
        {{"keyword": "비즈니스 키워드", "explanation": "고객의 비즈니스 모델에서 이 키워드의 의미"}},
        {{"keyword": "키워드2", "explanation": "설명2"}}
    ],
    "business_model": "고객의 핵심 비즈니스 모델에 대한 상세 설명",
    "revenue_structure": "고객이 어떻게 돈을 버는지에 대한 구체적 설명 (수익원, 가격 모델 등)",
    "competitors": [
        {{"name": "경쟁사명", "description": "해당 경쟁사의 특징과 차별점"}},
        {{"name": "경쟁사명2", "description": "설명2"}}
    ]
}}
```

반드시 valid JSON 형태로만 응답하세요.
"""
    
    try:
        response = llm.invoke(phase1_prompt)
        phase1_data = extract_json_from_text(response.content)
        
        if not phase1_data:
            # 기본 구조 생성
            phase1_data = {
                "industry_keywords": [{"keyword": "분석 중", "explanation": "데이터 처리 중입니다"}],
                "industry_overview": "산업 분석 데이터를 처리하고 있습니다.",
                "business_keywords": [{"keyword": "분석 중", "explanation": "비즈니스 모델 분석 중입니다"}],
                "business_model": "비즈니스 모델 분석 중입니다.",
                "revenue_structure": "수익 구조 분석 중입니다.",
                "competitors": [{"name": "분석 중", "description": "경쟁사 분석 중입니다"}]
            }
        
        return {"phase1_report": phase1_data}
        
    except Exception as e:
        print(f"Phase 1 분석 중 오류: {e}")
        return {
            "phase1_report": {
                "industry_keywords": [{"keyword": "오류", "explanation": "분석 중 오류가 발생했습니다"}],
                "industry_overview": "분석 중 오류가 발생했습니다.",
                "business_keywords": [{"keyword": "오류", "explanation": "분석 중 오류가 발생했습니다"}],
                "business_model": "분석 중 오류가 발생했습니다.",
                "revenue_structure": "분석 중 오류가 발생했습니다.",
                "competitors": [{"name": "오류", "description": "분석 중 오류가 발생했습니다"}]
            }
        }

def storyteller_node(state: AgentState) -> dict:
    print(">> 📜 스토리텔러: 최종 종합 보고서 작성 중...")
    company_name = state.get("company_name", "")
    
    analysis_process_log = list(dict.fromkeys(state.get('intermediate_steps', [])))
    
    full_context = f"""
**Company Name**: {company_name}
**Intelligence**:
[Industry]: {json.dumps(state.get('industry_report', {}), ensure_ascii=False, indent=2)}
[Finance]: {json.dumps(state.get('financial_report', {}), ensure_ascii=False, indent=2)}
[HR]: {json.dumps(state.get('hr_report', {}), ensure_ascii=False, indent=2)}
[Strategic Briefing]: {state.get('strategic_business_briefing', '')}
**Analysis Process**:
{chr(10).join(analysis_process_log)}
"""
    llm = get_llm("light", temperature=0.6)
    narrative_prompt = f"""
You are a world-class business analyst and storyteller. Synthesize all the provided intelligence into a single, coherent narrative report in Korean. Your audience is a sales team that needs to quickly understand the customer's context.

{full_context}

**Mission**: Create a comprehensive and narrative business intelligence report for {company_name}.

**Report Structure (in Korean)**:
# {company_name} 종합 비즈니스 인텔리전스 보고서
## 📊 Executive Summary
- 이 회사를 한 문장으로 정의한다면?
- 우리가 반드시 알아야 할 핵심 동향 3가지.

## 💰 비즈니스 모델 및 핵심 용어
- **수익 구조**: 이 회사는 구체적으로 어떻게 돈을 버는가?
- **핵심 개념**: 이 비즈니스를 이해하기 위해 알아야 할 용어는 무엇인가?

## 🎯 현재 상황 진단 (스토리로 연결)
- 최근 어떤 과정을 거쳐 현재에 이르렀는가? (자금, 인력, 기술적 변화를 엮어서 설명)
- 현재 가장 집중하고 있는 비즈니스 목표는 무엇으로 보이는가?

## 🔮 미래 시나리오 분석
- 현재의 전략이 성공했을 때의 모습 (Best Case)
- 우리가 해결해주지 못했을 때 발생할 수 있는 잠재적 리스크 (Worst Case)

## 💼 세일즈 전략 통합 분석
- 어떤 Pain Point를 가진 어떤 담당자를 만나야 하는가? (Key Persona & Pain Point)
- 미팅에서 어떤 질문으로 대화를 시작해야 하는가?

## 🚀 Action Plan
- **단기 (미팅 전)**: 반드시 숙지해야 할 정보와 미팅 목표 설정.
- **중기 (미팅 후)**: 어떤 Follow-up 자료와 제안이 효과적일까?
- **장기 (관계 형성)**: 이 고객과 장기적인 파트너가 되기 위한 전략은?
"""
    try:
        response = llm.invoke(narrative_prompt)
        
        data_sources = state.get("data_sources", [])
        source_attribution_section = "\n\n" + "="*60 + "\n"
        source_attribution_section += "📋 데이터 출처 및 검증 정보\n"
        source_attribution_section += "="*60 + "\n"
        if data_sources:
            unique_urls = set()
            all_url_dates = {}
            
            # 모든 데이터 소스에서 URL과 게시일자 정보 수집
            for source in data_sources:
                for url in source.get('urls', []):
                    if url:
                        unique_urls.add(url)
                
                # 게시일자 정보 통합
                source_url_dates = source.get('url_dates', {})
                all_url_dates.update(source_url_dates)
            
            # 게시일자별로 정렬
            dated_urls = []
            undated_urls = []
            
            for url in unique_urls:
                if url in all_url_dates and all_url_dates[url] != 'unknown':
                    dated_urls.append((url, all_url_dates[url]))
                else:
                    undated_urls.append(url)
            
            # 날짜순으로 정렬 (최신순)
            try:
                dated_urls.sort(key=lambda x: x[1], reverse=True)
            except:
                pass  # 날짜 형식이 일관되지 않을 수 있음
            
            source_attribution_section += f"총 {len(unique_urls)}개의 고유한 정보 출처를 기반으로 작성되었습니다.\n"
            source_attribution_section += f"게시일자 확인된 소스: {len(dated_urls)}개, 미확인: {len(undated_urls)}개\n\n"
            
            # 게시일자가 있는 소스 먼저 표시
            source_attribution_section += "📅 게시일자 확인된 소스:\n"
            for i, (url, date) in enumerate(dated_urls[:8], 1):  # 최대 8개
                source_attribution_section += f"   {i}. [{date}] {url}\n"
            
            # 게시일자 미확인 소스
            if undated_urls:
                source_attribution_section += "\n📄 게시일자 미확인 소스:\n"
                for i, url in enumerate(undated_urls[:5], 1):  # 최대 5개
                    source_attribution_section += f"   {i}. {url}\n"
        
        comprehensive_business_report = response.content + source_attribution_section
        return {"narrative_report": comprehensive_business_report}
    except Exception as e:
        print(f"   🔴 서사 보고서 작성 오류: {str(e)}")
        return {"narrative_report": "종합 보고서 작성 중 오류가 발생했습니다."}


# --- 워크플로우 개선을 위한 보조 함수들 ---
# (기존과 동일)
def evaluate_industry_analysis(industry_report: dict) -> float:
    """산업 분석 완성도 평가 (0.0-1.0)"""
    if not industry_report: return 0.0
    score = 0.0
    total = 6
    if industry_report.get("industry_classification") and len(industry_report["industry_classification"]) > 5: score += 1.0
    if industry_report.get("core_products_services"): score += 1.0
    if industry_report.get("business_model") and len(industry_report["business_model"]) > 10: score += 1.0
    if industry_report.get("competitive_landscape") and len(industry_report["competitive_landscape"]) > 10: score += 1.0
    if industry_report.get("recent_strategic_moves") and len(industry_report["recent_strategic_moves"]) > 10: score += 1.0
    if industry_report.get("summary") and len(industry_report["summary"]) > 10: score += 1.0
    return score / total

def evaluate_financial_analysis(financial_report: dict) -> float:
    """재무 분석 완성도 평가 (0.0-1.0)"""
    if not financial_report: return 0.0
    score = 0.0
    total = 4
    if financial_report.get("financial_health_summary") and len(financial_report["financial_health_summary"]) > 10: score += 1.0
    if financial_report.get("revenue_signal") and "정보 없음" not in financial_report["revenue_signal"]: score += 1.0
    if financial_report.get("investment_signal") and "정보 없음" not in financial_report["investment_signal"]: score += 1.0
    if financial_report.get("major_investors"): score += 1.0
    return score / total

def evaluate_hr_analysis(hr_report: dict) -> float:
    """HR 분석 완성도 평가 (0.0-1.0)"""
    if not hr_report: return 0.0
    score = 0.0
    total = 4
    if hr_report.get("organization_size") and "정보 없음" not in str(hr_report["organization_size"]): score += 1.0
    if hr_report.get("key_hiring_areas"): score += 1.0
    if hr_report.get("leadership_focus") and len(hr_report["leadership_focus"]) > 10: score += 1.0
    if hr_report.get("organizational_change_signal") and len(hr_report["organizational_change_signal"]) > 10: score += 1.0
    return score / total

def identify_industry_gaps(industry_report: dict) -> List[str]:
    """부족한 산업 정보 식별"""
    gaps = []
    if not industry_report.get("competitive_landscape") or len(industry_report.get("competitive_landscape", "")) < 20:
        gaps.append("industry_competitors")
    if not industry_report.get("business_model") or len(industry_report.get("business_model", "")) < 20:
        gaps.append("business_model")
    return gaps

def identify_financial_gaps(financial_report: dict) -> List[str]:
    """부족한 재무 정보 식별"""
    gaps = []
    if "정보 없음" in financial_report.get("revenue_signal", "정보 없음"):
        gaps.append("revenue_trends")
    if "정보 없음" in financial_report.get("investment_signal", "정보 없음"):
        gaps.append("recent_funding")
    if not financial_report.get("major_investors"):
        gaps.append("investor_information")
    return gaps

def identify_hr_gaps(hr_report: dict) -> List[str]:
    """부족한 HR 정보 식별"""
    gaps = []
    if "정보 없음" in str(hr_report.get("organization_size", "정보 없음")):
        gaps.append("company_size")
    if not hr_report.get("key_hiring_areas"):
        gaps.append("hiring_trends")
    return gaps

def generate_targeted_queries(company_name: str, data_gaps: List[str]) -> List[str]:
    """데이터 갭에 따른 특화 검색 쿼리 생성"""
    queries = []
    # 최신 5개년 동적 계산
    current_year = datetime.datetime.now().year
    recent_years = list(range(current_year, current_year - 5, -1))
    years_str = " ".join(map(str, recent_years))  # 최신 5개년 모두
    
    gap_map = {
        "industry_competitors": [f'"{company_name}" competitors analysis', f'"{company_name}" market share'],
        "business_model": [f'"{company_name}" business model OR revenue model', f'"{company_name}" pricing'],
        "revenue_trends": [f'"{company_name}" revenue OR earnings {years_str}'],
        "recent_funding": [f'"{company_name}" funding OR investment OR Series'],
        "investor_information": [f'"{company_name}" investors OR shareholders'],
        "company_size": [f'"{company_name}" employees OR headcount'],
        "hiring_trends": [f'"{company_name}" hiring OR careers OR job openings'],
    }
    for gap in data_gaps:
        queries.extend(gap_map.get(gap, []))
    return list(set(queries))[:8] # 중복 제거 후 최대 8개

def targeted_data_collector(state: AgentState):
    """LLM 기반 스마트 보완 수집 노드 - 부족한 영역만 정확히 타겟팅 (정확한 영문명 활용)"""
    company_name = state["company_name"]
    official_names = state.get("official_names", {})
    missing_data_areas = state.get("data_gaps", [])
    gap_filling_queries = state.get("targeted_search_queries", [])
    
    print(f">> 🔧 스마트 보완 수집기: LLM 식별 부족 영역({', '.join(missing_data_areas)}) 보완 중...")
    
    if not gap_filling_queries:
        print("   ⚠️ LLM 생성 보완 쿼리가 없습니다.")
        return {}
    
    # 영문명이 있다면 검색 쿼리에 추가로 활용
    official_name_queries = gap_filling_queries.copy()
    if official_names.get('official_english_name') and official_names.get('confidence') in ['high', 'medium']:
        english_name = official_names['official_english_name']
        print(f"   ✅ 공식 영문명 '{english_name}' 활용하여 검색 보완")
        # 영문명을 활용한 추가 쿼리 생성
        for gap in missing_data_areas[:3]:  # 상위 3개 데이터 갭만
            if gap in ["industry_competitors", "business_model"]:
                official_name_queries.append(f'"{english_name}" industry competitors analysis')
                official_name_queries.append(f'"{english_name}" business model revenue')
            elif gap in ["revenue_trends", "recent_funding"]:
                official_name_queries.append(f'"{english_name}" financial results revenue')
                official_name_queries.append(f'"{english_name}" funding investment news')
    
    additional_content, search_results, gap_url_dates = execute_multi_query_search(company_name, official_name_queries)
    
    source_urls = [res.get('url') for res in search_results if res.get('url')]
    dated_gap_sources = len([url for url in source_urls if url in gap_url_dates])
    
    print(f"   📅 추가 수집 게시일자 확인: {dated_gap_sources}/{len(source_urls)}개 소스")
    
    new_data_source = {
        "source_type": "Smart LLM Gap Filling (DuckDuckGo)",
        "urls": source_urls,
        "collection_time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "reliability": "High (LLM-targeted via DuckDuckGo)",
        "gap_areas": missing_data_areas,
        "query_breakdown": {"llm_gap_queries": len(gap_filling_queries)},
        "url_dates": gap_url_dates
    }
    
    data_collection_summary = f"[LLM 보완 수집기]: {', '.join(missing_data_areas)} 영역 {len(gap_filling_queries)}개 쿼리로 보완 완료"
    
    return {
        "search_content": state.get("search_content", "") + "\n\n--- 추가 수집 정보 ---\n" + additional_content,
        "data_sources": [new_data_source],
        "intermediate_steps": [data_collection_summary]
    }


# --- 그래프 구성 ---
# (기존과 동일)
def build_research_workflow():
    workflow = StateGraph(AgentState)
    
    workflow.add_node("data_collector", data_collector_node)
    workflow.add_node("industry_analyst", industry_analyst_node)
    workflow.add_node("financial_analyst", financial_analyst_node)
    workflow.add_node("hr_analyst", hr_analyst_node)
    workflow.add_node("strategy_analyst", strategy_analyst_node)
    workflow.add_node("evaluator", evaluator_node)
    workflow.add_node("storyteller", storyteller_node)
    workflow.add_node("targeted_collector", targeted_data_collector)

    workflow.set_entry_point("data_collector")
    
    workflow.add_edge("data_collector", "industry_analyst")
    workflow.add_edge("industry_analyst", "financial_analyst")
    workflow.add_edge("financial_analyst", "hr_analyst")
    workflow.add_edge("hr_analyst", "strategy_analyst")
    workflow.add_edge("strategy_analyst", "evaluator")

    def should_continue_collection(state: AgentState) -> str:
        return "targeted_collection" if state.get("decision") == "continue" else "end"

    workflow.add_conditional_edges(
        "evaluator",
        should_continue_collection,
        {"end": "storyteller", "targeted_collection": "targeted_collector"}
    )
    
    def select_next_analyst(state: AgentState) -> str:
        """타겟 수집 후 어느 분석가로 보낼지 결정 (우선순위: 산업 > 재무 > HR)"""
        data_gaps = state.get("data_gaps", [])
        if any(g in ["industry_competitors", "business_model"] for g in data_gaps): return "industry_analyst"
        if any(g in ["revenue_trends", "recent_funding", "investor_information"] for g in data_gaps): return "financial_analyst" 
        if any(g in ["company_size", "hiring_trends"] for g in data_gaps): return "hr_analyst"
        return "strategy_analyst"
    
    workflow.add_conditional_edges(
        "targeted_collector",
        select_next_analyst, 
        {
            "industry_analyst": "industry_analyst",
            "financial_analyst": "financial_analyst", 
            "hr_analyst": "hr_analyst",
            "strategy_analyst": "strategy_analyst"
        }
    )
    
    workflow.add_edge("storyteller", END)
    
    print("✅ 개선된 멀티 에이전트 워크플로우 그래프 구성 완료")
    return workflow.compile()


def compile_agent_graph():
    """메인 모듈에서 호출하는 래퍼 함수"""
    return build_research_workflow()


# --- 실행 코드 ---
if __name__ == "__main__":
    if not os.getenv("OPENAI_API_KEY"):
        print("🔴 .env 파일에 OPENAI_API_KEY를 설정해주세요.")
    else:
        company_to_analyze = input("분석할 회사 이름을 입력하세요: ")
        
        if company_to_analyze:
            app = build_research_workflow()
            
            ## 개선점: iteration_count 제거, collection_iteration은 collector_node에서 초기화
            initial_state = {
                "company_name": company_to_analyze,
                "intermediate_steps": [],
                "data_sources": [],
            }
            
            print("\n" + "="*60)
            print(f"🔍 '{company_to_analyze}'에 대한 멀티 에이전트 분석을 시작합니다...")
            print("="*60)
            
            # stream()을 사용하면 중간 과정을 실시간으로 볼 수 있습니다.
            # final_state = app.invoke(initial_state) # 최종 결과만 확인
            
            final_state = {}
            for event in app.stream(initial_state):
                for key, value in event.items():
                    print(f"--- Event: {key} ---")
                    # print(json.dumps(value, indent=2, ensure_ascii=False))
                    # 마지막 상태를 저장합니다.
                    final_state = value

            print("\n\n" + "="*80)
            print(f"✅ '{company_to_analyze}'에 대한 분석이 완료되었습니다.")
            print("="*80 + "\n")
            
            # analysis_process_log의 중복을 제거하고 출력
            analysis_log = list(dict.fromkeys(final_state.get("intermediate_steps", [])))
            
            print("--- 📝 중간 분석 과정 요약 ---")
            for step in analysis_log:
                print(f"✔️ {step}")
            print("-" * 30)

            if final_state.get("narrative_report"):
                print("\n\n--- 📜 최종 종합 비즈니스 보고서 ---")
                print(final_state["narrative_report"])
            elif final_state.get("strategic_business_briefing"):
                print("\n\n--- 🎯 전략적 비즈니스 브리핑 (요약) ---")
                print(final_state["strategic_business_briefing"])