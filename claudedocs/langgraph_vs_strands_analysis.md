# LangGraph vs Strands SDK: Multi-Agent Migration Analysis

**Generated**: 2025-10-10
**Context**: DeepenClient Phase 1 Prospect Research System

## Executive Summary

**현재 시스템**: LangGraph 기반 4-agent 순차적 워크플로우
**전환 가능성**: ✅ 기술적으로 가능하나 **권장하지 않음**
**핵심 결론**: 현재 시스템은 LangGraph가 더 적합. Strands SDK는 다른 유스케이스에서 활용 권장

---

## 현재 LangGraph 구현 분석

### 시스템 아키텍처

```python
# Current workflow in agents/prospect_research.py
StateGraph(ProspectResearchState) workflow:

customer_info → data_collection → industry_analysis →
business_analysis → evaluation → synthesis → END

# 4 Agents + 1 Evaluator:
- CustomerInfoCollector (GPT-4o-mini)
- DataCollector (웹 검색)
- IndustryAnalyst (GPT-4o-mini)
- BusinessAnalyst (GPT-4o)
- Evaluator (GPT-4o-mini)
```

### 핵심 특징

**1. 명시적 순차 워크플로우**
```python
workflow.set_entry_point("customer_info")
workflow.add_edge("customer_info", "data_collection")
workflow.add_edge("data_collection", "industry_analysis")
workflow.add_edge("industry_analysis", "business_analysis")
workflow.add_edge("business_analysis", "evaluation")
workflow.add_edge("evaluation", "synthesis")
workflow.set_finish_point("synthesis")
```

**2. 강타입 상태 관리**
```python
class ProspectResearchState(TypedDict):
    company_name: str
    customer_info: Dict[str, Any]
    raw_web_data: Dict[str, List[Dict[str, Any]]]
    processed_web_data: Dict[str, str]
    industry_analysis: Dict[str, Any]
    business_analysis: Dict[str, Any]
    evaluation_result: Dict[str, Any]
    final_report: Dict[str, Any]
    error_messages: List[str]
    # ... more fields
```

**3. 에이전트 간 데이터 의존성**
- DataCollector → 웹 데이터 수집
- IndustryAnalyst → DataCollector 결과 필요
- BusinessAnalyst → DataCollector 결과 필요
- Evaluator → 모든 분석 결과 필요
- Synthesis → 모든 단계 완료 후 실행

**4. 에러 처리 및 복원력**
```python
try:
    # Agent processing
except Exception as e:
    state['error_messages'].append(error_msg)
    # Fallback structure
```

---

## Strands SDK 개요 (2025년 최신)

### 핵심 철학

**"Model-driven approach with minimal orchestration"**
- 모델이 스스로 도구 선택 및 실행 순서 결정
- 개발자는 프롬프트와 도구만 제공
- 복잡한 워크플로우 코드 불필요

### 주요 기능 (Version 1.0, July 2025)

**1. 간단한 에이전트 정의**
```python
from strands_agents import Agent

agent = Agent(
    name="ResearchAgent",
    instructions="You are an expert at company research...",
    tools=[web_search, analyze_industry, analyze_business]
)

# That's it! The agent decides how to use tools
response = agent.run("Research Samsung Electronics")
```

**2. 4가지 Multi-Agent 패턴**

**A. Agents-as-Tools (Hierarchical Delegation)**
```python
# 전문가 에이전트들을 도구로 변환
industry_expert = Agent(name="IndustryExpert", ...)
business_expert = Agent(name="BusinessExpert", ...)

# 오케스트레이터 에이전트
orchestrator = Agent(
    name="ResearchOrchestrator",
    tools=[industry_expert, business_expert]  # Agents as tools!
)

# 오케스트레이터가 필요에 따라 전문가들을 호출
result = orchestrator.run("Research Samsung Electronics")
```

**B. Handoffs (Control Transfer)**
```python
# 에이전트 간 명시적 제어 이양
agent_a.handoff_to(agent_b, context=conversation_history)
```

**C. Workflows (Sequential Patterns)**
```python
# 순차적 워크플로우 정의
workflow = Workflow([agent1, agent2, agent3])
```

**D. Graph (Complex Routing)**
```python
# 조건부 라우팅이 있는 그래프
graph = AgentGraph()
graph.add_node("start", start_agent)
graph.add_edge("start", "industry", condition=...)
```

**3. Built-in Observability**
- AWS CloudWatch 통합
- 자동 트레이싱 및 로깅
- 성능 메트릭 수집

**4. Production Features**
- Agent-to-Agent (A2A) 프로토콜 지원
- 세션 관리 및 상태 유지
- Error handling 및 retry 로직

---

## Strands SDK로 마이그레이션 가능한가?

### ✅ 기술적 가능성: YES

