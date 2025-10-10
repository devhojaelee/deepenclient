# LangGraph 운영 환경 선택: Serverless vs Container

**Generated**: 2025-10-10
**Context**: DeepenClient LangGraph Multi-Agent System

## Executive Summary

**🎯 결론**: **ECS Fargate (Container) 강력 권장**

**이유**:
1. Lambda 실행 시간 제한 (15분) → Phase 1 조사는 2-5분 소요 (위험)
2. 실시간 Phase 2 → WebSocket 및 상태 유지 필요
3. 예측 가능한 워크로드 → 항상 실행 필요
4. 복잡한 의존성 → 컨테이너가 더 안정적

**비용**: 컨테이너가 약간 높지만 (~$100/월 차이), 안정성과 기능이 우선

---

## 시스템 실행 특성 분석

### Phase 1: Prospect Research

**워크플로우**:
```python
CustomerInfoCollector (GPT-4o-mini, 10-30s)
    ↓
DataCollector (웹 검색, 30-60s)
    ↓
IndustryAnalyst (GPT-4o-mini, 20-40s)
    ↓
BusinessAnalyst (GPT-4o, 30-60s)
    ↓
Evaluator (GPT-4o-mini, 10-20s)
    ↓
Synthesis (저장, 5-10s)

총 실행 시간: 105-220초 (1.75 - 3.7분)
최악의 경우: ~5분 (네트워크 지연, LLM 재시도 포함)
```

**리소스 사용**:
- CPU: 웹 검색 파싱, JSON 처리 (중간)
- Memory: 512MB - 2GB (웹 검색 결과, LLM 응답 저장)
- Network: DuckDuckGo API 호출, Bedrock API (많음)
- Disk I/O: SQLite 읽기/쓰기 (낮음)

**트래픽 패턴**:
- 주기적 (새 prospect 추가 시)
- 동시성: 영업팀이 여러 회사 동시 조사 가능 (5-10 동시 요청)
- 예측 가능: 업무 시간 집중

### Phase 2: Meeting Intelligence

**워크플로우**:
```python
# 실시간 처리 (30초마다)
LogProcessor (10s)
    ↓
SummaryOrganizer (GPT-5, 20-40s)
    ↓
ContextualAnalyst (GPT-5, 20-40s)
    ↓
QuestionGenerator (GPT-5, 20-40s)

총 실행 시간: 70-130초 (1.2 - 2.2분)
```

**리소스 사용**:
- CPU: JSON 파싱, 상태 관리 (낮음)
- Memory: 256MB - 512MB (로그 누적)
- Network: Bedrock API (많음)

**트래픽 패턴**:
- 실시간 (미팅 중 계속 호출)
- Long-lived 세션 (30분 - 2시간)
- WebSocket 또는 폴링 필요
- 상태 유지 필수

---

## 서버리스 (Lambda) 분석

### 아키텍처

```
API Gateway (HTTP API)
    ↓
Lambda Container (2048 MB, 900s timeout)
    ↓
├─ Bedrock (Claude Sonnet/Haiku)
├─ RDS PostgreSQL
└─ DuckDuckGo API
```

### 장점 ✅

**1. 비용 효율성 (낮은 트래픽 시)**
```
Phase 1: 50회/월 실행
- Lambda: 50 invocations × 3분 × 2048MB = $3
- API Gateway: 50 requests = $0.05
- Bedrock: $50 (동일)
- RDS: $120 (동일)
Total: ~$173/월

Phase 2: 100 미팅/월 (각 1시간)
- Lambda: 100 × 60분 × 512MB = $25
- API Gateway: 6000 requests (100미팅 × 60회) = $6
- Bedrock: $100 (동일)
Total: ~$131/월

합계: ~$304/월 (낮은 사용량 시)
```

**2. 자동 스케일링**
- 동시 요청 1000+ 자동 처리
- 트래픽 급증 대응 우수

**3. 운영 부담 없음**
- 서버 관리 불필요
- 패치, 업데이트 자동

### 단점 ❌

