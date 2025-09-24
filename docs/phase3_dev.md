# Phase 3 개발 계획: Reporting Phase (미팅 후 보고서 생성)

## 개요

Phase 3는 미팅 완료 후 최종 분석 결과를 세일즈 엔지니어와 고객에게 전달할 수 있는 포맷으로 생성하고 내보내는 단계입니다. Phase 1 (고객 조사)과 Phase 2 (실시간 미팅 분석)의 결과를 종합하여 완성된 보고서를 제공합니다.

## 목표

- **미팅 일지 통합**: Phase 1 조사 결과 + Phase 2 미팅 분석을 하나의 완성된 보고서로 통합
- **다중 포맷 지원**: PDF, 한글문서(HWP), Word, PowerPoint 등 다양한 형식으로 내보내기
- **대상별 맞춤**: 세일즈 엔지니어용과 고객용 두 가지 버전 생성
- **자동화**: 미팅 완료 시 원클릭으로 보고서 생성 및 다운로드

## 현재 시스템 분석

### 기존 데이터 소스
1. **Phase 1 데이터** (`database/models.py`):
   - SQLite DB의 `companies` 테이블
   - `research_data` 필드 (JSON): 고객사 조사 결과
   - Industry analysis, Business analysis, Evaluation 결과

2. **Phase 2 데이터** (`agents/meeting_intelligence.py`):
   - `GraphState`: 미팅 로그, 정리된 노트, 분석 결과
   - `enhanced_analysis`: Phase 1 컨텍스트가 통합된 분석
   - `analysis_json`: 전략적 질문 및 기술적 분석

3. **API 구조** (`api_server.py`):
   - FastAPI 기반 REST API
   - 세션 상태 관리: `SessionState` 클래스

## Phase 3 아키텍처 설계

### 새로운 컴포넌트

```python
# agents/report_generator.py
class ReportGenerator:
    # Phase 3 메인 오케스트레이터
    - DataCollector: Phase 1, 2 데이터 수집 및 통합
    - ReportFormatter: 보고서 템플릿 적용 및 포맷팅
    - ExportEngine: 다양한 형식으로 내보내기
    - QualityChecker: 보고서 완성도 검증
```

### 데이터 통합 구조

```mermaid
graph TD
    P1[(Phase 1 DB)] --> DC[DataCollector]
    P2[(Phase 2 State)] --> DC
    DC --> RF[ReportFormatter]
    RF --> SE[Sales Engineer Report]
    RF --> CR[Customer Report]
    SE --> EE[ExportEngine]
    CR --> EE
    EE --> PDF[PDF Export]
    EE --> DOCX[Word Export]
    EE --> PPTX[PowerPoint Export]
    EE --> HWP[한글 Export]
```

## 세부 개발 Task 분해

### Task 1: 데이터 통합 모듈 개발

**1.1 Phase 1-2 데이터 컬렉터 구현**
```python
# agents/report_generator.py
class DataCollector:
    def collect_phase1_data(self, company_name: str, user_id: int) -> Dict[str, Any]
    def collect_phase2_data(self, session_id: str) -> Dict[str, Any]
    def merge_data_sources(self, phase1_data: Dict, phase2_data: Dict) -> Dict[str, Any]
```

**개발 항목:**
- [ ] SQLite에서 Phase 1 조사 결과 조회 함수
- [ ] API 세션에서 Phase 2 미팅 데이터 수집 함수
- [ ] 두 데이터 소스 통합 및 중복 제거 로직
- [ ] 데이터 검증 및 무결성 확인 함수

**예상 소요시간**: 2-3일