**Option 1: Agents-as-Tools Pattern**
```python
from strands_agents import Agent
from strands_agents.tools import tool

# 1. Define specialized agents as tools
industry_analyst = Agent(
    name="IndustryAnalyst",
    instructions="""You are an industry analyst. Given company data,
    extract industry keywords, classifications, and ecosystem insights.""",
    tools=[web_search]
)

business_analyst = Agent(
    name="BusinessAnalyst",
    instructions="""You are a business analyst. Analyze business models,
    revenue streams, and competitive landscape.""",
    tools=[web_search]
)

# 2. Create orchestrator that uses agents as tools
orchestrator = Agent(
    name="ProspectResearchOrchestrator",
    instructions="""You coordinate prospect research.
    First collect company data via web search.
    Then consult IndustryAnalyst for industry insights.
    Then consult BusinessAnalyst for business model analysis.
    Finally synthesize a comprehensive report.""",
    tools=[web_search, industry_analyst, business_analyst]
)

# 3. Execute research
result = orchestrator.run(
    f"Research {company_name} and provide comprehensive analysis"
)
```

**Option 2: Workflow Pattern**
```python
from strands_agents import Workflow

# Define sequential workflow
research_workflow = Workflow([
    ("data_collection", data_collector_agent),
    ("industry_analysis", industry_analyst_agent),
    ("business_analysis", business_analyst_agent),
    ("synthesis", synthesis_agent)
])

# Execute
result = research_workflow.run(company_name)
```

**Option 3: Graph Pattern (가장 LangGraph와 유사)**
```python
from strands_agents import AgentGraph

graph = AgentGraph()
graph.add_node("customer_info", customer_info_agent)
graph.add_node("data_collection", data_collector_agent)
graph.add_node("industry", industry_analyst_agent)
graph.add_node("business", business_analyst_agent)
graph.add_node("synthesis", synthesis_agent)

graph.add_edge("customer_info", "data_collection")
graph.add_edge("data_collection", "industry")
graph.add_edge("data_collection", "business")
graph.add_edge("industry", "synthesis")
graph.add_edge("business", "synthesis")

result = graph.run(company_name)
```

---

## 상세 비교 분석

### 1. 개발 복잡도

| Aspect | LangGraph | Strands SDK | Winner |
|--------|-----------|-------------|--------|
| **초기 설정** | 복잡 (명시적 그래프 정의) | 간단 (프롬프트 + 도구) | 🏆 Strands |
| **학습 곡선** | 가파름 (StateGraph, TypedDict) | 완만 (직관적 API) | 🏆 Strands |
| **코드 라인** | 1700+ 라인 (현재) | ~300 라인 (추정) | 🏆 Strands |
| **디버깅** | 명시적 상태 추적 가능 | 모델 내부 동작 불투명 | 🏆 LangGraph |

**예제 - 동일 기능 코드 비교**:

**LangGraph (현재)**:
```python
# 100+ lines for workflow definition
workflow = StateGraph(ProspectResearchState)
workflow.add_node("customer_info", self.customer_info_collector.collect_customer_info)
workflow.add_node("data_collection", self.data_collector.collect_company_data)
workflow.add_node("industry_analysis", self.industry_analyst.analyze_industry)
# ... more nodes

workflow.add_edge("customer_info", "data_collection")
workflow.add_edge("data_collection", "industry_analysis")
# ... more edges

# Agent implementation: 200+ lines per agent
class IndustryAnalyst:
    def analyze_industry(self, state: ProspectResearchState) -> ProspectResearchState:
        # Detailed implementation
        # Error handling
        # State updates
        # ...
```

**Strands SDK (마이그레이션 시)**:
```python
# ~50 lines total
industry_analyst = Agent(
    name="IndustryAnalyst",
    instructions=create_industry_analysis_prompt(""),  # Reuse existing prompts
    tools=[web_search]
)

orchestrator = Agent(
    name="Orchestrator",
    instructions="Research company following: info → data → industry → business → synthesis",
    tools=[web_search, industry_analyst, business_analyst]
)

result = orchestrator.run(company_name)
```

---

### 2. 제어 및 예측 가능성

| Aspect | LangGraph | Strands SDK | Winner |
|--------|-----------|-------------|--------|
| **실행 순서 보장** | ✅ 명시적 엣지 | ⚠️ 모델 판단 | 🏆 LangGraph |
| **상태 일관성** | ✅ TypedDict 강제 | ⚠️ 암묵적 | 🏆 LangGraph |
| **에러 처리** | ✅ 각 노드별 명시적 | ⚠️ 자동 (재시도) | 🏆 LangGraph |
| **중간 결과 추출** | ✅ State 직접 접근 | ⚠️ 제한적 | 🏆 LangGraph |

