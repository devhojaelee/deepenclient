"""
DeepenClient Web API Server
FastAPI server that provides REST API endpoints for the web frontend
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import json
import uuid
import os
from datetime import datetime
import asyncio
from threading import Lock
from dotenv import load_dotenv

# Load environment variables first
load_dotenv()

# Import from refactored agents
from agents.meeting_intelligence import (
    GraphState,
    DeepenClientAgent,
    set_company_context,
    load_phase1_context
)
from agents.prospect_research import research_prospect, ProspectResearchOrchestrator
from database.models import MeetingSession, init_database

app = FastAPI(title="DeepenClient API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",  # React dev server default
        "http://localhost:5173",  # Vite dev server
        "http://hojaelee.com:20000",  # External domain (port forwarded)
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state management
class SessionState:
    def __init__(self):
        self.meeting_logs: List[Dict] = []
        self.organized_notes: str = ""
        self.analysis_json: str = "{}"
        self.last_analysis: Optional[Dict] = None
        self.session_id: str = str(uuid.uuid4())
        self.created_at: datetime = datetime.now()
        # Phase 1 integration fields
        self.company_name: str = ""
        self.phase1_context: Dict[str, Any] = {}
        self.last_processed_count: int = 0
        self.lock = Lock()
        # Real-time progress tracking
        self.progress_updates: List[Dict[str, Any]] = []
        self.current_status: str = "대기 중"
        self.research_progress: Dict[str, Any] = {}

# Initialize database
try:
    init_database()
    print("✅ Database initialized successfully")
except Exception as e:
    print(f"❌ Database initialization failed: {e}")

# Session storage
sessions: Dict[str, SessionState] = {}
current_session_id: str = str(uuid.uuid4())
sessions[current_session_id] = SessionState()

# Helper function to save session data to database
def save_session_to_db(session_id: str) -> None:
    """Save current session data to database"""
    if session_id not in sessions:
        return

    session = sessions[session_id]
    try:
        MeetingSession.create_or_update_session(
            session_id=session_id,
            meeting_logs=session.meeting_logs,
            meeting_summary=session.organized_notes,
            captured_context=json.loads(session.analysis_json) if session.analysis_json != "{}" else {},
            strategic_questions=session.last_analysis.get('strategic_questions', []) if session.last_analysis else []
        )
    except Exception as e:
        print(f"❌ Failed to save session to database: {e}")

# Helper function to load session data from database
def load_session_from_db(session_id: str) -> None:
    """Load session data from database"""
    try:
        data = MeetingSession.get_session(session_id)
        if data and session_id in sessions:
            session = sessions[session_id]
            session.meeting_logs = data['meeting_logs']
            session.organized_notes = data['meeting_summary']
            session.analysis_json = json.dumps(data['captured_context'])
            if data['strategic_questions']:
                session.last_analysis = {'strategic_questions': data['strategic_questions']}
            print(f"✅ Loaded session data for {session_id}")
        else:
            print(f"ℹ️  No saved data found for session {session_id}")
    except Exception as e:
        print(f"❌ Failed to load session from database: {e}")

# Global progress tracking functions
def update_research_progress(company_name: str, status: str, details: str = "", keywords: List[str] = None):
    """Update research progress for real-time display"""
    session = sessions[current_session_id]

    progress_update = {
        "timestamp": datetime.now().isoformat(),
        "status": status,
        "details": details,
        "keywords": keywords or [],
        "company_name": company_name
    }

    with session.lock:
        session.progress_updates.append(progress_update)
        session.current_status = status
        # Keep only last 20 updates to prevent memory issues
        if len(session.progress_updates) > 20:
            session.progress_updates = session.progress_updates[-20:]

def get_current_progress():
    """Get current research progress"""
    session = sessions[current_session_id]
    with session.lock:
        return {
            "current_status": session.current_status,
            "recent_updates": session.progress_updates[-10:],  # Last 10 updates
            "total_updates": len(session.progress_updates)
        }

# Pydantic models for API
class MeetingLogRequest(BaseModel):
    content: str

class MeetingLogResponse(BaseModel):
    id: str
    content: str
    timestamp: str
    session_id: str

class SummaryResponse(BaseModel):
    organized_notes: str
    last_updated: str
    logs_count: int

class QuestionsResponse(BaseModel):
    questions: List[str]
    analysis: Optional[Dict[str, Any]] = None
    generated_at: str

# Phase 1 Prospect Research Models
class CompanyInfoRequest(BaseModel):
    company_name: str
    website: Optional[str] = ""
    industry: Optional[str] = ""
    location: Optional[str] = ""
    stock_code: Optional[str] = ""
    company_type: Optional[str] = ""
    ceo: Optional[str] = ""
    additional_info: Optional[str] = ""

class ProspectResearchResponse(BaseModel):
    company_name: str
    customer_info: Optional[Dict[str, Any]] = None
    raw_web_data: Optional[Dict[str, Any]] = None
    processed_web_data: Optional[Dict[str, Any]] = None
    industry_analysis: Optional[Dict[str, Any]] = None
    business_analysis: Optional[Dict[str, Any]] = None
    evaluation_result: Optional[Dict[str, Any]] = None
    final_report: Optional[Dict[str, Any]] = None
    error_messages: List[str] = []
    research_status: str = "completed"

# Initialize DeepenClient Agent with error handling
try:
    agent = DeepenClientAgent()
    print("✅ DeepenClient Agent initialized successfully")
except Exception as e:
    print(f"❌ Failed to initialize DeepenClient Agent: {e}")
    print(f"🔍 OpenAI API Key present: {'OPENAI_API_KEY' in os.environ}")
    raise

# Initialize Prospect Research Orchestrator for Phase 1
try:
    prospect_orchestrator = ProspectResearchOrchestrator()
    print("✅ Prospect Research Orchestrator initialized successfully")
except Exception as e:
    print(f"❌ Failed to initialize Prospect Research Orchestrator: {e}")
    raise

@app.get("/")
@app.options("/")
async def root():
    return {"message": "DeepenClient API is running", "session_id": current_session_id}

@app.get("/api/session/{session_id}")
async def get_session_data(session_id: str):
    """Load session data from database and restore to current session"""
    print(f"📂 [API] GET /api/session/{session_id} - Loading session data")
    try:
        global current_session_id

        # Load data from database
        data = MeetingSession.get_session(session_id)
        if not data:
            return {"error": "Session not found", "session_id": session_id}

        # Create new session if it doesn't exist
        if session_id not in sessions:
            sessions[session_id] = SessionState()

        # Update current session ID
        current_session_id = session_id
        session = sessions[current_session_id]

        # Restore session state from database
        with session.lock:
            session.meeting_logs = data['meeting_logs']
            session.organized_notes = data['meeting_summary']
            session.analysis_json = json.dumps(data['captured_context']) if data['captured_context'] else "{}"
            if data['strategic_questions']:
                session.last_analysis = {'strategic_questions': data['strategic_questions']}

            # Restore agent state
            for log_entry in session.meeting_logs:
                agent.add_meeting_log(log_entry['content'])

        print(f"✅ Session {session_id} restored: {len(data['meeting_logs'])} logs, summary length: {len(data['meeting_summary'])}")

        return {
            "session_id": session_id,
            "meeting_logs": data['meeting_logs'],
            "meeting_summary": data['meeting_summary'],
            "captured_context": data['captured_context'],
            "strategic_questions": data['strategic_questions'],
            "restored": True
        }

    except Exception as e:
        print(f"❌ Failed to load session {session_id}: {e}")
        return {"error": str(e), "session_id": session_id}

@app.get("/api/sessions")
async def list_sessions():
    """List all available sessions"""
    try:
        sessions_list = MeetingSession.get_all_sessions()
        return {"sessions": sessions_list}
    except Exception as e:
        return {"error": str(e), "sessions": []}

@app.post("/api/meeting-logs", response_model=MeetingLogResponse)
async def add_meeting_log(log_request: MeetingLogRequest):
    """Add a new meeting log entry"""
    print(f"🚀 [API] POST /api/meeting-logs")
    print(f"📝 내용: {log_request.content[:100]}{'...' if len(log_request.content) > 100 else ''}")
    print(f"📊 현재 세션: {current_session_id}")
    try:
        session = sessions[current_session_id]
        print(f"📝 Session logs before: {len(session.meeting_logs)}")

        with session.lock:
            log_entry = {
                "id": str(uuid.uuid4()),
                "content": log_request.content,
                "timestamp": datetime.now().isoformat(),
                "session_id": current_session_id
            }

            session.meeting_logs.append(log_entry)
            print(f"📝 Session logs after: {len(session.meeting_logs)}")

            # Update global agent state
            agent.add_meeting_log(log_request.content)
            print(f"✅ Agent state updated")

            # Reset processing state to trigger reprocessing
            session.organized_notes = ""
            session.last_processed_count = 0

        # Save to database after updating session
        save_session_to_db(current_session_id)

        return MeetingLogResponse(**log_entry)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/meeting-logs")
async def get_meeting_logs():
    """Get all meeting logs for current session"""
    print(f"📋 [API] GET /api/meeting-logs - 미팅 로그 조회")
    try:
        session = sessions[current_session_id]
        print(f"📊 반환할 로그 개수: {len(session.meeting_logs)}")
        return {"logs": session.meeting_logs, "session_id": current_session_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/summary", response_model=SummaryResponse)
async def get_meeting_summary():
    """Get organized meeting summary"""
    print(f"📄 [API] GET /api/summary - 미팅 요약 조회")
    try:
        session = sessions[current_session_id]
        
        if not session.meeting_logs:
            print(f"📋 미팅 로그가 없음 - 기본 메시지 반환")
            return SummaryResponse(
                organized_notes="아직 미팅 로그가 없습니다.",
                last_updated=datetime.now().isoformat(),
                logs_count=0
            )
        
        # Get current state without blocking processing
        current_state = agent.get_current_state()
        
        organized_notes = current_state.get("organized_notes", "")
        if not organized_notes:
            # Show appropriate message based on log count and processing state
            logs_count = len(session.meeting_logs)
            if logs_count < 3:
                organized_notes = f"충분한 미팅 로그를 쌓기 위해 설정된 시간 후에 요약이 시작됩니다. (현재: {logs_count}개)"
            else:
                organized_notes = f"{logs_count}개의 미팅 로그를 처리 중입니다..."

        print(f"📊 로그 개수: {len(session.meeting_logs)}, 요약 길이: {len(organized_notes) if organized_notes else 0}")
        
        return SummaryResponse(
            organized_notes=organized_notes,
            last_updated=datetime.now().isoformat(),
            logs_count=len(session.meeting_logs)
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/trigger-analysis")
async def trigger_analysis():
    """Manually trigger meeting analysis"""
    try:
        session = sessions[current_session_id]
        
        if not session.meeting_logs:
            raise HTTPException(status_code=400, detail="No meeting logs to analyze")
        
        # Trigger agent processing
        result = agent.process_meeting_logs()
        
        with session.lock:
            session.organized_notes = result.get("organized_notes", "")
            session.analysis_json = result.get("analysis_json", "{}")
            
            try:
                session.last_analysis = json.loads(session.analysis_json)
            except json.JSONDecodeError:
                session.last_analysis = {}
        
        return {"status": "Analysis completed", "result": result}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/process-summary")
async def process_summary_background():
    """Background processing for meeting summary - non-blocking"""
    print(f"⚙️ [API] POST /api/process-summary - 백그라운드 요약 처리 시작")
    try:
        session = sessions[current_session_id]
        
        if not session.meeting_logs:
            print(f"📋 처리할 로그가 없음")
            return {"status": "처리할 로그가 없습니다", "logs_count": 0}
        
        current_state = agent.get_current_state()
        current_logs_count = len(session.meeting_logs)
        
        # Check if we need to reprocess due to new logs
        should_process = (
            current_logs_count > session.last_processed_count or
            not session.organized_notes
        )
        
        print(f"📊 현재 로그: {current_logs_count}개, 이전 처리: {session.last_processed_count}개, 처리 필요: {should_process}")

        if should_process:
            print(f"📝 백그라운드 처리 시작: {current_logs_count}개 로그 (이전: {session.last_processed_count})")
            try:
                # Add timeout for background processing
                result = await asyncio.wait_for(
                    asyncio.to_thread(agent.process_meeting_summary_only),
                    timeout=180.0  # 3 minutes timeout for summary processing
                )
            except asyncio.TimeoutError:
                print("⏱️ Timeout: 백그라운드 요약 처리 시간 초과")
                return {"status": "처리 시간 초과", "logs_count": current_logs_count, "timeout": True}
            except Exception as bg_error:
                print(f"❌ Background processing error: {bg_error}")
                return {"status": "처리 실패", "error": str(bg_error)}

            # Update session state
            with session.lock:
                session.organized_notes = result.get("organized_notes", "")
                session.last_processed_count = current_logs_count

            # Save to database after processing
            save_session_to_db(current_session_id)

            return {"status": "처리 완료", "logs_count": current_logs_count, "processed": True}
        
        return {"status": "새로운 로그가 없습니다", "logs_count": current_logs_count, "processed": False}

    except Exception as e:
        print(f"❌ Unexpected background processing error: {e}")
        import traceback
        print(f"❌ Background error traceback: {traceback.format_exc()}")
        return {"status": "시스템 오류", "error": str(e)}

@app.post("/api/generate-questions", response_model=QuestionsResponse)
async def generate_questions():
    """Generate strategic questions based on current analysis"""
    print(f"❓ [API] POST /api/generate-questions - 전략적 질문 생성 시작")
    try:
        session = sessions[current_session_id]
        print(f"📊 세션: {current_session_id}, 로그 개수: {len(session.meeting_logs)}")

        if not session.meeting_logs:
            print("❌ 미팅 로그가 없음 - 질문 생성 불가")
            raise HTTPException(status_code=400, detail="No meeting logs to analyze")
        
        # Get existing summary from session or agent
        current_summary = session.organized_notes
        if not current_summary:
            # Try to get from agent state
            agent_state = agent.get_current_state()
            current_summary = agent_state.get("organized_notes", "")

        if not current_summary:
            print("⚠️ No meeting summary available. Need to create summary first.")
            raise HTTPException(status_code=400, detail="No meeting summary available. Please create summary first.")

        print(f"📄 Using existing summary (length: {len(current_summary)})")

        # Generate strategic questions from meeting summary using existing analysis method
        try:
            print("❓ Generating strategic questions from meeting summary...")
            # Add timeout to prevent server hanging
            result = await asyncio.wait_for(
                asyncio.to_thread(agent.generate_analysis_from_summary, current_summary),
                timeout=600.0  # 10 minutes timeout for complex analysis
            )
            print(f"🔍 Analysis result: {result}")

            analysis_json_raw = result.get("analysis_json", {})
            print(f"🔍 Raw analysis_json: {type(analysis_json_raw)}")

            # Ensure we have a dict for analysis
            if isinstance(analysis_json_raw, dict):
                analysis = analysis_json_raw
                print("✅ Analysis is already a dict")
            elif isinstance(analysis_json_raw, str):
                try:
                    analysis = json.loads(analysis_json_raw) if analysis_json_raw else {}
                    print("✅ Successfully parsed JSON string")
                except json.JSONDecodeError as json_error:
                    print(f"❌ JSON decode error: {json_error}")
                    analysis = {}
            else:
                print(f"⚠️ Unexpected type: {type(analysis_json_raw)}")
                analysis = {}

            # Update session with analysis result
            with session.lock:
                session.analysis_json = analysis_json_raw

        except asyncio.TimeoutError:
            print("⏱️ Timeout: 전략적 질문 생성 시간 초과 (10분)")
            print(f"📄 요약 길이: {len(current_summary)} 문자")
            analysis = {}
        except Exception as process_error:
            print(f"❌ Error processing strategic analysis: {process_error}")
            print(f"❌ Process error type: {type(process_error)}")
            print(f"📄 요약 길이: {len(current_summary)} 문자")
            import traceback
            print(f"❌ Process error traceback: {traceback.format_exc()}")
            analysis = {}

        # Define strategic base questions that should always be included
        base_questions = [
            "현재 직면하고 있는 주요 기술적 과제는 무엇인가요?",
            "이 프로젝트의 성공을 어떻게 측정하실 예정인가요?",
            "현재 사용 중인 기술 스택과 시스템 아키텍처는 어떻게 구성되어 있나요?",
            "이 프로젝트의 의사결정권자와 주요 이해관계자는 누구인가요?",
            "프로젝트의 예산 범위와 구현 일정은 어떻게 되나요?",
            "기존 시스템과의 통합이나 마이그레이션 요구사항이 있나요?",
            "보안이나 컴플라이언스 관련 특별한 요구사항이 있나요?",
            "예상되는 사용자 규모와 성능 요구사항은 어떻게 되나요?"
        ]

        # Start with base questions
        questions = base_questions.copy()

        # Extract questions from analysis and add them
        if analysis and isinstance(analysis, dict):
            print(f"🔍 Analysis keys: {list(analysis.keys())}")

            # Get questions from the new simple structure
            generated_questions = analysis.get("questions", [])
            print(f"🔍 Generated questions type: {type(generated_questions)}")
            print(f"🔍 Generated questions count: {len(generated_questions) if isinstance(generated_questions, list) else 0}")

            extracted_questions = []
            if isinstance(generated_questions, list):
                # Add all questions from the simple structure
                for question in generated_questions:
                    if isinstance(question, str) and question.strip():
                        extracted_questions.append(question.strip())
                print(f"✅ 간단한 구조에서 {len(extracted_questions)}개 질문 추출")

            print(f"📝 총 추출된 전략적 질문: {len(extracted_questions)}개")

            # Replace base questions with generated questions if available, otherwise use base questions
            if extracted_questions:
                questions = extracted_questions[:10]  # Limit to 10 most important
                print(f"✅ 생성된 질문으로 교체: {len(questions)}개")
            else:
                print("⚠️ 생성된 질문이 없어서 기본 질문 사용")

            print(f"📝 Final questions: {len(questions)} total")
        else:
            print("⚠️ No analysis available, using base questions only")
        
        print(f"📊 Returning analysis with keys: {list(analysis.keys()) if analysis else 'None'}")
        print(f"📝 Returning {len(questions)} questions")

        return QuestionsResponse(
            questions=questions,
            analysis=analysis,
            generated_at=datetime.now().isoformat()
        )

    except Exception as e:
        print(f"❌ Main endpoint error: {e}")
        print(f"❌ Main error type: {type(e)}")
        import traceback
        print(f"❌ Main error traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/analysis")
async def get_analysis():
    """Get existing analysis without triggering new processing"""
    try:
        session = sessions[current_session_id]

        # Return existing analysis from session or agent
        agent_state = agent.get_current_state()
        analysis_json = agent_state.get("analysis_json", {})

        print(f"🔍 DEBUG - agent_state keys: {list(agent_state.keys())}")
        print(f"🔍 DEBUG - analysis_json type: {type(analysis_json)}")
        print(f"🔍 DEBUG - analysis_json: {analysis_json}")
        print(f"🔍 DEBUG - session has meeting_logs: {bool(session.meeting_logs)}")
        print(f"🔍 DEBUG - session organized_notes: {bool(session.organized_notes)}")

        # Ensure we have a dict for analysis
        if isinstance(analysis_json, dict):
            analysis = analysis_json
        elif isinstance(analysis_json, str):
            try:
                analysis = json.loads(analysis_json) if analysis_json else {}
            except json.JSONDecodeError:
                analysis = {}
        else:
            analysis = {}

        # Note: This endpoint returns existing analysis only
        # Use /api/generate-questions to create new strategic analysis

        return {
            "analysis": analysis,
            "last_updated": datetime.now().isoformat(),
            "logs_count": len(session.meeting_logs)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/captured-context")
async def get_captured_context():
    """Get captured context generated from meeting summary (separate from strategic questions)"""
    import uuid
    call_id = str(uuid.uuid4())[:8]
    print(f"🔍 [API] GET /api/captured-context - 캡처된 컨텍스트 조회 [ID: {call_id}]")
    try:
        session = sessions[current_session_id]
        print(f"📊 로그 개수: {len(session.meeting_logs)}, 요약 존재: {bool(session.organized_notes)}")

        if not session.meeting_logs or len(session.meeting_logs) < 1:
            print("❌ 미팅 로그가 없음")
            return {
                "captured_context": {},
                "message": "미팅 로그가 필요합니다",
                "logs_count": len(session.meeting_logs) if session.meeting_logs else 0,
                "generated_at": datetime.now().isoformat()
            }

        # Check if we have meeting summary with meaningful content
        if not session.organized_notes or len(session.organized_notes.strip()) < 50:
            print("❌ 의미있는 요약이 없음")
            return {
                "captured_context": {},
                "message": "먼저 미팅 요약을 생성해주세요",
                "logs_count": len(session.meeting_logs),
                "generated_at": datetime.now().isoformat()
            }

        print("🔍 요약으로부터 캡처된 컨텍스트 생성 중...")

        # Generate captured context from meeting summary with timeout
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(agent.generate_captured_context, session.organized_notes),
                timeout=120.0  # 2 minutes timeout
            )
        except asyncio.TimeoutError:
            print("⏱️ Timeout: 캡처된 컨텍스트 생성 시간 초과")
            return {
                "captured_context": {},
                "message": "처리 시간이 초과되었습니다. 다시 시도해주세요.",
                "logs_count": len(session.meeting_logs),
                "generated_at": datetime.now().isoformat()
            }
        print(f"✅ 캡처된 컨텍스트 생성 완료. 키: {list(result.keys()) if result else 'None'}")

        return {
            "captured_context": result.get("captured_context", {}),
            "generated_at": result.get("generated_at", datetime.now().isoformat()),
            "logs_count": len(session.meeting_logs),
            "message": "성공적으로 생성되었습니다"
        }

    except Exception as e:
        print(f"❌ Error generating captured context: {e}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/status")
async def get_status():
    """Get current session status"""
    try:
        session = sessions[current_session_id]
        return {
            "session_id": current_session_id,
            "logs_count": len(session.meeting_logs),
            "has_analysis": bool(session.last_analysis),
            "created_at": session.created_at.isoformat(),
            "agent_state": agent.get_current_state()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Phase 1 API Endpoints - Prospect Research
# ============================================================================

class CompanyResearchRequest(BaseModel):
    company_name: str
    user_id: Optional[int] = 1

class CompanyResearchResponse(BaseModel):
    status: str
    company_name: str
    research_report: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class ResearchStatusResponse(BaseModel):
    company_name: str
    status: str
    completeness_score: Optional[float] = None
    last_updated: Optional[str] = None
    message: Optional[str] = None

# Removed duplicate endpoint - use /api/prospect-research instead

@app.get("/api/phase1/status/{company_name}", response_model=ResearchStatusResponse)
async def get_research_status(company_name: str, user_id: int = 1):
    """
    Get the status of Phase 1 research for a company
    """
    print(f"📊 [API] GET /api/phase1/status/{company_name}")

    try:
        orchestrator = ProspectResearchOrchestrator(user_id=user_id)
        status_result = orchestrator.get_research_status(company_name)

        return ResearchStatusResponse(
            company_name=company_name,
            status=status_result.get("status", "unknown"),
            completeness_score=status_result.get("completeness_score"),
            last_updated=status_result.get("last_updated"),
            message=status_result.get("message")
        )

    except Exception as e:
        return ResearchStatusResponse(
            company_name=company_name,
            status="error",
            message=str(e)
        )

@app.get("/api/phase1/results/{company_name}")
async def get_research_results(company_name: str, user_id: int = 1):
    """
    Get Phase 1 research results for a company
    """
    print(f"📋 [API] GET /api/phase1/results/{company_name}")

    try:
        # Load research data from database
        phase1_context = load_phase1_context(company_name, user_id)

        if not phase1_context:
            raise HTTPException(
                status_code=404,
                detail=f"No research data found for {company_name}"
            )

        return {
            "company_name": company_name,
            "research_data": phase1_context,
            "retrieved_at": datetime.now().isoformat()
        }

    except Exception as e:
        if "No research data found" in str(e):
            raise e
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/phase1/set-context")
async def set_meeting_context(request: CompanyResearchRequest):
    """
    Set company context for the current meeting session

    This loads Phase 1 research data and makes it available for
    enhanced Phase 2 meeting analysis.
    """
    print(f"🎯 [API] POST /api/phase1/set-context - Setting context for {request.company_name}")

    try:
        # Load Phase 1 context
        phase1_context = load_phase1_context(request.company_name, request.user_id)

        # Update current session
        session = sessions[current_session_id]
        session.company_name = request.company_name
        session.phase1_context = phase1_context

        # Also set global context for meeting intelligence
        set_company_context(request.company_name, request.user_id)

        return {
            "status": "success",
            "company_name": request.company_name,
            "context_loaded": bool(phase1_context),
            "message": "Company context set for meeting session"
        }

    except Exception as e:
        return {
            "status": "error",
            "company_name": request.company_name,
            "context_loaded": False,
            "error": str(e)
        }

@app.post("/api/prospect-research", response_model=ProspectResearchResponse)
async def start_prospect_research(request: CompanyInfoRequest):
    """
    Start comprehensive prospect research for a company (Phase 1)
    """
    print(f"🏢 [API] POST /api/prospect-research")
    print(f"📝 Company: {request.company_name}")
    print(f"🌐 Website: {request.website}")
    print(f"🏭 Industry: {request.industry}")

    try:
        # Prepare company details from request
        company_details = {
            'company_name': request.company_name,
            'website': request.website or '',
            'industry': request.industry or '',
            'location': request.location or '',
            'stock_code': request.stock_code or '',
            'company_type': request.company_type or '',
            'ceo': request.ceo or '',
            'additional_info': request.additional_info or ''
        }

        print(f"🔍 Starting research with details: {company_details}")

        # Create initial state for prospect research
        from agents.prospect_research import ProspectResearchState

        print(f"🚀 API SERVER: company_details['company_name'] type: {type(company_details['company_name'])}, value: {repr(company_details['company_name'])}")

        initial_state = ProspectResearchState(
            company_name=company_details['company_name'],
            customer_info=company_details,  # Pre-populate with provided info
            raw_web_data={},
            processed_web_data={},
            industry_analysis={},
            business_analysis={},
            evaluation_result={},
            final_report={},
            error_messages=[],
            iteration_count=0,
            max_iterations=3,
            needs_industry_research=False,
            needs_business_research=False,
            additional_research_data={}
        )

        # Execute the full workflow for comprehensive research
        print("🚀 Executing complete prospect research workflow...")

        # First, enable the full workflow by temporarily modifying it
        # Save the original workflow
        original_workflow = prospect_orchestrator.workflow

        # Build full workflow for comprehensive research
        from langgraph.graph import StateGraph, END

        # Create a full workflow that includes all steps
        full_workflow = StateGraph(ProspectResearchState)

        # Add all nodes
        full_workflow.add_node("customer_info", prospect_orchestrator.customer_info_collector.collect_customer_info)
        full_workflow.add_node("data_collection", prospect_orchestrator.data_collector.collect_company_data)
        full_workflow.add_node("industry_analysis", prospect_orchestrator.industry_analyst.analyze_industry)
        full_workflow.add_node("business_analysis", prospect_orchestrator.business_analyst.analyze_business_model)
        full_workflow.add_node("evaluation", prospect_orchestrator.evaluator.evaluate_research_completeness)
        full_workflow.add_node("synthesis", prospect_orchestrator._synthesize_final_report)

        # Set entry point
        full_workflow.set_entry_point("customer_info")

        # Add sequential edges for full research with adaptive workflow
        full_workflow.add_edge("customer_info", "data_collection")
        full_workflow.add_edge("data_collection", "industry_analysis")
        full_workflow.add_edge("industry_analysis", "business_analysis")
        full_workflow.add_edge("business_analysis", "evaluation")

        # Direct workflow from evaluation to synthesis
        full_workflow.add_edge("evaluation", "synthesis")

        full_workflow.add_edge("synthesis", END)

        # Compile the full workflow
        compiled_full_workflow = full_workflow.compile()

        # Execute full research
        result = await asyncio.wait_for(
            asyncio.to_thread(compiled_full_workflow.invoke, initial_state),
            timeout=600.0  # 10 minutes timeout
        )

        print(f"✅ Research completed for {request.company_name}")

        # Prepare response
        response = ProspectResearchResponse(
            company_name=result.get('company_name', request.company_name),
            customer_info=result.get('customer_info', {}),
            raw_web_data=result.get('raw_web_data', {}),
            processed_web_data=result.get('processed_web_data', {}),
            industry_analysis=result.get('industry_analysis', {}),
            business_analysis=result.get('business_analysis', {}),
            evaluation_result=result.get('evaluation_result', {}),
            final_report=result.get('final_report', {}),
            error_messages=result.get('error_messages', []),
            research_status="completed"
        )

        return response

    except asyncio.TimeoutError:
        print("⏱️ Timeout: Prospect research timed out")
        raise HTTPException(status_code=408, detail="Research request timed out")
    except Exception as e:
        print(f"❌ Prospect research failed: {str(e)}")
        import traceback
        print(f"❌ Traceback: {traceback.format_exc()}")

        # Return error response
        return ProspectResearchResponse(
            company_name=request.company_name,
            error_messages=[str(e)],
            research_status="failed"
        )

@app.get("/api/phase1/companies")
async def list_researched_companies(user_id: int = 1):
    """
    List all companies that have been researched
    """
    print(f"📋 [API] GET /api/phase1/companies")

    try:
        from database.models import Company
        companies = Company.get_user_companies(user_id)

        company_list = []
        for company in companies:
            research_data = json.loads(company['research_data'])
            evaluation_result = research_data.get('evaluation_result', {})

            company_list.append({
                "id": company['id'],
                "company_name": company['company_name'],
                "completeness_score": evaluation_result.get('completeness_score', 0.0),
                "industry": research_data.get('industry_analysis', {}).get('industry', 'Unknown'),
                "last_updated": company['updated_at'],
                "meets_requirements": evaluation_result.get('meets_minimum_requirements', False)
            })

        return {
            "companies": company_list,
            "total_count": len(company_list)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/prospect-research/progress")
async def get_research_progress():
    """
    Get real-time research progress updates
    """
    try:
        progress_data = get_current_progress()
        return {
            "current_status": progress_data["current_status"],
            "recent_updates": progress_data["recent_updates"],
            "total_updates": progress_data["total_updates"],
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting DeepenClient API Server...")
    print("📡 Frontend URL: http://localhost:3000")
    print("🔗 API URL: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True)