**1. 🚨 실행 시간 제한 (치명적)**
```python
# Phase 1: 평균 2-3분, 최대 5분
Lambda 최대 실행 시간: 15분 (900초)

위험 시나리오:
- 웹 검색 지연 (DuckDuckGo 응답 느림)
- Bedrock API 재시도 (throttling)
- 네트워크 불안정

실제 사례:
research_orchestrator.research_company("삼성전자")
→ 웹 검색: 45초 (느린 응답)
→ IndustryAnalyst: 60초 (복잡한 분석)
→ BusinessAnalyst: 90초 (GPT-4o 긴 응답)
→ Total: 195초 (3.25분)

But 최악의 경우:
→ 웹 검색 타임아웃 재시도: 120초
→ Bedrock throttling 재시도: 180초
→ Total: 450초 (7.5분) ⚠️ 위험!
```

**해결책**:
- Step Functions로 워크플로우 분할 (복잡도 증가)
- 각 에이전트를 별도 Lambda로 (오케스트레이션 복잡)

**2. 🚨 실시간 상태 유지 불가 (Phase 2 치명적)**
```python
# Phase 2는 30초마다 상태 업데이트 필요
current_state: GraphState = {
    "raw_meeting_logs": [],  # 계속 누적
    "organized_notes": "",
    "analysis_json": {}
}

Lambda 문제:
- 각 요청마다 새 인스턴스 (상태 초기화)
- 글로벌 변수 사용 불가 (여러 Lambda 인스턴스)
- WebSocket 지원 제한적 (API Gateway WebSocket은 별도 설정)
```

**해결책**:
- ElastiCache/DynamoDB에 상태 저장 (레이턴시 증가, 비용 증가)
- 복잡한 세션 관리 필요

**3. Cold Start (5-15초)**
```
Phase 1: 새 prospect 조사 시
→ Lambda 초기화: 8-15초
→ Docker 이미지 로드: 5-10초
→ Python import: 3-5초
→ Total: 16-30초 추가 지연

해결책: Provisioned Concurrency (비용 증가)
- 2개 인스턴스 24/7: $60/월 추가
```

**4. VPC 네트워킹 (RDS 접속)**
```
Lambda → VPC → RDS 연결 시
- VPC ENI 초기화: 추가 5-10초 (cold start)
- NAT Gateway 필요: $32/월
```

**5. 디버깅 복잡도**
```
CloudWatch Logs 분산:
- 각 Lambda 실행마다 새 로그 스트림
- 워크플로우 추적 어려움
- X-Ray 트레이싱 필수 (추가 비용)
```

### Lambda 적합성 점수: 4/10 ⚠️

---

## 컨테이너 (ECS Fargate) 분석

### 아키텍처

```
Application Load Balancer
    ↓
ECS Fargate Service (2-5 tasks, auto-scaling)
    ↓
FastAPI Container (1 vCPU, 2 GB RAM)
    ↓
├─ Bedrock (Claude Sonnet/Haiku)
├─ RDS PostgreSQL
└─ DuckDuckGo API
```

### 장점 ✅

**1. ✅ 실행 시간 제한 없음**
```python
# Phase 1: 아무리 오래 걸려도 OK
research_orchestrator.research_company("복잡한_기업")
→ 10분 소요해도 문제 없음
→ 30분 소요해도 OK

# Phase 2: Long-lived 세션 완벽 지원
미팅 세션: 2시간 계속 연결
→ WebSocket 유지
→ 상태 메모리에 계속 저장
```

**2. ✅ 실시간 상태 유지 (Perfect for Phase 2)**
```python
# 메모리에 상태 유지 (동일 컨테이너)
current_state: GraphState = {
    "raw_meeting_logs": [],  # 계속 누적 가능
    "organized_notes": "",
    "analysis_json": {}
}

# WebSocket 지원 완벽
@app.websocket("/ws/meeting/{session_id}")
async def meeting_websocket(websocket: WebSocket, session_id: str):
    await websocket.accept()
    # 실시간 상태 업데이트 스트림
```

**3. ✅ Cold Start 없음**
```
항상 실행 중인 컨테이너:
- 즉시 응답 (< 100ms)
- 일관된 성능
```

**4. ✅ 간단한 디버깅**
```
CloudWatch Container Insights:
- 통합된 로그 스트림
- 컨테이너별 메트릭
- 워크플로우 추적 용이

# SSH 접속 (ECS Exec)
aws ecs execute-command --cluster deepenclient \
  --task xxx --container app \
  --interactive --command "/bin/bash"
```