**핵심 차이점**:

**LangGraph - 명시적 제어**:
```python
# 정확히 이 순서로 실행됨 (보장됨)
workflow.add_edge("data_collection", "industry_analysis")
workflow.add_edge("industry_analysis", "business_analysis")

# 중간 상태 접근 가능
state = workflow.invoke(initial_state)
industry_keywords = state['industry_analysis']['key_keywords']  # 직접 접근
```

**Strands - 모델 의존적**:
```python
# 모델이 결정 (순서 보장 안 됨)
orchestrator = Agent(
    instructions="First do A, then B, then C",
    tools=[tool_a, tool_b, tool_c]
)

# 모델이 지시를 무시하고 B → A → C 순서로 실행할 수도 있음
# 중간 결과 추출 어려움
```

---

### 3. 데이터 흐름 및 의존성 관리

| Aspect | LangGraph | Strands SDK | Winner |
|--------|-----------|-------------|--------|
| **명시적 데이터 전달** | ✅ State 기반 | ❌ 암묵적 컨텍스트 | 🏆 LangGraph |
| **복잡한 의존성** | ✅ 그래프 구조 명확 | ⚠️ 프롬프트 의존 | 🏆 LangGraph |
| **부분 실패 처리** | ✅ 노드별 fallback | ⚠️ 전체 재실행 | 🏆 LangGraph |

**현재 시스템의 복잡한 데이터 흐름**:
```python
# DataCollector → 4개 카테고리 데이터 생성
state['processed_web_data'] = {
    'industry_data': "...",
    'business_model_data': "...",
    'competitor_data': "...",
    'revenue_data': "..."
}

# IndustryAnalyst는 industry_data + business_data 필요
industry_data = state['processed_web_data'].get('industry_data', '')
business_data = state['processed_web_data'].get('business_model_data', '')
combined_data = f"Industry: {industry_data}\nBusiness: {business_data}"

# BusinessAnalyst는 3개 카테고리 필요
business_data = state['processed_web_data'].get('business_model_data', '')
revenue_data = state['processed_web_data'].get('revenue_data', '')
competitor_data = state['processed_web_data'].get('competitor_data', '')

# Evaluator는 모든 분석 결과 필요
completeness = calculate_score(
    state['industry_analysis'],
    state['business_analysis'],
    state['processed_web_data']
)
```

**Strands로 마이그레이션 시 문제**:
```python
# 각 에이전트가 필요한 데이터를 정확히 받는지 보장 불가
# 모델이 컨텍스트에서 추출해야 함 (불확실)
industry_analyst = Agent(
    instructions="Use industry_data and business_data from context...",
    # 어떻게 정확한 데이터만 전달? 모델이 판단해야 함
)
```

---

### 4. 성능 및 비용

| Aspect | LangGraph | Strands SDK | Winner |
|--------|-----------|-------------|--------|
| **LLM 호출 횟수** | 정확히 제어 가능 | ⚠️ 모델이 결정 | 🏆 LangGraph |
| **비용 예측성** | ✅ 예측 가능 | ⚠️ 가변적 | 🏆 LangGraph |
| **실행 시간** | 순차 실행 (느림) | 병렬 가능 (빠를 수 있음) | ⚠️ Tie |
| **토큰 사용량** | 최적화 가능 | 모델이 재시도 가능 | 🏆 LangGraph |

**비용 분석 예시**:

**LangGraph (현재 - 예측 가능)**:
```
1. CustomerInfoCollector: GPT-4o-mini (1K tokens) = $0.0001
2. DataCollector: 웹 검색만 (no LLM)
3. IndustryAnalyst: GPT-4o-mini (3K tokens) = $0.0003
4. BusinessAnalyst: GPT-4o (5K tokens) = $0.015
5. Evaluator: GPT-4o-mini (2K tokens) = $0.0002

Total: ~$0.0156 per company (정확히 예측 가능)
```

**Strands (불확실)**:
```
Orchestrator: Claude Sonnet (Bedrock) - 토큰 수 모델이 결정
- 첫 시도 실패 → 재시도 (2x 비용)
- 도구 호출 횟수 모델이 결정 (3-7회?)
- 예상: $0.02 - $0.05 per company (범위가 넓음)
```

---

### 5. AWS 통합 (Bedrock 마이그레이션 고려)

| Aspect | LangGraph | Strands SDK | Winner |
|--------|-----------|-------------|--------|
| **Bedrock 통합** | langchain-aws 사용 | 네이티브 AWS 통합 | 🏆 Strands |
| **CloudWatch** | 수동 설정 필요 | 자동 통합 | 🏆 Strands |
| **X-Ray Tracing** | 수동 instrumenting | 자동 | 🏆 Strands |
| **AWS 서비스 호환** | 수동 구현 | First-class support | 🏆 Strands |

