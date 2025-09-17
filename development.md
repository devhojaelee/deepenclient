# DeepenClient Agent Phase 2 완성 개발 계획

## 📋 현황 분석 (Current Status Analysis)

### 구현 현황 요약
현재 `deepenclient_agent_gemini.py`는 plan.md의 Phase 2 요구사항을 **약 60% 구현**한 상태입니다.

**Plan.md Phase 2 요구사항:**
1. ✅ 미팅 로그를 입력받는다
2. ⚠️ 미팅 로그에서 고객의 비즈니스 pain point를 추출한다 (부분 구현)
3. ⚠️ 해당 비즈니스 pain point를 해결하기 위한 기술적 난관을 파악한다 (부분 구현)
4. ❌ 기술적인 이해도가 낮은 세일즈가 이해하기 쉽게, 비즈니스 pain point를 해결하기 위한 기술적 난관을 쉽게 해설하고, 필요하다면 설명에 사용된 키워드를 풀이한다
5. ⚠️ 마지막으로, 고객을 더 digging하기 위한 질문 (고객의 pain point를 더 정교하게 이끌어내기 위한 질문)을 생성한다 (일반적 질문만 구현)

## 🔍 Gap Analysis (격차 분석)

### 구현된 기능 ✅
1. **미팅 로그 입력 시스템**: `add_note()` 함수로 실시간 로그 수집
2. **로그 정리 기능**: `organize_notes_node()`에서 NOTE_ORGANIZER_PROMPT_TEMPLATE 사용
3. **기본 분석 구조**:
   - `core_business_goal`: 핵심 비즈니스 목표 식별
   - `as_is_and_challenges`: 현재 시스템 가설과 기술적 도전과제
   - `qualification_questions`: 3단계 전략적 질문

### 부족한 기능 ❌

#### 1. 비즈니스 Pain Point 명시적 추출 부족
- **현재**: `core_business_goal`만 있고 구체적인 pain point 추출 없음
- **필요**: 고객이 겪고 있는 구체적인 비즈니스 문제점들을 명시적으로 식별

#### 2. 세일즈를 위한 기술적 해설 부족
- **현재**: `technical_challenge_1`, `technical_challenge_2`만 나열
- **필요**: "기술적 이해도가 낮은 세일즈"를 위한 쉬운 해설과 설명

#### 3. 키워드 풀이 기능 없음
- **현재**: 전문 용어나 기술 키워드에 대한 설명 없음
- **필요**: 세일즈가 고객과 대화할 때 사용할 수 있는 키워드 해설

#### 4. Pain Point 중심 질문 부족
- **현재**: 일반적인 qualification 질문
- **필요**: 고객의 pain point를 "더 정교하게 이끌어내기 위한" 특화된 질문

## 🚀 개발 계획 (Development Plan)

### Priority 1: 핵심 로직 개선 (Critical)

#### Task 1.1: JSON 스키마 확장
**목표**: plan.md 요구사항을 반영한 새로운 분석 결과 구조 설계

**현재 JSON 구조:**
```json
{
  "core_business_goal": "string",
  "as_is_and_challenges": {
    "current_system_hypothesis": "string",
    "technical_challenge_1": "string",
    "technical_challenge_2": "string"
  },
  "qualification_questions": {
    "level_1": {"question": "string", "intent": "string"},
    "level_2": {"question": "string", "intent": "string"},
    "level_3": {"question": "string", "intent": "string"}
  }
}
```

**새로운 JSON 구조:**
```json
{
  "core_business_goal": "string",
  "business_pain_points": [
    {
      "pain_point": "string",
      "impact": "string",
      "urgency_level": "high|medium|low"
    }
  ],
  "technical_analysis": {
    "current_system_hypothesis": "string",
    "technical_challenges": [
      {
        "challenge": "string",
        "related_pain_point": "string",
        "complexity_level": "high|medium|low"
      }
    ],
    "technical_explanations_for_sales": [
      {
        "technical_concept": "string",
        "simple_explanation": "string",
        "business_impact": "string",
        "sales_talking_points": ["string"]
      }
    ]
  },
  "keyword_glossary": [
    {
      "term": "string",
      "definition": "string",
      "context": "string",
      "sales_usage_tip": "string"
    }
  ],
  "pain_point_focused_questions": {
    "discovery_questions": [
      {
        "question": "string",
        "target_pain_point": "string",
        "intent": "string",
        "follow_up_hints": "string"
      }
    ],
    "technical_depth_questions": [
      {
        "question": "string",
        "technical_area": "string",
        "sales_objective": "string"
      }
    ],
    "business_impact_questions": [
      {
        "question": "string",
        "business_metric": "string",
        "expected_insight": "string"
      }
    ]
  }
}
```

#### Task 1.2: 프롬프트 템플릿 재설계
**목표**: plan.md의 Phase 2 요구사항을 정확히 구현하는 새로운 프롬프트 작성

**새로운 프롬프트 구조:**
1. **Role Definition**: "DeepenClient Agent" + "세일즈를 돕는 기술 컨설턴트" 역할 강화
2. **Pain Point 추출 지침**: 명시적인 비즈니스 문제점 식별 과정
3. **세일즈 친화적 해설 지침**: 기술적 복잡성을 세일즈가 이해할 수 있게 변환
4. **키워드 풀이 지침**: 전문 용어를 실무에서 사용할 수 있게 해설
5. **Pain Point 중심 질문 생성**: 고객의 문제점을 더 깊이 파내는 전략적 질문

#### Task 1.3: 분석 로직 강화
**목표**: 새로운 JSON 스키마와 프롬프트를 사용하는 analysis_node() 업데이트