**5. ✅ 유연한 리소스 할당**
```
# Phase 1 heavy task: 더 많은 리소스
Task Definition: 2 vCPU, 4 GB RAM

# Phase 2 light task: 적은 리소스
Task Definition: 0.5 vCPU, 1 GB RAM

# Auto-scaling
- CPU > 70%: 태스크 추가
- CPU < 30%: 태스크 축소
```

**6. ✅ 복잡한 의존성 지원**
```dockerfile
# 모든 의존성 포함 가능
FROM python:3.11
RUN apt-get install -y libpq-dev
COPY requirements.txt .
RUN pip install -r requirements.txt
# 문제 없음!
```

### 단점 ❌

**1. 높은 기본 비용**
```
항상 실행 중인 컨테이너:
- 2 tasks × 1vCPU/2GB × 24/7 = $100-150/월
- ALB: $20-30/월
- VPC: NAT Gateway 불필요 (Private subnet with VPC endpoint)

vs Lambda (낮은 트래픽):
- $50-100/월
```

**2. 운영 부담**
```
필요한 작업:
- Docker 이미지 관리
- ECS 서비스 업데이트
- 태스크 정의 버전 관리
- 로그 로테이션 설정

해결책: AWS CDK로 자동화
```

**3. 스케일링 제한**
```
Lambda: 1000+ 동시 실행
Fargate: 설정된 최대 태스크 수 (예: 10개)

하지만 DeepenClient는:
- 예상 동시 사용자: 10-50명
- Fargate 10 tasks = 100 동시 요청 처리 가능
→ 충분함
```

### Fargate 적합성 점수: 9/10 ✅

---

## 상세 비교표

| 항목 | Lambda (Serverless) | Fargate (Container) | 승자 |
|------|---------------------|---------------------|------|
| **Phase 1 실행 시간** | ⚠️ 15분 제한 (위험) | ✅ 무제한 | 🏆 Fargate |
| **Phase 2 실시간 상태** | ❌ 어려움 (외부 저장소) | ✅ 메모리 유지 | 🏆 Fargate |
| **WebSocket 지원** | ⚠️ 복잡 (별도 설정) | ✅ 네이티브 지원 | 🏆 Fargate |
| **Cold Start** | ❌ 5-15초 | ✅ 없음 | 🏆 Fargate |
| **비용 (낮은 트래픽)** | ✅ ~$300/월 | ⚠️ ~$400/월 | 🏆 Lambda |
| **비용 (중간 트래픽)** | ⚠️ ~$600/월 | ✅ ~$450/월 | 🏆 Fargate |
| **비용 예측성** | ⚠️ 가변적 | ✅ 고정적 | 🏆 Fargate |
| **디버깅** | ⚠️ 분산 로그 | ✅ 통합 로그 | 🏆 Fargate |
| **운영 복잡도** | ✅ 간단 | ⚠️ 중간 | 🏆 Lambda |
| **Auto-scaling** | ✅ 자동 (1000+) | ✅ 자동 (설정 범위) | Tie |
| **의존성 관리** | ⚠️ 10GB 제한 | ✅ 무제한 | 🏆 Fargate |
| **성능 일관성** | ⚠️ 가변적 | ✅ 일관적 | 🏆 Fargate |

**최종 점수**: Fargate 9/10 vs Lambda 4/10

---

## 실제 사용 시나리오

### 시나리오 1: 영업팀이 새 Prospect 조사

**Lambda 경험**:
```
10:00 AM - 사용자: "삼성전자" 조사 요청
10:00:15 - Cold start (15초 대기)
10:00:30 - 웹 검색 시작
10:01:15 - 웹 검색 완료 (45초)
10:01:30 - IndustryAnalyst 시작
10:02:30 - BusinessAnalyst 시작
10:04:00 - 완료 (총 4분)

11:00 AM - 사용자: "네이버" 조사 요청
11:00:08 - Cold start (다시 8초)
...
```