**Strands의 AWS 네이티브 장점**:
```python
# Automatic CloudWatch integration
agent = Agent(
    name="ResearchAgent",
    model_provider="bedrock",
    model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    observability=True  # Auto-logging to CloudWatch
)

# Automatic tracing
result = agent.run(input)  # X-Ray traces automatically captured

# Native AWS service integration
agent.tools = [
    s3_search,        # S3 native integration
    kendra_search,    # AWS Kendra integration
    bedrock_kb_query  # Bedrock Knowledge Base
]
```

**LangGraph with Bedrock (수동 설정)**:
```python
from langchain_aws import ChatBedrockConverse
import boto3

# Manual setup
llm = ChatBedrockConverse(
    model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    region_name="us-east-1"
)

# Manual CloudWatch logging
import logging
cloudwatch_handler = watchtower.CloudWatchLogHandler()
logger.addHandler(cloudwatch_handler)
```

---

### 6. 유지보수성 및 확장성

| Aspect | LangGraph | Strands SDK | Winner |
|--------|-----------|-------------|--------|
| **코드 가독성** | ⚠️ 복잡 (1700 라인) | ✅ 간결 (~300 라인) | 🏆 Strands |
| **새 에이전트 추가** | ⚠️ 그래프 수정 필요 | ✅ 도구로 추가 | 🏆 Strands |
| **프롬프트 변경** | ✅ 함수 내 수정 | ✅ instructions 수정 | Tie |
| **테스트 용이성** | ✅ 각 노드 단위 테스트 | ⚠️ E2E 테스트 위주 | 🏆 LangGraph |

**확장성 예시 - 새 "CompetitorAnalyst" 추가**:

**LangGraph (복잡)**:
```python
# 1. New agent class (100+ lines)
class CompetitorAnalyst:
    def analyze_competitors(self, state):
        # Implementation
        pass

# 2. Update state type
class ProspectResearchState(TypedDict):
    competitor_analysis: Dict[str, Any]  # New field

# 3. Update workflow graph
workflow.add_node("competitor_analysis", self.competitor_analyst.analyze_competitors)
workflow.add_edge("business_analysis", "competitor_analysis")  # Insert into flow
workflow.add_edge("competitor_analysis", "evaluation")  # Reconnect

# 4. Update synthesis to include new data
def _synthesize_final_report(self, state):
    # Add competitor_analysis to report
```

**Strands (간단)**:
```python
# 1. Create new agent
competitor_analyst = Agent(
    name="CompetitorAnalyst",
    instructions="Analyze competitive landscape...",
    tools=[web_search]
)

# 2. Add as tool to orchestrator
orchestrator = Agent(
    instructions="... also consult CompetitorAnalyst for competitive analysis",
    tools=[web_search, industry_analyst, business_analyst, competitor_analyst]
)

# Done! Orchestrator will use it automatically
```

---

### 7. 디버깅 및 문제 해결

| Aspect | LangGraph | Strands SDK | Winner |
|--------|-----------|-------------|--------|
| **실행 추적** | ✅ 각 노드별 로그 | ⚠️ 모델 내부 불투명 | 🏆 LangGraph |
| **중간 상태 검사** | ✅ State dict 접근 | ❌ 제한적 | 🏆 LangGraph |
| **에러 원인 파악** | ✅ 노드별 명확 | ⚠️ 모델 로그 분석 필요 | 🏆 LangGraph |
| **재현성** | ✅ Deterministic | ⚠️ 모델 non-deterministic | 🏆 LangGraph |

**디버깅 시나리오 - "Industry analysis failed"**:

**LangGraph (명확)**:
```python
# 로그에서 정확한 위치 파악
📊 IndustryAnalyst: Analyzing industry for Samsung
❌ IndustryAnalyst failed: KeyError 'industry_data'

# 상태 검사
print(state['processed_web_data'].keys())
# Output: ['business_model_data', 'competitor_data']  # industry_data 누락!

# 원인: DataCollector가 industry_data 수집 실패
# 해결: DataCollector 로직 수정
```

**Strands (불명확)**:
```
# 모델 로그
Agent orchestrator called tool: industry_analyst
Tool returned error: Analysis failed

# 왜 실패했는지 불명확
# 모델이 올바른 데이터를 전달했는가?
# IndustryAnalyst가 올바른 형식을 받았는가?
# → 모델 내부 동작 추적 어려움
```

---

### 8. 프로덕션 준비성

| Aspect | LangGraph | Strands SDK | Winner |
|--------|-----------|-------------|--------|
| **성숙도** | ✅ 안정적 (1년+) | ⚠️ 매우 최신 (2개월) | 🏆 LangGraph |
| **커뮤니티** | ✅ 활발 | 🔄 성장 중 | 🏆 LangGraph |
| **문서화** | ✅ 풍부 | ⚠️ 제한적 | 🏆 LangGraph |
| **프로덕션 사례** | ✅ 다수 | ✅ AWS Q Developer 등 | Tie |

