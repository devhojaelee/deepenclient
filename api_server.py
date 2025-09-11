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
from datetime import datetime
import asyncio
from threading import Lock

# Import from existing agent
from deepenclient_agent import (
    GraphState, 
    DeepenClientAgent,
    organize_meeting_logs_node,
    analysis_node
)

app = FastAPI(title="DeepenClient API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # React dev server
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
        self.last_processed_count: int = 0
        self.lock = Lock()

# Session storage
sessions: Dict[str, SessionState] = {}
current_session_id: str = str(uuid.uuid4())
sessions[current_session_id] = SessionState()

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

# Initialize DeepenClient Agent
agent = DeepenClientAgent()

@app.get("/")
async def root():
    return {"message": "DeepenClient API is running", "session_id": current_session_id}

@app.post("/api/meeting-logs", response_model=MeetingLogResponse)
async def add_meeting_log(log_request: MeetingLogRequest):
    """Add a new meeting log entry"""
    try:
        session = sessions[current_session_id]
        
        with session.lock:
            log_entry = {
                "id": str(uuid.uuid4()),
                "content": log_request.content,
                "timestamp": datetime.now().isoformat(),
                "session_id": current_session_id
            }
            
            session.meeting_logs.append(log_entry)
            
            # Update global agent state
            agent.add_meeting_log(log_request.content)
            
            # Reset processing state to trigger reprocessing
            session.organized_notes = ""
            session.last_processed_count = 0
            
        return MeetingLogResponse(**log_entry)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/meeting-logs")
async def get_meeting_logs():
    """Get all meeting logs for current session"""
    try:
        session = sessions[current_session_id]
        return {"logs": session.meeting_logs, "session_id": current_session_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/summary", response_model=SummaryResponse)
async def get_meeting_summary():
    """Get organized meeting summary"""
    try:
        session = sessions[current_session_id]
        
        if not session.meeting_logs:
            return SummaryResponse(
                organized_notes="아직 미팅 로그가 없습니다.",
                last_updated=datetime.now().isoformat(),
                logs_count=0
            )
        
        # Get current state without blocking processing
        current_state = agent.get_current_state()
        
        organized_notes = current_state.get("organized_notes", "처리 중...")
        if not organized_notes or organized_notes == "처리 중...":
            organized_notes = f"{len(session.meeting_logs)}개의 미팅 로그를 처리 중입니다..."
        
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
    try:
        session = sessions[current_session_id]
        
        if not session.meeting_logs:
            return {"status": "처리할 로그가 없습니다", "logs_count": 0}
        
        current_state = agent.get_current_state()
        current_logs_count = len(session.meeting_logs)
        
        # Check if we need to reprocess due to new logs
        should_process = (
            current_logs_count > session.last_processed_count or
            not session.organized_notes
        )
        
        if should_process:
            print(f"📝 Background processing: {current_logs_count} logs (previously {session.last_processed_count})")
            result = agent.process_meeting_logs()
            
            # Update session state
            with session.lock:
                session.organized_notes = result.get("organized_notes", "")
                session.last_processed_count = current_logs_count
            
            return {"status": "처리 완료", "logs_count": current_logs_count, "processed": True}
        
        return {"status": "새로운 로그가 없습니다", "logs_count": current_logs_count, "processed": False}
        
    except Exception as e:
        print(f"❌ Background processing error: {e}")
        return {"status": "처리 실패", "error": str(e)}

@app.post("/api/generate-questions", response_model=QuestionsResponse)
async def generate_questions():
    """Generate strategic questions based on current analysis"""
    try:
        session = sessions[current_session_id]
        
        if not session.meeting_logs:
            raise HTTPException(status_code=400, detail="No meeting logs to analyze")
        
        # Trigger analysis if not done recently
        try:
            result = agent.process_meeting_logs()
            
            with session.lock:
                analysis_json_raw = result.get("analysis_json", {})
                session.analysis_json = analysis_json_raw
                
                # Ensure we have a dict for analysis
                if isinstance(analysis_json_raw, dict):
                    analysis = analysis_json_raw
                elif isinstance(analysis_json_raw, str):
                    try:
                        analysis = json.loads(analysis_json_raw) if analysis_json_raw else {}
                    except json.JSONDecodeError:
                        analysis = {}
                else:
                    analysis = {}
                    
        except Exception as process_error:
            print(f"❌ Error processing meeting logs: {process_error}")
            analysis = {}
        
        # Extract questions from analysis
        questions = []
        if analysis and isinstance(analysis, dict):
            # Get questions from different levels
            level1_questions = analysis.get("level_1_surface_questions", [])
            level2_questions = analysis.get("level_2_technical_questions", [])
            level3_questions = analysis.get("level_3_strategic_questions", [])
            
            print(f"🔍 Analysis keys: {list(analysis.keys())}")
            print(f"📝 Level 1 questions: {level1_questions}")
            print(f"📝 Level 2 questions: {level2_questions}")
            print(f"📝 Level 3 questions: {level3_questions}")
            
            if level1_questions:
                questions.extend(level1_questions[:2])  # Take first 2 from each level
            if level2_questions:
                questions.extend(level2_questions[:2])
            if level3_questions:
                questions.extend(level3_questions[:2])
        
        # Fallback questions if analysis doesn't provide any
        if not questions:
            print("⚠️ No questions from analysis, using fallback questions")
            questions = [
                "현재 직면하고 있는 주요 기술적 과제는 무엇인가요?",
                "이번 구현의 성공을 어떻게 측정하시겠습니까?",
                "현재 사용 중인 기술 스택은 무엇인가요?",
                "이 프로젝트의 주요 이해관계자는 누구인가요?",
                "구현 일정은 어떻게 되나요?"
            ]
        
        return QuestionsResponse(
            questions=questions,
            analysis=analysis,
            generated_at=datetime.now().isoformat()
        )
        
    except Exception as e:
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

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting DeepenClient API Server...")
    print("📡 Frontend URL: http://localhost:3000")
    print("🔗 API URL: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    
    uvicorn.run("api_server:app", host="0.0.0.0", port=8000, reload=True)