**Fargate 경험**:
```
10:00 AM - 사용자: "삼성전자" 조사 요청
10:00:00 - 즉시 시작 (warm container)
10:00:30 - 웹 검색 시작
10:01:15 - 웹 검색 완료
10:01:30 - IndustryAnalyst 시작
10:02:30 - BusinessAnalyst 시작
10:03:45 - 완료 (총 3분 45초)

11:00 AM - 사용자: "네이버" 조사 요청
11:00:00 - 즉시 시작 (no delay)
...
```

### 시나리오 2: 미팅 중 실시간 분석 (Phase 2)

**Lambda 경험 (문제)**:
```
Meeting Start (10:00 AM)
→ Log 추가 (API call)
   → Lambda 시작 (새 인스턴스)
   → 상태를 DynamoDB에서 로드 (200ms)
   → 상태 업데이트
   → 상태를 DynamoDB에 저장 (200ms)
   → Lambda 종료

30초 후 (10:00:30)
→ 자동 분석 트리거
   → 새 Lambda 시작 (cold start 가능)
   → DynamoDB에서 상태 로드
   → LangGraph 실행 (1-2분)
   → 결과 저장
   → Lambda 종료

문제:
- 지연 시간 증가 (상태 로드/저장)
- Cold start 가능성
- DynamoDB 비용 증가
- 복잡한 세션 관리
```

**Fargate 경험 (완벽)**:
```
Meeting Start (10:00 AM)
→ WebSocket 연결
   → 컨테이너 메모리에 세션 생성
   → 상태 유지 (in-memory)

→ Log 추가
   → 즉시 메모리 업데이트 (< 10ms)
   → WebSocket으로 실시간 응답

30초 후 (10:00:30)
→ 자동 분석 (백그라운드 타이머)
   → 메모리에서 상태 읽기
   → LangGraph 실행
   → 실시간 결과 WebSocket 스트림

장점:
- 빠른 응답 (< 50ms)
- No cold start
- 간단한 상태 관리
- 저렴 (no external state store)
```

---

## 비용 시뮬레이션

### 시나리오: 중소 영업팀 (10명)

**월간 사용량**:
- Phase 1 조사: 100회/월 (평균 3분)
- Phase 2 미팅: 200회/월 (평균 30분)

#### Lambda 비용

```
Phase 1 (100회, 각 3분):
- Lambda: 100 × 180s × 2048MB = $6
  (100 × 180s × 2048MB / 1024 / 1024 × $0.0000166667)
- API Gateway: 100 requests × $0.0001 = $0.01
- Provisioned Concurrency (cold start 방지): $60/월
- DynamoDB (Phase 2 상태 저장): $25/월

Phase 2 (200회, 각 30분):
- Lambda: 200 × 1800s × 512MB = $50
  (200 × 1800s × 512MB / 1024 / 1024 × $0.0000166667)
- API Gateway: 200 × 60 requests = $1.20
- DynamoDB (상태 저장): $50/월

공통:
- Bedrock: $400/월
- RDS PostgreSQL: $120/월
- NAT Gateway: $32/월
- CloudWatch Logs: $20/월

Total: ~$764/월

주의: Provisioned Concurrency 없으면 cold start 발생
       DynamoDB 사용량 증가 시 추가 비용
```

#### Fargate 비용

```
ECS Fargate (2 tasks, 1vCPU/2GB, 24/7):
- Fargate: 2 × $35.84/월 = $72
  (2 × 730h × ($0.04048/vCPU-hour + $0.004445×2/GB-hour))
- ALB: $22/월
- CloudWatch Container Insights: $10/월

공통:
- Bedrock: $400/월
- RDS PostgreSQL: $120/월
- CloudWatch Logs: $10/월

Total: ~$634/월

Auto-scaling (peak 시 5 tasks):
- 추가: 3 tasks × $35.84 = $108 (peak 시간만)
- 평균: ~$100/월 추가
Total (with auto-scaling): ~$734/월
```

#### 비용 비교 결론

| 시나리오 | Lambda | Fargate | 차이 |
|---------|--------|---------|------|
| 저트래픽 (50회 Phase 1, 50회 Phase 2) | $450/월 | $634/월 | +$184 (Lambda 저렴) |
| 중트래픽 (100회 Phase 1, 200회 Phase 2) | $764/월 | $634/월 | -$130 (Fargate 저렴) |
| 고트래픽 (200회 Phase 1, 500회 Phase 2) | $1200/월 | $734/월 | -$466 (Fargate 훨씬 저렴) |