**위험 평가**:

**LangGraph**:
- ✅ 검증된 프로덕션 사용 사례 다수
- ✅ 버그 및 엣지 케이스 대부분 해결됨
- ✅ Stack Overflow, GitHub 이슈 풍부

**Strands SDK**:
- ⚠️ 1.0 출시 2개월 (2025년 7월)
- ⚠️ Breaking changes 가능성
- ⚠️ 커뮤니티 지원 제한적
- ✅ AWS 공식 지원 (장점)

---

## 구체적인 마이그레이션 예제

### Before (LangGraph - 현재)

```python
# agents/prospect_research.py (1700+ lines)

class ProspectResearchState(TypedDict):
    company_name: str
    customer_info: Dict[str, Any]
    raw_web_data: Dict[str, List[Dict[str, Any]]]
    processed_web_data: Dict[str, str]
    industry_analysis: Dict[str, Any]
    business_analysis: Dict[str, Any]
    evaluation_result: Dict[str, Any]
    final_report: Dict[str, Any]
    error_messages: List[str]

class CustomerInfoCollector:
    def collect_customer_info(self, state: ProspectResearchState) -> ProspectResearchState:
        # 100+ lines of implementation
        return state

class DataCollector:
    def collect_company_data(self, state: ProspectResearchState) -> ProspectResearchState:
        # 150+ lines
        return state

class IndustryAnalyst:
    def analyze_industry(self, state: ProspectResearchState) -> ProspectResearchState:
        # 200+ lines
        return state

class BusinessAnalyst:
    def analyze_business_model(self, state: ProspectResearchState) -> ProspectResearchState:
        # 200+ lines
        return state

class Evaluator:
    def evaluate_research_completeness(self, state: ProspectResearchState) -> ProspectResearchState:
        # 150+ lines
        return state

class ProspectResearchOrchestrator:
    def _build_workflow(self):
        workflow = StateGraph(ProspectResearchState)
        workflow.add_node("customer_info", self.customer_info_collector.collect_customer_info)
        workflow.add_node("data_collection", self.data_collector.collect_company_data)
        workflow.add_node("industry_analysis", self.industry_analyst.analyze_industry)
        workflow.add_node("business_analysis", self.business_analyst.analyze_business_model)
        workflow.add_node("evaluation", self.evaluator.evaluate_research_completeness)
        workflow.add_node("synthesis", self._synthesize_final_report)

        workflow.set_entry_point("customer_info")
        workflow.add_edge("customer_info", "data_collection")
        workflow.add_edge("data_collection", "industry_analysis")
        workflow.add_edge("industry_analysis", "business_analysis")
        workflow.add_edge("business_analysis", "evaluation")
        workflow.add_edge("evaluation", "synthesis")
        workflow.set_finish_point("synthesis")

        return workflow.compile()
```

### After (Strands SDK - 마이그레이션)

```python
# agents/prospect_research_strands.py (~300 lines)

from strands_agents import Agent
from strands_agents.tools import tool

# 1. Define tools (reuse existing utilities)
@tool
def web_search(query: str) -> str:
    """Search web for company information"""
    from utils.web_research import WebResearcher
    researcher = WebResearcher()
    results = researcher.search_query(query, max_results=10)
    return researcher.extract_search_text(results)

# 2. Create specialized agents (reuse existing prompts)
customer_info_agent = Agent(
    name="CustomerInfoCollector",
    instructions="""You collect and verify basic company information.
    Use web search to find official company name, website, industry, location, etc.
    Output: JSON with company details.""",
    tools=[web_search],
    model_provider="bedrock",
    model="anthropic.claude-3-5-haiku-20250514-v1:0"  # Fast for basic info
)

industry_analyst = Agent(
    name="IndustryAnalyst",
    instructions=create_industry_analysis_prompt(""),  # Reuse existing prompt
    tools=[web_search],
    model_provider="bedrock",
    model="anthropic.claude-3-5-haiku-20250514-v1:0"  # Fast keyword extraction
)

business_analyst = Agent(
    name="BusinessAnalyst",
    instructions=create_business_analysis_prompt(""),  # Reuse existing prompt
    tools=[web_search],
    model_provider="bedrock",
    model="anthropic.claude-3-5-sonnet-20241022-v2:0"  # Complex analysis
)

# 3. Create orchestrator that uses agents as tools
orchestrator = Agent(
    name="ProspectResearchOrchestrator",
    instructions="""You coordinate comprehensive company prospect research.

WORKFLOW (execute in this exact order):
1. First, use CustomerInfoCollector to gather basic company information
2. Then, perform web searches for:
   - Industry data
   - Business model data
   - Competitor data
   - Revenue data
3. Pass the collected data to IndustryAnalyst for industry analysis
4. Pass the collected data to BusinessAnalyst for business model analysis
5. Evaluate completeness: Check if both analyses have sufficient data
6. Synthesize final report with all findings

Output: Comprehensive JSON report with all analysis results.""",
    tools=[
        web_search,
        customer_info_agent,  # Agent as tool!
        industry_analyst,     # Agent as tool!
        business_analyst      # Agent as tool!
    ],
    model_provider="bedrock",
    model="anthropic.claude-3-5-sonnet-20241022-v2:0"
)

# 4. Execute research (simplified API)
def research_prospect_strands(company_name: str) -> dict:
    """Research a company using Strands multi-agent system"""
    result = orchestrator.run(
        f"Research {company_name} and provide comprehensive prospect analysis"
    )
    return result

# Usage
if __name__ == "__main__":
    report = research_prospect_strands("삼성전자")
    print(json.dumps(report, ensure_ascii=False, indent=2))
```

