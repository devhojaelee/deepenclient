# Phase 1 Workflow: 멀티 에이전트 회사 조사 시스템

## 📋 개요

Phase 1은 **멀티 에이전트 시스템**으로 구성되어 미팅 전 잠재고객에 대한 종합적인 연구를 수행합니다. 5개의 전문 에이전트가 협력하여 DuckDuckGo API를 통해 데이터를 수집하고 분석한 후, Phase 2에서 미팅 로그 분석에 추가 컨텍스트로 활용됩니다.

## 🤖 에이전트 구조

### 1. **CustomerInfoCollector** - 회사 정보 확정 에이전트
```python
class CustomerInfoCollector:
    """회사 정보 수집 및 확정을 담당하는 에이전트"""

    # 주요 기능
    - collect_customer_info()          # 5단계 회사 식별 프로세스
    - enhanced_company_identification() # 사전 제공 정보 활용
    - disambiguation_process()         # 동명 회사 구분
```

**5단계 회사 식별 프로세스:**
1. **사용자 요청 분석**: 입력된 회사명과 추가 정보 분석
2. **고유 식별자 탐색**: 웹 검색을 통한 회사 정보 수집
3. **대상 특정 (Disambiguation)**: 동명 회사 구분 및 사용자 확인
4. **타겟 검색 쿼리 생성**: 확정된 정보 기반 정밀 검색
5. **정보 종합 및 보고**: 최종 확정된 회사 정보 반환

### 2. **DataCollector** - 데이터 수집 에이전트
```python
class DataCollector:
    """DuckDuckGo API를 사용한 웹 데이터 수집 에이전트"""

    # 주요 기능
    - collect_company_data()           # 종합적인 회사 데이터 수집
    - targeted_industry_research()     # 부족한 산업 정보 보강
    - targeted_business_research()     # 부족한 비즈니스 정보 보강
```

**수집 데이터 범위:**
- 회사 기본 정보 (설립년도, 본사 위치, 대표자 등)
- 산업 분류 및 시장 포지션
- 비즈니스 모델 및 수익 구조
- 주요 경쟁사 정보
- 최신 뉴스 및 동향

### 3. **IndustryAnalyst** - 산업 분석 전문 에이전트
```python
class IndustryAnalyst:
    """산업 분석 및 키워드 해석 전문 에이전트"""

    # 주요 기능
    - analyze_industry()               # 산업 분석 수행
    - extract_industry_keywords()      # 핵심 키워드 추출
    - explain_industry_context()       # 산업 맥락 설명
```

**분석 결과 구조:**
```json
{
  "industry": "반도체/전자기기 제조업",
  "key_keywords": ["메모리 반도체", "시스템 반도체", "5G"],
  "keyword_explanations": {
    "메모리 반도체": "데이터 저장용 반도체 칩으로...",
    "시스템 반도체": "특정 기능 수행용 반도체..."
  },
  "industry_overview": "글로벌 반도체 산업의 현황과 전망..."
}
```

### 4. **BusinessAnalyst** - 비즈니스 분석 전문 에이전트
```python
class BusinessAnalyst:
    """비즈니스 모델 및 경쟁 분석 전문 에이전트"""

    # 주요 기능
    - analyze_business_model()         # 비즈니스 모델 분석
    - analyze_revenue_streams()        # 수익 구조 분석
    - analyze_competitors()            # 경쟁사 분석
```

**분석 결과 구조:**
```json
{
  "business_model": "수직계열화된 기술 기업",
  "revenue_streams": ["메모리 반도체", "모바일", "디스플레이"],
  "revenue_explanations": {
    "메모리 반도체": "DRAM, NAND 플래시 메모리 제조 판매...",
    "모바일": "스마트폰, 태블릿 등 모바일 기기..."
  },
  "competitors": [
    {
      "name": "TSMC",
      "description": "대만 파운드리 1위 기업",
      "competitive_position": "파운드리 시장 점유율 54%"
    }
  ]
}
```

### 5. **Evaluator** - 데이터 품질 평가 에이전트
```python
class Evaluator:
    """수집된 데이터의 충분성과 품질을 평가하는 에이전트"""

    # 주요 기능
    - evaluate_research_completeness() # 연구 완성도 평가
    - identify_missing_areas()         # 부족한 영역 식별
    - recommend_next_steps()           # 추가 연구 방향 제안
```

**평가 기준:**
- **완성도 점수**: 0.0 ~ 1.0 (필수 정보 수집 비율)
- **품질 지표**: 데이터 신뢰성, 최신성, 관련성
- **부족 영역**: 추가 수집이 필요한 정보 카테고리

## 🔄 워크플로우 구조

### **기본 워크플로우** (LangGraph 기반)

```mermaid
graph TD
    A[사용자 입력] --> B[CustomerInfoCollector]
    B --> C[DataCollector]
    C --> D[IndustryAnalyst]
    C --> E[BusinessAnalyst]
    D --> F[Evaluator]
    E --> F
    F --> G{품질 평가}
    G -->|충분| H[Synthesis]
    G -->|부족| I[IterationControl]
    I --> J[TargetedResearch]
    J --> D
    J --> E
    H --> K[최종 보고서]
```

### **적응형 반복 메커니즘**