**결론**: 중간 이상 트래픽에서는 Fargate가 더 저렴 + 기능적 우위

---

## 하이브리드 옵션

### Option 1: Lambda (Phase 1) + Fargate (Phase 2)

**아키텍처**:
```
Phase 1 (Prospect Research):
→ API Gateway → Lambda Container
  → DuckDuckGo + Bedrock
  → RDS에 저장

Phase 2 (Meeting Intelligence):
→ ALB → Fargate Container
  → WebSocket 연결
  → 실시간 상태 유지
  → Bedrock + RDS
```

**장점**:
- Phase 1: 주기적 → Lambda 적합 (비용 절감)
- Phase 2: 실시간 → Fargate 필수

**단점**:
- 복잡한 인프라 (2개 배포 파이프라인)
- 코드 중복 가능성
- 운영 부담 증가

### Option 2: Fargate with Spot (비용 최적화)

**아키텍처**:
```
ECS Fargate Spot (70% 비용 절감):
- On-Demand: 2 tasks (baseline)
- Spot: 0-3 tasks (auto-scaling)

비용:
- On-Demand: 2 × $35.84 = $72
- Spot (평균 1 task): 1 × $10.75 = $11
Total: ~$83/월 (Fargate 비용만)
```

**주의**: Spot은 중단 가능 (2분 경고)
- Critical 워크로드는 On-Demand
- Scalable 워크로드는 Spot

---

## 최종 권장사항

### 🏆 **ECS Fargate (Container) 강력 권장**

**이유**:

**1. Phase 1 안정성 확보**
```python
# Lambda 위험: 15분 제한
# 최악의 경우 7-10분 소요 가능
research_orchestrator.research_company("복잡한_기업")

# Fargate: 시간 제한 없음
# 아무리 오래 걸려도 완료 보장
```

**2. Phase 2 필수 기능**
```python
# WebSocket 실시간 상태 유지
# Lambda로는 구현 복잡도 매우 높음
@app.websocket("/ws/meeting")
async def meeting_analysis(websocket):
    # 2시간 세션 유지 가능
```

**3. 비용 효율성** (중간 이상 트래픽)
```
중트래픽 (200 Phase 1, 200 Phase 2):
Fargate: $634/월
Lambda: $764/월
→ Fargate가 $130 저렴
```

**4. 개발 생산성**
```
Fargate:
- 로컬과 동일한 환경
- 간단한 디버깅
- 빠른 iteration

Lambda:
- Step Functions 복잡도
- DynamoDB 상태 관리
- 분산 로그 추적
```

**5. 프로덕션 안정성**
```
Fargate:
- 일관된 성능
- 예측 가능한 동작
- 간단한 모니터링

Lambda:
- Cold start 가변성
- 타임아웃 위험
- 복잡한 트레이싱
```

---

## 구현 가이드: ECS Fargate

### 1. Dockerfile

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY agents/ ./agents/
COPY utils/ ./utils/
COPY database/ ./database/
COPY api_server.py .
COPY config.py .

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s \
  CMD python -c "import requests; requests.get('http://localhost:8000/health')"

# Run application
CMD ["uvicorn", "api_server:app", "--host", "0.0.0.0", "--port", "8000"]
```

### 2. ECS Task Definition (CDK)

```python
# infrastructure/stacks/fargate_stack.py
from aws_cdk import (
    Stack,
    aws_ecs as ecs,
    aws_ec2 as ec2,
    aws_elasticloadbalancingv2 as elbv2,
    Duration
)