**코드 감소**:
- LangGraph: ~1700 lines
- Strands: ~300 lines (82% 감소)

**하지만 중요한 트레이드오프**:
- ❌ 실행 순서 보장 불가 (모델이 지시를 무시할 수 있음)
- ❌ 중간 상태 추출 어려움 (각 단계 결과를 직접 접근 불가)
- ❌ 에러 추적 복잡 (어느 에이전트에서 실패했는지 불명확)
- ❌ 비용 예측 어려움 (모델이 재시도 횟수 결정)

---

## 장단점 종합 비교

### LangGraph 장점 ✅

1. **완전한 제어**: 워크플로우, 상태, 데이터 흐름 모두 명시적
2. **예측 가능성**: 항상 같은 순서로 실행, 비용/시간 예측 가능
3. **디버깅 용이**: 각 노드별 상태 추적, 명확한 에러 위치
4. **타입 안전성**: TypedDict로 컴파일 타임 타입 체크
5. **테스트 가능**: 각 에이전트 독립적 유닛 테스트
6. **성숙도**: 검증된 프로덕션 사례, 풍부한 커뮤니티
7. **복잡한 의존성**: 복잡한 데이터 흐름 정확히 제어

### LangGraph 단점 ❌

1. **코드 복잡도**: 1700+ 라인, 높은 학습 곡선
2. **보일러플레이트**: 반복적인 상태 관리 코드
3. **유연성 부족**: 워크플로우 변경 시 그래프 재구성 필요
4. **AWS 통합**: 수동 설정 (CloudWatch, X-Ray)

### Strands SDK 장점 ✅

1. **간결함**: ~300 라인, 82% 코드 감소
2. **직관성**: 프롬프트 기반, 낮은 학습 곡선
3. **유연성**: 새 에이전트 추가 시 도구로만 등록
4. **AWS 네이티브**: Bedrock, CloudWatch 자동 통합
5. **프로덕션 기능**: A2A 프로토콜, 자동 관찰성
6. **AWS 공식 지원**: Amazon Q Developer에서 실제 사용

### Strands SDK 단점 ❌

1. **제어 부족**: 모델이 실행 순서 결정 (불확실)
2. **디버깅 어려움**: 모델 내부 동작 불투명
3. **비예측성**: 비용, 시간, 결과 일관성 낮음
4. **성숙도**: 매우 최신 (2개월), 커뮤니티 작음
5. **상태 관리**: 중간 결과 추출 어려움
6. **테스트**: E2E 위주, 유닛 테스트 복잡

---

## 권장 사항

### ❌ Strands 마이그레이션 권장하지 않음

**이유**:

1. **현재 시스템 특성과 불일치**
   - 순차적 의존성이 강한 워크플로우 (customer_info → data → analysis → synthesis)
   - 각 단계의 결과가 다음 단계의 정확한 입력이 됨
   - Strands의 자율성이 오히려 문제가 됨

2. **데이터 완결성 위험**
   - 현재: TypedDict로 필수 필드 보장
   - Strands: 모델이 임의로 필드 생략 가능
   - 비즈니스 크리티컬 데이터 누락 위험

3. **디버깅 복잡도 증가**
   - 1700라인을 300라인으로 줄이지만, 문제 발생 시 추적 어려움
   - 프로덕션 환경에서 재현 불가능한 버그 가능성

4. **프로덕션 리스크**
   - Strands 1.0 출시 2개월 (불안정)
   - 현재 LangGraph 시스템은 안정적으로 동작
   - 마이그레이션 후 예상치 못한 문제 발생 가능

---

## 대안: Hybrid Approach (추천)