**1.2 통합 데이터 모델 설계**
```python
class IntegratedMeetingData(TypedDict):
    company_info: Dict[str, Any]           # Phase 1 회사 기본 정보
    industry_context: Dict[str, Any]       # Phase 1 산업 분석
    business_context: Dict[str, Any]       # Phase 1 비즈니스 분석
    meeting_summary: str                   # Phase 2 미팅 요약
    technical_analysis: Dict[str, Any]     # Phase 2 기술적 분석
    strategic_questions: List[Dict]        # Phase 2 전략적 질문
    pain_points: List[Dict]                # 통합된 고객 pain points
    recommendations: List[Dict]            # 제안사항
    next_steps: List[str]                  # 후속 조치
```

**개발 항목:**
- [ ] TypedDict 클래스 정의
- [ ] 데이터 변환 및 매핑 함수
- [ ] 스키마 검증 로직

**예상 소요시간**: 1일

### Task 2: 보고서 템플릿 시스템 구축

**2.1 보고서 템플릿 설계**

**세일즈 엔지니어용 템플릿:**
```markdown
# [회사명] 미팅 보고서 (내부용)

## 1. 회사 개요
- 업종: [Phase 1 산업 분석]
- 비즈니스 모델: [Phase 1 비즈니스 분석]
- 주요 경쟁사: [Phase 1 경쟁사 분석]

## 2. 미팅 요약
[Phase 2 구조화된 미팅 요약]

## 3. 기술적 분석
- 현재 기술 스택: [Phase 2 기술 환경]
- 식별된 Pain Points: [통합 분석]
- 기술적 도전과제: [Phase 2 분석]

## 4. 영업 전략
- 추천 질문: [Phase 2 전략적 질문]
- 다음 단계: [후속 조치]
- 제안 방향: [기술 솔루션 매핑]

## 5. 부록
- 키워드 사전: [기술 용어 해설]
- 업계 인사이트: [Phase 1 추가 정보]
```

**고객용 템플릿:**
```markdown
# [회사명] 미팅 정리 및 제안서

## 1. 미팅 개요
[Phase 2 미팅 요약 - 고객 친화적 버전]

## 2. 현황 분석
- 비즈니스 목표: [고객이 언급한 목표]
- 현재 과제: [식별된 pain points]
- 기대 효과: [해결 시 예상 이익]

## 3. 솔루션 제안
- 제안 개요: [기술 솔루션 요약]
- 구현 방안: [단계별 접근법]
- 예상 일정: [프로젝트 타임라인]

## 4. 다음 단계
[후속 미팅 및 검토사항]
```

**개발 항목:**
- [ ] Jinja2 템플릿 엔진 통합
- [ ] 세일즈 엔지니어용 템플릿 작성
- [ ] 고객용 템플릿 작성
- [ ] 템플릿 변수 매핑 시스템
- [ ] 조건부 섹션 처리 (데이터 유무에 따른 섹션 표시/숨김)

**예상 소요시간**: 3-4일

**2.2 보고서 포맷터 구현**
```python
class ReportFormatter:
    def format_sales_report(self, data: IntegratedMeetingData) -> str
    def format_customer_report(self, data: IntegratedMeetingData) -> str
    def apply_branding(self, content: str, report_type: str) -> str
    def add_metadata(self, content: str, metadata: Dict) -> str
```

**개발 항목:**
- [ ] Markdown 기반 보고서 생성 엔진
- [ ] HTML 중간 변환 레이어
- [ ] CSS 스타일링 시스템
- [ ] 이미지 및 차트 삽입 지원

**예상 소요시간**: 2-3일

### Task 3: 다중 포맷 내보내기 엔진

**3.1 PDF 내보내기**
```python
# utils/export_engines.py
class PDFExporter:
    def __init__(self):
        # WeasyPrint 또는 ReportLab 사용
        self.pdf_engine = WeasyPrint()

    def html_to_pdf(self, html_content: str, output_path: str) -> str
    def add_header_footer(self, pdf_path: str) -> str
    def optimize_pdf_size(self, pdf_path: str) -> str
```

**개발 항목:**
- [ ] WeasyPrint 라이브러리 통합
- [ ] HTML to PDF 변환 파이프라인
- [ ] PDF 메타데이터 설정 (제목, 작성자, 생성일)
- [ ] 페이지 헤더/푸터 추가
- [ ] PDF 파일 크기 최적화