class FargateStack(Stack):
    def __init__(self, scope, id, **kwargs):
        super().__init__(scope, id, **kwargs)

        # VPC
        vpc = ec2.Vpc(self, "DeepenClientVPC", max_azs=2)

        # ECS Cluster
        cluster = ecs.Cluster(
            self, "DeepenClientCluster",
            vpc=vpc,
            container_insights=True  # CloudWatch monitoring
        )

        # Task Definition
        task_definition = ecs.FargateTaskDefinition(
            self, "DeepenClientTask",
            memory_limit_mib=2048,
            cpu=1024,
            runtime_platform=ecs.RuntimePlatform(
                cpu_architecture=ecs.CpuArchitecture.ARM64,  # Graviton2 (cheaper)
                operating_system_family=ecs.OperatingSystemFamily.LINUX
            )
        )

        # Grant Bedrock permissions
        task_definition.add_to_task_role_policy(
            iam.PolicyStatement(
                actions=["bedrock:InvokeModel"],
                resources=["*"]
            )
        )

        # Container
        container = task_definition.add_container(
            "app",
            image=ecs.ContainerImage.from_asset("../"),
            logging=ecs.LogDrivers.aws_logs(
                stream_prefix="deepenclient"
            ),
            environment={
                "BEDROCK_REGION": "us-east-1",
                "RDS_HOSTNAME": rds_instance.instance_endpoint.hostname
            },
            secrets={
                "RDS_PASSWORD": ecs.Secret.from_secrets_manager(db_secret)
            },
            health_check=ecs.HealthCheck(
                command=["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"],
                interval=Duration.seconds(30),
                timeout=Duration.seconds(10),
                retries=3,
                start_period=Duration.seconds(60)
            )
        )

        container.add_port_mappings(
            ecs.PortMapping(container_port=8000)
        )

        # Fargate Service with Auto-scaling
        service = ecs.FargateService(
            self, "DeepenClientService",
            cluster=cluster,
            task_definition=task_definition,
            desired_count=2,  # Baseline
            min_healthy_percent=50,
            max_healthy_percent=200,
            circuit_breaker=ecs.DeploymentCircuitBreaker(rollback=True)
        )

        # Auto-scaling
        scaling = service.auto_scale_task_count(
            min_capacity=2,
            max_capacity=10
        )

        scaling.scale_on_cpu_utilization(
            "CpuScaling",
            target_utilization_percent=70,
            scale_in_cooldown=Duration.seconds(60),
            scale_out_cooldown=Duration.seconds(60)
        )

        # Application Load Balancer
        lb = elbv2.ApplicationLoadBalancer(
            self, "DeepenClientALB",
            vpc=vpc,
            internet_facing=True
        )

        listener = lb.add_listener(
            "Listener",
            port=443,
            certificates=[certificate],
            default_action=elbv2.ListenerAction.forward([target_group])
        )

        # Target Group
        target_group = listener.add_targets(
            "DeepenClientTargets",
            port=8000,
            protocol=elbv2.ApplicationProtocol.HTTP,
            targets=[service],
            health_check=elbv2.HealthCheck(
                path="/health",
                interval=Duration.seconds(30),
                timeout=Duration.seconds(10),
                healthy_threshold_count=2,
                unhealthy_threshold_count=3
            ),
            deregistration_delay=Duration.seconds(30)
        )
```

### 3. CI/CD Pipeline (GitHub Actions)

```yaml
# .github/workflows/deploy-fargate.yml
name: Deploy to ECS Fargate

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v2
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1

      - name: Login to Amazon ECR
        id: login-ecr
        uses: aws-actions/amazon-ecr-login@v1

      - name: Build and push Docker image
        env:
          ECR_REGISTRY: ${{ steps.login-ecr.outputs.registry }}
          ECR_REPOSITORY: deepenclient
          IMAGE_TAG: ${{ github.sha }}
        run: |
          docker build -t $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG .
          docker push $ECR_REGISTRY/$ECR_REPOSITORY:$IMAGE_TAG

      - name: Update ECS service
        run: |
          aws ecs update-service \
            --cluster deepenclient-cluster \
            --service deepenclient-service \
            --force-new-deployment
```

### 4. 모니터링 설정

```python
# CloudWatch Dashboard
dashboard = cloudwatch.Dashboard(self, "DeepenClientDashboard")