### ✅ LangGraph 유지 + Strands 부분 도입

**전략**: 핵심 워크플로우는 LangGraph, 새 기능은 Strands 시도

**예시 1: Phase 2 Meeting Intelligence에 Strands 적용**
```python
# Phase 1 (Prospect Research): LangGraph 유지 (복잡한 순차 워크플로우)
# Phase 2 (Meeting Intelligence): Strands 도입 (자율적 대화 분석)

from strands_agents import Agent

meeting_analyst = Agent(
    name="MeetingIntelligenceAgent",
    instructions="""Analyze meeting logs in real-time.
    Generate strategic questions and technical qualification briefing.
    Adapt dynamically based on conversation flow.""",
    tools=[
        search_phase1_context,  # Query Phase 1 results
        analyze_technical_fit,
        generate_questions
    ],
    model_provider="bedrock",
    model="anthropic.claude-3-5-sonnet-20241022-v2:0"
)

# Simpler use case: 단일 에이전트, 덜 구조화된 데이터
result = meeting_analyst.run(meeting_logs)
```

**예시 2: 새로운 "Competitor Deep Dive" 기능에 Strands 사용**
```python
# 기존 시스템과 독립적인 새 기능
competitor_researcher = Agent(
    name="CompetitorDeepDive",
    instructions="Perform deep competitive analysis...",
    tools=[web_search, financial_data, news_analysis],
    model_provider="bedrock",
    model="anthropic.claude-3-5-sonnet-20241022-v2:0"
)

# 독립 실행, Phase 1 결과 보충
deep_dive_report = competitor_researcher.run(f"Analyze competitors of {company_name}")
```

---

## AWS Bedrock 마이그레이션과의 관계

### LangGraph + Bedrock (추천)

**장점**:
- ✅ 현재 코드 구조 유지
- ✅ OpenAI → Bedrock만 교체
- ✅ 안정적 마이그레이션

**코드 변경 최소화**:
```python
# Before
from langchain_openai import ChatOpenAI
llm = ChatOpenAI(model="gpt-5", temperature=0)

# After (한 줄 변경)
from langchain_aws import ChatBedrockConverse
llm = ChatBedrockConverse(
    model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    temperature=0,
    region_name="us-east-1"
)

# 나머지 1699 라인은 그대로!
```

### Strands + Bedrock

**장점**:
- ✅ 완전한 AWS 네이티브
- ✅ 자동 CloudWatch/X-Ray

**단점**:
- ❌ 전체 코드 재작성
- ❌ 불확실성 증가

---

## 실전 마이그레이션 로드맵 (만약 시도한다면)

### Phase 1: PoC (2주)

**목표**: Strands로 간단한 버전 구현 및 평가

```python
# 1. 최소 기능 구현
simple_orchestrator = Agent(
    instructions="Research company: basic info → industry → business",
    tools=[web_search, industry_agent, business_agent]
)

# 2. 테스트 실행
results = []
for company in ["삼성전자", "네이버", "카카오"]:
    result = simple_orchestrator.run(f"Research {company}")
    results.append(result)

# 3. 평가
- 실행 시간 비교 (LangGraph vs Strands)
- 결과 품질 비교
- 비용 비교
- 일관성 비교 (5회 반복 실행)
```

**성공 기준**:
- ✅ 결과 품질 ≥ 90% of LangGraph
- ✅ 실행 시간 < 120% of LangGraph
- ✅ 비용 < 150% of LangGraph
- ✅ 5회 실행 중 4회 이상 일관된 결과

**실패 시**: LangGraph 유지

### Phase 2: Parallel Running (1개월)

**목표**: 프로덕션과 병렬 실행으로 안정성 검증

```python
def research_company_dual(company_name: str):
    """Run both systems in parallel for comparison"""

    # LangGraph (기존)
    langgraph_result = langgraph_orchestrator.research_company(company_name)

    # Strands (신규)
    try:
        strands_result = strands_orchestrator.run(company_name)
    except Exception as e:
        logger.error(f"Strands failed: {e}")
        strands_result = None

    # 결과 비교 로깅
    compare_results(langgraph_result, strands_result)

    # 프로덕션은 LangGraph 사용
    return langgraph_result
```

**평가 지표**:
- Strands 성공률
- 결과 일치도
- 에러 발생률
- 성능 메트릭

### Phase 3: Gradual Rollout (1개월)

**목표**: 점진적 트래픽 전환

```
Week 1: 10% 트래픽 Strands
Week 2: 25% 트래픽 Strands
Week 3: 50% 트래픽 Strands
Week 4: 100% 트래픽 Strands (성공 시)
```

**롤백 조건**:
- 에러율 > 5%
- 평균 실행 시간 > 2x LangGraph
- 고객 불만 증가

