# DeepenClient 전체 시스템 워크플로우 문서

## 시스템 개요

DeepenClient는 B2B 영업 지능형 AI 플랫폼으로, 3단계 워크플로우를 통해 사전 회사 조사부터 실시간 미팅 분석까지 종합적인 영업 지원을 제공합니다.

## 기술 스택

### 핵심 기술 스택

**백엔드 프레임워크:**
- **Python 3.9+**: 메인 개발 언어
- **FastAPI**: 고성능 웹 API 서버 (포트 8000)
- **Uvicorn**: ASGI 서버
- **SQLite**: 로컬 데이터베이스 (회사 조사 데이터 저장)

**AI/ML 프레임워크:**
- **LangChain**: LLM 통합 프레임워크
- **LangGraph**: 멀티 에이전트 워크플로우 오케스트레이션
- **OpenAI GPT-4o-mini**: 텍스트 분석 및 JSON 응답 생성
- **DuckDuckGo Search API**: 웹 검색 엔진

**프론트엔드:**
- **React 18**: 사용자 인터페이스
- **TypeScript**: 타입 안전성
- **Vite**: 빌드 도구 (포트 3000/5173)
- **Tailwind CSS**: 스타일링
- **shadcn/ui**: UI 컴포넌트 라이브러리
- **React Router**: 라우팅
- **React Hook Form + Zod**: 폼 관리 및 검증

**개발 도구:**
- **Python dotenv**: 환경 변수 관리
- **Prettier**: 코드 포맷팅
- **ESLint**: 코드 품질 검사

### 아키텍처 패턴

- **멀티 에이전트 시스템**: LangGraph를 활용한 에이전트 오케스트레이션
- **상태 관리**: TypedDict 기반 상태 흐름
- **API 우선 설계**: RESTful API를 통한 프론트엔드-백엔드 분리
- **이벤트 기반**: 실시간 진행 상황 업데이트

## Phase 1: 회사 조사 멀티 에이전트 시스템

### 핵심 에이전트 구조

```python
# agents/prospect_research.py
class ProspectResearchOrchestrator:
    # 5개 전문 에이전트로 구성
    - CustomerInfoCollector: 회사 기본 정보 수집 및 검증
    - DataCollector: DuckDuckGo API를 통한 웹 데이터 수집
    - IndustryAnalyst: 산업 분석 및 키워드 추출
    - BusinessAnalyst: 비즈니스 모델 및 경쟁사 분석
    - Evaluator: 데이터 완성도 평가
```

### LangGraph 워크플로우 구조

```mermaid
graph TD
    START([회사명 입력]) --> A[🏢 CustomerInfoCollector]
    A --> B[🔍 DataCollector]
    B --> C[📊 IndustryAnalyst]
    B --> D[💼 BusinessAnalyst]
    C --> E[🔍 Evaluator]
    D --> E
    E --> F[📋 Synthesis]
    F --> G[💾 Database Storage]
    G --> END([조사 완료])

    style A fill:#e8f5e8,stroke:#4caf50
    style B fill:#e3f2fd,stroke:#2196f3
    style C fill:#fff3e0,stroke:#ff9800
    style D fill:#f3e5f5,stroke:#9c27b0
    style E fill:#ffeb3b,stroke:#f57c00
    style F fill:#e8f5e8,stroke:#4caf50
```

### 워크플로우 노드와 엣지

**노드 구성:**
```python
workflow.add_node("customer_info", self.customer_info_collector.collect_customer_info)
workflow.add_node("data_collection", self.data_collector.collect_company_data)
workflow.add_node("industry_analysis", self.industry_analyst.analyze_industry)
workflow.add_node("business_analysis", self.business_analyst.analyze_business_model)
workflow.add_node("evaluation", self.evaluator.evaluate_research_completeness)
workflow.add_node("synthesis", self._synthesize_final_report)
```

**엣지 연결:**
```python
workflow.set_entry_point("customer_info")
workflow.add_edge("customer_info", "data_collection")
workflow.add_edge("data_collection", "industry_analysis")
workflow.add_edge("industry_analysis", "business_analysis")
workflow.add_edge("business_analysis", "evaluation")
workflow.add_edge("evaluation", "synthesis")
workflow.set_finish_point("synthesis")
```

### 상태 관리 구조