**예상 소요시간**: 2일

**3.2 Office 문서 내보내기**
```python
class DocxExporter:
    def __init__(self):
        # python-docx 사용
        self.docx_engine = Document()

    def markdown_to_docx(self, markdown_content: str, output_path: str) -> str
    def apply_word_styles(self, doc: Document) -> Document

class PptxExporter:
    def __init__(self):
        # python-pptx 사용
        self.pptx_engine = Presentation()

    def create_executive_summary_slides(self, data: IntegratedMeetingData) -> str
```

**개발 항목:**
- [ ] python-docx 라이브러리 통합
- [ ] Markdown to Word 변환기
- [ ] Word 문서 스타일 템플릿
- [ ] python-pptx 라이브러리 통합
- [ ] PowerPoint 슬라이드 템플릿 생성
- [ ] 자동 슬라이드 레이아웃 시스템

**예상 소요시간**: 3-4일

**3.3 한글 문서 내보내기 (선택사항)**
```python
class HwpExporter:
    def __init__(self):
        # pyhwp 또는 olefile 사용 (리눅스/맥 환경에서 제한적)
        pass

    def create_hwp_document(self, content: str, output_path: str) -> str
```

**개발 항목:**
- [ ] 한글 문서 라이브러리 조사 및 선택
- [ ] 기본 한글 문서 생성 기능
- [ ] 폰트 및 스타일 설정

**예상 소요시간**: 2-3일 (선택사항)

### Task 4: 웹 인터페이스 개발

**4.1 Phase 3 React 컴포넌트**
```typescript
// web/src/pages/ReportGeneration.tsx
interface ReportGenerationPage {
    // 보고서 생성 요청 UI
    // 진행 상황 표시
    // 생성된 보고서 다운로드 링크
    // 보고서 미리보기 기능
}

// web/src/components/ReportPreview.tsx
interface ReportPreview {
    // 보고서 내용 미리보기
    // 포맷 선택 (PDF, DOCX, PPTX)
    // 버전 선택 (세일즈용/고객용)
}
```

**개발 항목:**
- [ ] 보고서 생성 페이지 컴포넌트
- [ ] 진행 상황 표시 UI (프로그레스 바)
- [ ] 보고서 미리보기 컴포넌트
- [ ] 다운로드 관리 시스템
- [ ] 보고서 히스토리 관리

**예상 소요시간**: 3-4일

**4.2 API 엔드포인트 확장**
```python
# api_server.py 확장
@app.post("/api/reports/generate")
async def generate_report(request: ReportGenerationRequest):
    # Phase 1, 2 데이터 수집
    # 보고서 생성 요청 처리
    # 비동기 작업 큐에 등록

@app.get("/api/reports/status/{task_id}")
async def get_report_status(task_id: str):
    # 보고서 생성 진행 상황 조회

@app.get("/api/reports/download/{report_id}")
async def download_report(report_id: str, format: str):
    # 생성된 보고서 다운로드

@app.get("/api/reports/preview/{report_id}")
async def preview_report(report_id: str):
    # 보고서 미리보기 HTML 반환
```

**개발 항목:**
- [ ] 보고서 생성 API 엔드포인트
- [ ] 비동기 작업 처리 (Celery 또는 BackgroundTasks)
- [ ] 파일 다운로드 엔드포인트
- [ ] 보고서 저장 및 관리 시스템

**예상 소요시간**: 2-3일

### Task 5: 품질 관리 및 검증

**5.1 보고서 품질 검증기**
```python
class QualityChecker:
    def validate_data_completeness(self, data: IntegratedMeetingData) -> Dict[str, Any]
    def check_content_quality(self, report_content: str) -> Dict[str, Any]
    def verify_export_integrity(self, file_path: str, format: str) -> bool
```