---

## 최종 결론 및 권장사항

### 🎯 핵심 결론

**현재 DeepenClient 시스템에는 LangGraph가 더 적합합니다.**

### 구체적 권장사항

**1. Phase 1 (Prospect Research): LangGraph 유지 ✅**
- 이유: 복잡한 순차 의존성, 데이터 완결성 중요, 안정성 필수
- 변경: OpenAI → Bedrock만 교체

**2. Phase 2 (Meeting Intelligence): Strands 고려 가능 🤔**
- 이유: 덜 구조화된 대화 분석, 자율성 유리
- 방법: LangGraph와 병행 사용

**3. 새 기능 개발: Strands 시도 권장 ✅**
- 이유: 독립적 기능, 리스크 낮음
- 예시: Competitor Deep Dive, Market Trend Analysis

**4. 장기 전략: Hybrid Architecture 🏗️**
```
┌─────────────────────────────────────────────┐
│         DeepenClient Architecture           │
├─────────────────────────────────────────────┤
│ Phase 1: LangGraph (Complex Workflow)       │
│  → OpenAI → Bedrock (마이그레이션)          │
│  → StateGraph 유지                          │
│                                             │
│ Phase 2: Strands (Flexible Analysis)        │
│  → 새로 구현                                │
│  → Meeting intelligence, Q&A                │
│                                             │
│ New Features: Strands (Quick Development)   │
│  → 신규 기능은 Strands로 빠르게 개발        │
│  → 안정화 후 LangGraph 전환 여부 결정       │
└─────────────────────────────────────────────┘
```

---

## 코드 예제: 권장 아키텍처

### agents/prospect_research.py (LangGraph 유지)

```python
from langchain_aws import ChatBedrockConverse  # OpenAI → Bedrock만 변경
from langgraph.graph import StateGraph, END

class LLMManager:
    def __init__(self, model: str = "anthropic.claude-3-5-sonnet-20241022-v2:0"):
        # Bedrock 사용
        self.text_llm = ChatBedrockConverse(
            model=model,
            temperature=0,
            region_name="us-east-1"
        )

        self.json_llm = ChatBedrockConverse(
            model=model,
            temperature=0,
            region_name="us-east-1"
        )

# 나머지 코드는 그대로!
class ProspectResearchOrchestrator:
    def _build_workflow(self):
        workflow = StateGraph(ProspectResearchState)
        # ... 기존 그래프 구조 유지
```

### agents/meeting_intelligence_strands.py (신규 - Strands 사용)

```python
from strands_agents import Agent

# Phase 2는 Strands로 새로 구현
meeting_analyst = Agent(
    name="MeetingIntelligenceAgent",
    instructions="""Analyze meeting logs in real-time.
    Use Phase 1 prospect research context.
    Generate strategic questions dynamically.""",
    tools=[
        query_phase1_data,
        analyze_meeting_log,
        generate_questions,
        create_briefing
    ],
    model_provider="bedrock",
    model="anthropic.claude-3-5-sonnet-20241022-v2:0"
)

def analyze_meeting(meeting_logs: str, company_name: str):
    """Use Strands for flexible meeting analysis"""
    phase1_context = get_phase1_research(company_name)

    result = meeting_analyst.run(f"""
    Company: {company_name}
    Phase 1 Context: {phase1_context}
    Meeting Logs: {meeting_logs}

    Provide real-time analysis and strategic questions.
    """)

    return result
```

---

## 참고 자료

### LangGraph
- [Official Docs](https://python.langchain.com/docs/langgraph)
- [LangGraph with Bedrock](https://python.langchain.com/docs/integrations/providers/aws/)
- [Multi-Agent Tutorial](https://python.langchain.com/docs/tutorials/multi_agent/)

### Strands SDK
- [Official Docs](https://strandsagents.com/latest/)
- [AWS Blog Post](https://aws.amazon.com/blogs/opensource/introducing-strands-agents-1-0-production-ready-multi-agent-orchestration-made-simple/)
- [GitHub](https://github.com/strands-agents/sdk-python)
- [Technical Deep Dive](https://aws.amazon.com/blogs/machine-learning/strands-agents-sdk-a-technical-deep-dive-into-agent-architectures-and-observability/)

### Comparison Articles
- [Comparing 4 Agentic Frameworks (March 2025)](https://medium.com/@a.posoldova/comparing-4-agentic-frameworks-langgraph-crewai-autogen-and-strands-agents-b2d482691311)
- [LangGraph vs Strands Integration Example](https://aws.amazon.com/blogs/machine-learning/build-an-intelligent-financial-analysis-agent-with-langgraph-and-strands-agents/)

---

**최종 업데이트**: 2025-10-10
**작성자**: Claude (Anthropic)
**버전**: 1.0