```python
class ProspectResearchState(TypedDict):
    company_name: str                    # 회사명
    customer_info: Dict[str, Any]        # 회사 기본 정보
    raw_web_data: Dict[str, List[Dict]]  # 원시 웹 데이터
    processed_web_data: Dict[str, str]   # 처리된 웹 데이터
    industry_analysis: Dict[str, Any]    # 산업 분석 결과
    business_analysis: Dict[str, Any]    # 비즈니스 분석 결과
    evaluation_result: Dict[str, Any]    # 평가 결과
    final_report: Dict[str, Any]         # 최종 보고서
    error_messages: List[str]            # 오류 메시지
    # 추가 워크플로우 필드
    iteration_count: int
    max_iterations: int
    needs_industry_research: bool
    needs_business_research: bool
    additional_research_data: Dict[str, List[Dict[str, Any]]]
```

### 에이전트별 기능

| 에이전트 | 주요 기능 | 입력 | 출력 | 사용 기술 |
|---------|----------|------|------|----------|
| **CustomerInfoCollector** | 회사 정보 수집 및 검증 | 회사명, 사전 입력 정보 | 검증된 회사 정보 | DuckDuckGo API, GPT-4o-mini |
| **DataCollector** | 종합 웹 데이터 수집 | 회사명 | 카테고리별 웹 데이터 | DuckDuckGo API (4개 카테고리) |
| **IndustryAnalyst** | 산업 분석 및 키워드 추출 | 웹 데이터 | 산업 인사이트, 기술 키워드 | GPT-4o-mini, JSON 파싱 |
| **BusinessAnalyst** | 비즈니스 모델 분석 | 웹 데이터 | 수익 모델, 경쟁사 분석 | GPT-4o-mini, JSON 파싱 |
| **Evaluator** | 데이터 완성도 평가 | 모든 분석 결과 | 완성도 점수, 권장사항 | 내장 평가 로직 |

### 웹 데이터 수집 카테고리

```python
# DataCollector의 comprehensive_company_research 메서드
research_categories = {
    'industry_data': [
        f"{company_name} 산업 업종 사업분야",
        f"{company_name} 어떤 업종 회사 사업영역",
        f"{company_name} 시장 분야 분석"
    ],
    'business_model_data': [
        f"{company_name} 비즈니스 모델 수익구조 사업방식",
        f"{company_name} 제품 서비스 사업영역",
        f"{company_name} 가치제안 사업전략"
    ],
    'competitor_data': [
        f"{company_name} 경쟁사 경쟁업체 분석",
        f"{company_name} 경쟁구도 시장점유율",
        f"{company_name} 주요 라이벌 업계 선두기업"
    ],
    'revenue_data': [
        f"{company_name} 수익구조 매출원 돈 벌어들이는 방법",
        f"{company_name} 재무모델 수입원 수익원",
        f"{company_name} 수익화전략 이익구조"
    ]
}
```

## Phase 2: 실시간 미팅 분석 4-에이전트 시스템

### Phase 2 핵심 에이전트 구조

```python
# agents/meeting_intelligence.py
class MeetingIntelligenceSystem:
    # 4개 전문 에이전트로 구성
    - LogProcessor: 미팅 로그 검증 및 정리
    - SummaryOrganizer: 구조화된 미팅 요약 생성
    - ContextualAnalyst: Phase 1 컨텍스트 통합 및 강화 분석
    - QuestionGenerator: 전략적 질문 생성
```

### Phase 2 LangGraph 워크플로우

```mermaid
graph TD
    Start([미팅 시작]) --> Input[👤 미팅 로그 입력]
    Input --> Timer{⏰ 30초 타이머}
    Timer --> LP[🔍 LogProcessor]

    LP --> |검증된 로그| SO[📝 SummaryOrganizer]
    SO --> |구조화된 요약| CA[🎯 ContextualAnalyst]
    CA --> |강화된 분석| QG[❓ QuestionGenerator]
    QG --> |전략적 질문| Display[📊 결과 출력]

    %% Phase 1 통합
    P1[(💾 Phase 1 DB)] --> |연구 컨텍스트| CA

    %% 반복 처리
    Display --> Timer
    Input --> ManualTrigger[⚡ manual 'process']
    ManualTrigger --> LP

    %% 상태 관리
    LP --> State[(🗂️ GlobalState)]
    SO --> State
    CA --> State
    QG --> State

    %% 스타일링
    style LP fill:#e3f2fd,stroke:#2196f3
    style SO fill:#e8f5e8,stroke:#4caf50
    style CA fill:#fff3e0,stroke:#ff9800
    style QG fill:#f3e5f5,stroke:#9c27b0
    style P1 fill:#ffeb3b,stroke:#f57c00
    style State fill:#e0f2f1,stroke:#00695c
```