**구현 세부사항:**
- `analysis_node()` 함수에서 새로운 JSON 스키마 사용
- 에러 핸들링 강화 (JSON 파싱 실패 시 fallback)
- 점진적 분석 기능 (이전 분석 결과와 새 정보 통합)

### Priority 2: 인터페이스 개선 (Important)

#### Task 2.1: 터미널 출력 포맷 업데이트
**목표**: 새로운 분석 결과를 사용자 친화적으로 표시

**구현 내용:**
- `trigger_periodic_processing()` 함수의 display 로직 업데이트
- Pain Points, Technical Explanations, Keyword Glossary 섹션 추가
- 세일즈를 위한 실행 가능한 정보 강조 표시
- 컬러 코딩과 아이콘을 활용한 가독성 향상

**새로운 출력 구조:**
```
🎯 핵심 비즈니스 목표: [core_business_goal]

💔 식별된 Pain Points:
   1. [pain_point] (긴급도: high)
      영향: [impact]

🔧 기술적 분석:
   현재 시스템: [current_system_hypothesis]

   기술적 도전과제:
   • [challenge] (복잡도: high)
     관련 Pain Point: [related_pain_point]

📚 세일즈를 위한 기술 해설:
   [technical_concept]:
   - 쉬운 설명: [simple_explanation]
   - 비즈니스 영향: [business_impact]
   - 세일즈 포인트: [sales_talking_points]

📖 키워드 사전:
   [term]: [definition]
   사용 팁: [sales_usage_tip]

❓ Pain Point 중심 질문:
   발굴 질문:
   Q: [question]
   목적: [intent]
   팔로업: [follow_up_hints]
```

#### Task 2.2: API 서버 확장
**목표**: 웹 인터페이스에서 새로운 분석 결과에 접근할 수 있도록 API 확장

**api_server.py 수정사항:**
- `/api/pain-points` 엔드포인트 추가
- `/api/technical-explanations` 엔드포인트 추가
- `/api/keyword-glossary` 엔드포인트 추가
- `/api/questions` 엔드포인트를 pain point 중심 질문으로 업데이트
- 기존 `/api/summary`와 `/api/questions` 엔드포인트 호환성 유지

### Priority 3: 웹 인터페이스 확장 (Nice-to-have)

#### Task 3.1: 프론트엔드 컴포넌트 추가
**목표**: 새로운 분석 결과를 웹에서 시각적으로 표시

**Dashboard.tsx 확장:**
- Pain Points 표시 카드 추가
- Technical Explanations 표시 영역 추가
- Keyword Glossary 팝오버 또는 사이드바 추가
- Questions 섹션을 pain point 중심으로 재구성

## ⚙️ 기술적 구현 세부사항

### 개발 환경 설정
```bash
# 기존 환경 활용
cd /Users/hojaelee/Desktop/python/langchain-academy/assignment/DeepenClient
source venv/bin/activate  # if using venv
```

### 파일 수정 순서
1. `deepenclient_agent_gemini.py` - 프롬프트와 JSON 스키마 수정
2. `api_server.py` - API 엔드포인트 확장
3. `web/src/pages/Dashboard.tsx` - 프론트엔드 컴포넌트 추가
4. `web/src/lib/api.ts` - API 호출 함수 추가

### 테스트 시나리오
```
테스트 입력 예시:
"고객이 현재 수동으로 재고 관리를 하고 있어서 실시간 재고 파악이 어렵다고 합니다"
"매월 재고 조사에 3일이 걸리고, 품절로 인한 매출 손실이 월 1000만원 정도 발생합니다"
"ERP 시스템이 있지만 10년 전 구축된 것이라 모바일 지원이 안됩니다"

예상 출력:
- Pain Point: "실시간 재고 파악 불가", "수동 재고 관리의 비효율성"
- Technical Explanation: "ERP 모던화", "실시간 데이터 동기화"
- Keywords: "ERP", "실시간 재고 관리", "모바일 호환성"
- Questions: "현재 재고 확인 프로세스에서 가장 큰 병목은 무엇인가요?"
```

## 📈 성공 지표 (Success Metrics)

### 기능적 지표
- [ ] Plan.md Phase 2 요구사항 100% 구현
- [ ] 비즈니스 pain point 자동 추출 정확도 > 90%
- [ ] 세일즈 친화적 기술 해설 제공
- [ ] 키워드 풀이 기능 동작
- [ ] Pain point 중심 질문 생성

### 사용성 지표
- [ ] 터미널에서 새로운 분석 결과 명확한 표시
- [ ] 웹 인터페이스에서 모든 정보 접근 가능
- [ ] 세일즈 팀이 이해하기 쉬운 출력 형식

### 기술적 지표
- [ ] JSON 스키마 validation 통과
- [ ] API 응답 시간 < 3초
- [ ] 에러 핸들링 정상 동작
- [ ] 기존 기능 호환성 유지

## 🔄 구현 순서 (Implementation Order)

1. **Phase 1**: 핵심 로직 구현 (Task 1.1, 1.2, 1.3)
2. **Phase 2**: 터미널 인터페이스 개선 (Task 2.1)
3. **Phase 3**: 웹 API 확장 (Task 2.2)
4. **Phase 4**: 웹 프론트엔드 확장 (Task 3.1)
5. **Phase 5**: 통합 테스트 및 검증

## 📝 다음 단계

현재 이 development.md 작성을 완료했으므로, 다음 작업은:
1. Task 1.1부터 순차적으로 구현 시작
2. 각 Task 완료 후 테스트 및 검증
3. 점진적 배포 및 피드백 반영

---
*이 문서는 DeepenClient Agent의 Phase 2 완성을 위한 종합적인 개발 가이드입니다. 각 Task의 상세 구현은 실제 개발 과정에서 점진적으로 업데이트될 예정입니다.*