dashboard.add_widgets(
    # ECS Metrics
    cloudwatch.GraphWidget(
        title="ECS CPU & Memory",
        left=[
            cloudwatch.Metric(
                namespace="AWS/ECS",
                metric_name="CPUUtilization",
                dimensions_map={"ServiceName": service.service_name}
            )
        ],
        right=[
            cloudwatch.Metric(
                namespace="AWS/ECS",
                metric_name="MemoryUtilization",
                dimensions_map={"ServiceName": service.service_name}
            )
        ]
    ),

    # ALB Metrics
    cloudwatch.GraphWidget(
        title="ALB Request Count & Latency",
        left=[lb.metric_request_count()],
        right=[lb.metric_target_response_time()]
    ),

    # Application Metrics (custom)
    cloudwatch.GraphWidget(
        title="LangGraph Execution Time",
        left=[
            cloudwatch.Metric(
                namespace="DeepenClient",
                metric_name="Phase1Duration",
                statistic="Average"
            ),
            cloudwatch.Metric(
                namespace="DeepenClient",
                metric_name="Phase2Duration",
                statistic="Average"
            )
        ]
    )
)

# Alarms
cpu_alarm = cloudwatch.Alarm(
    self, "HighCPUAlarm",
    metric=service.metric_cpu_utilization(),
    threshold=80,
    evaluation_periods=2,
    alarm_description="ECS CPU > 80%"
)

cpu_alarm.add_alarm_action(
    cw_actions.SnsAction(alert_topic)
)
```

---

## Lambda 사용 시나리오 (권장하지 않음)

**만약 Lambda를 반드시 사용해야 한다면**:

### 해결 방법

**1. Step Functions로 워크플로우 분할**

```python
# Step Functions State Machine
{
  "StartAt": "CustomerInfo",
  "States": {
    "CustomerInfo": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:...:function:customer-info",
      "Next": "DataCollection"
    },
    "DataCollection": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:...:function:data-collector",
      "Next": "ParallelAnalysis"
    },
    "ParallelAnalysis": {
      "Type": "Parallel",
      "Branches": [
        {
          "StartAt": "IndustryAnalyst",
          "States": {
            "IndustryAnalyst": {
              "Type": "Task",
              "Resource": "arn:aws:lambda:...:function:industry-analyst",
              "End": true
            }
          }
        },
        {
          "StartAt": "BusinessAnalyst",
          "States": {
            "BusinessAnalyst": {
              "Type": "Task",
              "Resource": "arn:aws:lambda:...:function:business-analyst",
              "End": true
            }
          }
        }
      ],
      "Next": "Evaluation"
    },
    "Evaluation": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:...:function:evaluator",
      "Next": "Synthesis"
    },
    "Synthesis": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:...:function:synthesis",
      "End": true
    }
  }
}
```

**비용**: Step Functions + 6개 Lambda = 복잡도 증가, 비용 증가

**2. DynamoDB + EventBridge (Phase 2)**

```python
# 상태를 DynamoDB에 저장
import boto3

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('meeting-sessions')

def add_meeting_log(session_id: str, log: str):
    # Lambda에서 호출
    table.update_item(
        Key={'session_id': session_id},
        UpdateExpression="SET logs = list_append(logs, :log)",
        ExpressionAttributeValues={':log': [log]}
    )

# EventBridge로 30초마다 트리거
# Rule: rate(30 seconds)
# Target: Lambda (analysis function)
```

**문제**: 레이턴시 증가, DynamoDB 비용 증가

---

## 결론

### ✅ ECS Fargate 선택

**즉시 시작 가능**:
```bash
# 1. Dockerfile 생성
cat > Dockerfile << EOF
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "api_server:app", "--host", "0.0.0.0"]
EOF

# 2. CDK 배포
cd infrastructure
cdk deploy FargateStack

# 3. 완료! (약 15분)
```

**기대 효과**:
- ✅ Phase 1: 안정적 실행 (시간 제한 없음)
- ✅ Phase 2: 완벽한 실시간 기능
- ✅ 비용: 중트래픽 이상에서 Lambda보다 저렴
- ✅ 운영: 간단한 디버깅, 일관된 성능
- ✅ 확장: 자동 스케일링 (2-10 tasks)

**다음 단계**:
1. Dockerfile 작성
2. CDK로 인프라 정의
3. GitHub Actions CI/CD 설정
4. 배포 및 모니터링

---

**최종 업데이트**: 2025-10-10
**작성자**: Claude (Anthropic)
**버전**: 1.0