### Phase 2 워크플로우 노드와 엣지

**노드 구성:**
```python
# create_processing_graph() 함수 내 노드 정의
workflow.add_node("process_logs", LogProcessor.process_meeting_logs_node)
workflow.add_node("create_summary", SummaryOrganizer.create_meeting_summary_node)
workflow.add_node("contextual_analysis", ContextualAnalyst.contextual_analysis_node)
workflow.add_node("generate_questions", QuestionGenerator.generate_strategic_questions_node)
```

**엣지 연결:**
```python
# 선형 파이프라인 구조
workflow.set_entry_point("process_logs")
workflow.add_edge("process_logs", "create_summary")
workflow.add_edge("create_summary", "contextual_analysis")
workflow.add_edge("contextual_analysis", "generate_questions")
workflow.add_edge("generate_questions", END)
```

### Phase 2 에이전트별 세부 기능

| 에이전트 | 주요 기능 | 입력 | 출력 | 사용 기술 |
|---------|----------|------|------|----------|
| **LogProcessor** | 미팅 로그 검증 및 필터링 | 원시 미팅 로그 | 검증된 로그 | Python 기본 처리 |
| **SummaryOrganizer** | 구조화된 요약 생성 | 검증된 로그 | 한국어 미팅 요약 | GPT-5 text LLM |
| **ContextualAnalyst** | Phase 1 컨텍스트 통합 | 요약 + Phase 1 데이터 | 강화된 분석 | GPT-5 JSON, DB 조회 |
| **QuestionGenerator** | 전략적 질문 생성 | 강화된 분석 | 3레벨 질문구조 | GPT-5 JSON, 프롬프트 엔지니어링 |

### Phase 2 상태 관리 구조

```python
class GraphState(TypedDict):
    raw_meeting_logs: List[str]        # 원시 미팅 로그 (세일즈 입력)
    organized_notes: str               # 정리된 미팅 요약 (SummaryOrganizer)
    analysis_json: Dict[str, Any]      # 분석 결과 JSON (QuestionGenerator)
    company_name: str                  # 분석 대상 회사명
    phase1_context: Dict[str, Any]     # Phase 1 연구 데이터 (DB에서 로드)
    enhanced_analysis: Dict[str, Any]  # 강화된 분석 결과 (ContextualAnalyst)
```

### Phase 2 에이전트 세부 처리 흐름

```mermaid
graph TB
    subgraph "🔍 LogProcessor"
        LP1[로그 검증]
        LP2[빈 로그 제거]
        LP3[GraphState 변환]
        LP1 --> LP2 --> LP3
    end

    subgraph "📝 SummaryOrganizer"
        SO1[미팅 로그 분석]
        SO2[구조화된 템플릿 적용]
        SO3[GPT-5 한국어 요약 생성]
        SO1 --> SO2 --> SO3
    end

    subgraph "🎯 ContextualAnalyst"
        CA1[Phase 1 컨텍스트 로드]
        CA2[업계/비즈니스 컨텍스트 통합]
        CA3[강화된 기술 분석 생성]
        CA1 --> CA2 --> CA3
    end

    subgraph "❓ QuestionGenerator"
        QG1[분석 결과 종합]
        QG2[3레벨 전략적 질문 생성]
        QG3[JSON 구조화 출력]
        QG1 --> QG2 --> QG3
    end

    LP3 --> SO1
    SO3 --> CA1
    CA3 --> QG1

    %% Phase 1 연동
    subgraph "💾 Phase 1 Integration"
        DB[(SQLite DB)]
        Load[load_phase1_context()]
        Enhance[enhance_meeting_logs_with_context()]
    end

    DB --> Load
    Load --> CA1
    CA2 --> Enhance
```

### Phase 2 실행 플로우 및 통합

**1단계: 실시간 로그 수집**
```python
# 세일즈 담당자가 미팅 로그를 라인별로 입력
def add_meeting_log(log_entry: str) -> None:
    current_state["raw_meeting_logs"].append(log_entry)
    print(f"📝 Meeting log received: {log_entry}")
```

**2단계: 주기적 처리 (30초)**
```python
# 30초마다 자동으로 4-에이전트 워크플로우 실행
def trigger_periodic_processing() -> None:
    result = processing_graph.invoke(current_state)
    current_state = result  # 글로벌 상태 업데이트
```