**개발 항목:**
- [ ] 데이터 완성도 검증 (필수 필드 확인)
- [ ] 보고서 내용 품질 검사 (빈 섹션, 오류 텍스트 확인)
- [ ] 내보낸 파일 무결성 확인
- [ ] 보고서 생성 실패 시 대체 방안

**예상 소요시간**: 2일

**5.2 테스트 및 디버깅**
- [ ] 단위 테스트 작성 (각 컴포넌트별)
- [ ] 통합 테스트 (전체 워크플로우)
- [ ] 다양한 데이터 조합으로 테스트
- [ ] 성능 테스트 (큰 데이터셋 처리)
- [ ] 에러 핸들링 테스트

**예상 소요시간**: 3-4일

## 개발 일정 및 우선순위

### Phase 1 (핵심 기능, 2-3주)
1. **Week 1**: Task 1 (데이터 통합) + Task 2.1 (템플릿 설계)
2. **Week 2**: Task 2.2 (포맷터) + Task 3.1 (PDF 내보내기)
3. **Week 3**: Task 4 (웹 인터페이스) + 기본 테스트

### Phase 2 (확장 기능, 1-2주)
1. **Week 4**: Task 3.2 (Office 문서) + Task 5 (품질 관리)
2. **Week 5**: 성능 최적화 + 통합 테스트

### Phase 3 (선택 기능, 1주)
1. **Week 6**: Task 3.3 (한글 문서) + 추가 기능

## 기술 스택 추가

### 새로운 의존성
```python
# requirements.txt 추가
weasyprint>=60.0          # HTML to PDF
python-docx>=0.8.11       # Word 문서 생성
python-pptx>=0.6.21       # PowerPoint 생성
jinja2>=3.1.2             # 템플릿 엔진
celery>=5.3.0             # 비동기 작업 처리 (선택)
redis>=4.5.0              # Celery 백엔드 (선택)
```

### 프론트엔드 추가
```json
// web/package.json 추가
{
  "react-pdf": "^7.0.0",           // PDF 미리보기
  "file-saver": "^2.0.5",          // 파일 다운로드
  "react-dropzone": "^14.2.3"      // 파일 업로드 (향후 확장)
}
```

## 파일 구조

```
DeepenClient/
├── agents/
│   └── report_generator.py      # Phase 3 메인 에이전트
├── utils/
│   ├── export_engines.py        # 내보내기 엔진들
│   └── template_engine.py       # 템플릿 처리
├── templates/
│   ├── sales_report.j2          # 세일즈용 템플릿
│   ├── customer_report.j2       # 고객용 템플릿
│   └── styles/
│       ├── report_styles.css    # 보고서 CSS
│       └── print_styles.css     # 인쇄용 CSS
├── web/src/
│   ├── pages/
│   │   └── ReportGeneration.tsx # 보고서 생성 페이지
│   └── components/
│       ├── ReportPreview.tsx    # 미리보기 컴포넌트
│       └── DownloadManager.tsx  # 다운로드 관리
└── tests/
    └── test_report_generation.py # Phase 3 테스트
```

## 성공 지표

### 기능적 지표
- [ ] Phase 1, 2 데이터 100% 통합 성공률
- [ ] PDF, DOCX, PPTX 형식 지원
- [ ] 세일즈용/고객용 두 버전 생성
- [ ] 웹 인터페이스에서 원클릭 생성 및 다운로드

### 성능 지표
- [ ] 보고서 생성 시간 < 30초 (일반적인 미팅 데이터)
- [ ] 파일 크기 < 5MB (PDF 기준)
- [ ] 동시 처리 가능한 보고서 생성 요청 > 5개

### 품질 지표
- [ ] 보고서 생성 성공률 > 95%
- [ ] 내보낸 파일 무결성 > 99%
- [ ] 사용자 만족도 조사 점수 > 4.0/5.0

이 개발 계획을 통해 Phase 3 Reporting 기능을 체계적으로 구현하여 DeepenClient 시스템을 완성할 수 있습니다.