시스템은 데이터 품질에 따라 **최대 3회**까지 추가 연구를 수행:

1. **초기 수집**: 기본적인 회사 정보 수집
2. **품질 평가**: Evaluator가 완성도 점수 계산
3. **적응형 보강**: 부족한 영역에 대한 타겟 연구
4. **반복 제어**: 최대 반복 횟수 및 품질 임계값 관리

## 📊 데이터 플로우

### **1단계: 회사 정보 확정**
```python
# 입력 데이터
{
  "company_name": "삼성전자",
  "website": "samsung.com",
  "industry": "반도체",
  "location": "수원"
}

# 확정된 정보
{
  "confirmed_name": "삼성전자",
  "confidence_level": "높음",
  "disambiguation_needed": false,
  "identified_company": {
    "official_name": "삼성전자 주식회사",
    "stock_code": "005930",
    "industry": "반도체/전자기기 제조업",
    "headquarters": "경기도 수원시"
  }
}
```

### **2단계: 웹 데이터 수집**
DuckDuckGo API를 통한 다양한 소스에서 정보 수집:
- **공식 웹사이트**: 회사 소개, 사업 영역
- **뉴스 기사**: 최신 동향, 실적 발표
- **산업 보고서**: 시장 분석, 경쟁 현황
- **투자자 정보**: 재무 상태, 사업 전략

### **3단계: 전문 분석**
각 에이전트가 수집된 데이터를 전문 영역별로 분석:

**IndustryAnalyst 분석:**
- 산업 분류 및 위치 파악
- 핵심 기술 키워드 추출
- 시장 트렌드 및 성장 전망

**BusinessAnalyst 분석:**
- 비즈니스 모델 유형 분류
- 주요 수익원 및 고객 세그먼트
- 경쟁사 벤치마킹

### **4단계: 품질 평가 및 보강**
```python
# 평가 결과
{
  "completeness_score": 0.85,
  "missing_areas": ["competitor_data"],
  "meets_minimum_requirements": true,
  "recommendations": "경쟁사 정보 보강 권장"
}
```

## 🎯 웹 인터페이스 통합

### **프론트엔드 워크플로우**
1. **회사 정보 입력**: 사용자가 알고 있는 회사 정보 입력
2. **실시간 진행 표시**: 각 에이전트의 작업 상태 표시
3. **결과 시각화**: 수집된 정보를 카드 형태로 구조화된 표시
4. **상호작용**: 부족한 정보에 대한 추가 입력 또는 검증 요청

### **API 엔드포인트**
```bash
POST /api/prospect-research
{
  "company_name": "회사명",
  "website": "웹사이트",
  "industry": "업종",
  "location": "위치",
  "stock_code": "종목코드",
  "company_type": "기업형태",
  "ceo": "대표자",
  "additional_info": "추가정보"
}
```

**응답 구조:**
```json
{
  "company_name": "삼성전자",
  "customer_info": { ... },
  "industry_analysis": { ... },
  "business_analysis": { ... },
  "evaluation_result": { ... },
  "research_status": "completed"
}
```

## 🚀 기술적 특징

### **멀티 에이전트 협력**
- **LangGraph**: 복잡한 에이전트 워크플로우 관리
- **상태 공유**: ProspectResearchState를 통한 일관된 데이터 관리
- **에러 복구**: 각 에이전트별 독립적인 에러 핸들링

### **적응형 품질 보장**
- **동적 평가**: 실시간 데이터 품질 측정
- **자동 보강**: 부족한 영역에 대한 추가 연구 자동 트리거
- **반복 제어**: 무한 루프 방지 및 효율성 보장

### **확장 가능한 아키텍처**
- **플러그인 방식**: 새로운 에이전트 추가 용이
- **설정 중앙화**: config.py를 통한 파라미터 관리
- **데이터베이스 연동**: SQLite를 통한 연구 결과 영구 저장

## 📈 성능 및 품질 지표

### **완성도 평가 기준**
- **고객 정보**: 25% (회사명, 산업, 위치 등)
- **산업 분석**: 25% (산업 분류, 키워드, 개요)
- **비즈니스 분석**: 30% (비즈니스 모델, 수익 구조, 경쟁사)
- **웹 데이터**: 25% (수집된 소스의 다양성과 신뢰성)
- **에러 페널티**: -15% (처리 중 발생한 오류)

### **품질 보장 메커니즘**
- **최소 임계값**: 0.7 이상 완성도 요구
- **최대 반복**: 3회까지 자동 보강
- **신뢰도 검증**: 다중 소스 교차 확인
- **실시간 모니터링**: 각 단계별 진행 상황 추적

## 🔗 Phase 2 연동

Phase 1의 연구 결과는 Phase 2 (미팅 분석)에서 다음과 같이 활용됩니다:

1. **사전 컨텍스트**: 고객 회사의 기본 정보 및 산업 배경
2. **질문 개선**: 업종 특성을 반영한 맞춤형 전략 질문
3. **Pain Point 분석**: 산업별 일반적인 기술적 과제와 비교
4. **솔루션 제안**: 경쟁사 사례 및 업계 트렌드 기반 제안

이를 통해 영업팀은 미팅 전 충분한 사전 조사를 바탕으로 더 효과적이고 전문적인 고객 상담을 진행할 수 있습니다.