**3단계: Phase 1 컨텍스트 통합**
```python
# 'company <name>' 명령어로 사전 연구 데이터 로드
def set_company_context(company_name: str, user_id: int = 1):
    current_state["company_name"] = company_name
    current_state["phase1_context"] = load_phase1_context(company_name, user_id)
```

**4단계: 강화된 분석 결과**
- Phase 1 업계/비즈니스 컨텍스트가 미팅 분석에 통합
- 맥락적 질문 생성으로 더 정교한 세일즈 인사이트 제공
- 한국어 출력으로 실무 활용도 향상

### Phase 1-2 통합 구조

```mermaid
sequenceDiagram
    participant User as 👤 영업담당자
    participant P1 as 🔍 Phase 1
    participant DB as 💾 Database
    participant P2 as 📱 Phase 2

    User->>P1: 회사 조사 요청
    P1->>P1: 멀티 에이전트 분석
    P1->>DB: 조사 결과 저장

    User->>P2: 회사 컨텍스트 설정
    P2->>DB: Phase 1 데이터 로드
    DB-->>P2: 조사 컨텍스트

    User->>P2: 미팅 로그 입력
    P2->>P2: 컨텍스트 기반 분석
    P2->>User: 강화된 인사이트
```

## API 아키텍처

### Phase 1 API 엔드포인트

```python
# api_server.py - Phase 1 관련
POST /api/phase1/research           # 회사 조사 시작
GET  /api/phase1/status/{company}   # 조사 상태 확인
GET  /api/phase1/results/{company}  # 조사 결과 조회
POST /api/phase1/set-context        # 미팅용 컨텍스트 설정
GET  /api/phase1/companies          # 조사된 회사 목록
```

### Phase 2 API 엔드포인트

```python
# api_server.py - Phase 2 관련
POST /api/meeting-logs              # 미팅 로그 추가
GET  /api/meeting-logs              # 미팅 로그 조회
GET  /api/summary                   # 정리된 요약
POST /api/process-summary           # 수동 분석 실행
GET  /api/questions                 # 전략적 질문 생성
GET  /api/captured-context          # 캡처된 컨텍스트
```

### 실시간 진행 상황 업데이트

```python
# api_server.py의 update_research_progress 함수
def update_research_progress(company_name: str, status: str, details: str = "", keywords: list = None):
    """실시간 진행 상황 업데이트를 위한 글로벌 함수"""
    progress_data = {
        "company_name": company_name,
        "status": status,
        "details": details,
        "keywords": keywords or [],
        "timestamp": datetime.now().isoformat()
    }
    # 웹 클라이언트에서 GET /api/phase1/progress로 조회 가능
```

## 웹 인터페이스 구조

### 프론트엔드 아키텍처

```typescript
// web/src/ 구조
src/
├── App.tsx                    # 메인 애플리케이션
├── main.tsx                   # 진입점
├── pages/
│   ├── Dashboard.tsx          # 대시보드 (Phase 2)
│   ├── ProspectResearch.tsx   # 회사 조사 (Phase 1)
│   └── LandingPage.tsx        # 랜딩 페이지
├── components/ui/             # shadcn/ui 컴포넌트
└── lib/utils.ts              # 유틸리티 함수
```

### Phase 1 웹 인터페이스 흐름

```mermaid
graph TD
    A[회사 정보 입력 폼] --> B[API 요청]
    B --> C[실시간 진행 상황 표시]
    C --> D[조사 결과 표시]

    E[진행 상황 폴링] --> C
    F[오류 처리] --> G[오류 메시지 표시]

    style C fill:#e3f2fd,stroke:#2196f3
    style D fill:#e8f5e8,stroke:#4caf50
    style G fill:#ffebee,stroke:#f44336
```

### React 컴포넌트 구조

```typescript
// ProspectResearch.tsx의 주요 상태
const [companyData, setCompanyData] = useState({
  company_name: '',
  website: '',
  industry: '',
  location: '',
  stock_code: '',
  company_type: '',
  ceo: '',
  additional_info: ''
});

const [isLoading, setIsLoading] = useState(false);
const [result, setResult] = useState(null);
const [error, setError] = useState(null);
const [progress, setProgress] = useState('');
```

## 데이터베이스 구조

### SQLite 스키마

```python
# database/models.py
class Company:
    CREATE TABLE companies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        company_name TEXT NOT NULL,
        sales_insight TEXT,
        narrative_report TEXT,
        research_data TEXT,  # JSON 형태의 Phase 1 분석 결과
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
```

### 데이터 저장 구조

```json
{
  "company_name": "클루커스",
  "customer_info": {
    "confirmed_name": "클루커스",
    "industry": "AI/빅데이터",
    "headquarters": "서울",
    "business_description": "..."
  },
  "industry_analysis": {
    "industry": "AI/빅데이터 분석",
    "key_keywords": ["AI 플랫폼", "데이터 분석", "클라우드"],
    "keyword_explanations": {...}
  },
  "business_analysis": {
    "business_model": "SaaS 플랫폼",
    "revenue_streams": ["구독료", "컨설팅"],
    "competitors": [...]
  },
  "evaluation_result": {
    "completeness_score": 0.85,
    "recommendations": "충분한 데이터 수집 완료"
  }
}
```

## 에러 처리 및 복원력

### 다층 에러 처리

```python
# utils/llm_utils.py의 robust JSON 파싱
def parse_json_response(self, response_text: str) -> Dict[str, Any]:
    # 전략 1: 직접 JSON 파싱
    # 전략 2: 마크다운 코드 블록에서 추출
    # 전략 3: 텍스트에서 가장 큰 JSON 객체 찾기
    # 전략 4: 단순 JSON 패턴 추출
    # 최종: 빈 구조 반환 + 에러 로깅
```

### 상태 검증 및 수정

```python
# agents/prospect_research.py의 validate_and_fix_state
def validate_and_fix_state(state: ProspectResearchState) -> ProspectResearchState:
    """회사명이 항상 문자열인지 확인하고 수정"""
    if isinstance(state['company_name'], list):
        state['company_name'] = str(state['company_name'][0])
    elif not isinstance(state['company_name'], str):
        state['company_name'] = str(state['company_name'])
    return state
```

## 성능 특성

### 처리 타임라인

```
Phase 1 (회사 조사):
T+0s: 회사명 입력
T+0-5s: 초기 웹 검색 (DuckDuckGo API)
T+5-15s: 멀티 에이전트 분석 (병렬)
T+15-20s: 평가 및 종합
T+20s: 데이터베이스 저장 완료

Phase 2 (미팅 분석):
T+0s: 미팅 로그 입력 (즉시)
T+0-30s: 로그 누적
T+30s: 자동 분석 처리 (3-6초)
T+36s: 결과 표시
```

### 리소스 사용량

- **API 호출**:
  - Phase 1: 12개 DuckDuckGo 검색 + 3개 LLM 호출 (회사당)
  - Phase 2: 3개 LLM 호출 (처리 주기당)
- **메모리**: O(n + m) (n=미팅 로그, m=조사 데이터)
- **동시성**: Phase 1 병렬 에이전트 실행
- **스토리지**: SQLite 로컬 데이터베이스

## 시작 및 배포

### 개발 환경 설정

```bash
# 1. 의존성 설치
pip install -r requirements.txt
cd web && npm install

# 2. 환경 변수 설정
echo "OPENAI_API_KEY=your_key_here" > .env

# 3. 시스템 시작
./start.sh  # API 서버 (8000) + 웹 (3000/5173) 동시 시작
```

### 독립 실행

```bash
# Phase 1만 실행 (터미널)
python agents/prospect_research.py

# Phase 2만 실행 (터미널)
python agents/meeting_intelligence.py

# API 서버만 실행
python api_server.py

# 웹 프론트엔드만 실행
cd web && npm run dev
```

## 향후 개선 방향

### 기술적 개선사항

1. **WebSocket 통합**: 실시간 양방향 통신
2. **캐싱 시스템**: Redis를 통한 성능 최적화
3. **Phase 3 완성**: 보고서 생성 및 내보내기
4. **다국어 지원**: 한국어/영어 출력 향상
5. **병렬 처리**: Phase 1 에이전트 동시 실행
6. **고급 질문 엔진**: 더 정교한 맥락적 질문 생성

### 비즈니스 확장

1. **CRM 통합**: 기존 영업 도구와 연동
2. **클라우드 배포**: AWS/GCP 배포 준비
3. **멀티테넌시**: 다중 사용자 지원
4. **API 확장**: 외부 시스템 통합 API
5. **분석 대시보드**: 영업 성과 추적

이 문서는 DeepenClient 시스템의 현재 구현 상태를 종합적으로 정리한 것으로, 전체 아키텍처와 데이터 흐름, 운영 특성을 완전히 파악할 수 있도록 구성되었습니다.