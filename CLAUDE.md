# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

DeepenClient is a comprehensive AI Pre-Sales Engineering agent system with a 3-phase workflow:

- **Phase 1 (Pre-meeting)**: Multi-agent prospect research system that collects industry and business intelligence using DuckDuckGo API
- **Phase 2 (During meeting)**: Real-time meeting analysis with Phase 1 context integration for enhanced insights
- **Phase 3 (Post-meeting)**: Report generation and export capabilities

The system empowers non-expert salespeople by providing continuously updated analysis and strategic questions during B2B sales meetings, enhanced with comprehensive pre-meeting research context.

## Architecture

### Multi-Agent Architecture

The system is organized into specialized agent modules under `agents/`:

**Phase 1 - Prospect Research** (`agents/prospect_research.py`):
- **DataCollector**: DuckDuckGo web search for company intelligence
- **IndustryAnalyst**: Industry analysis and keyword extraction
- **BusinessAnalyst**: Business model and competitor analysis
- **Evaluator**: Data completeness assessment
- **ProspectResearchOrchestrator**: Coordinates the 4-agent workflow using LangGraph

**Phase 2 - Meeting Intelligence** (`agents/meeting_intelligence.py`):
- Real-time meeting log processing with Phase 1 context integration
- 3-step workflow: process logs → organize notes → generate strategic questions
- Enhanced analysis using prospect research data for context-aware insights

**Shared Infrastructure**:
- `utils/web_research.py`: DuckDuckGo API integration with rate limiting
- `utils/llm_utils.py`: Common LLM interaction patterns and JSON parsing utilities
- `config.py`: Centralized configuration management for all agents

### LLM Integration
- **Text LLM**: GPT-5 at temperature=0 for meeting log organization
- **JSON LLM**: GPT-5 with JSON response format for structured analysis output
- **Dual Provider Support**: OpenAI integration with environment-based configuration
- **Robust JSON Parsing**: Multiple fallback strategies for different LLM response formats

### State Management
Enhanced `GraphState` TypedDict (`agents/meeting_intelligence.py`) includes:
- `raw_meeting_logs`: List of raw meeting entries from salesperson
- `organized_notes`: LLM-organized summary of meeting progress
- `analysis_json`: Structured technical qualification briefing
- `company_name`: Company being analyzed (Phase 1 integration)
- `phase1_context`: Phase 1 research data for contextual analysis
- `enhanced_analysis`: Analysis results enhanced with prospect research

## Commands

### Setup and Dependencies
```bash
# Install core Python dependencies (using requirements.txt)
pip install -r requirements.txt

# Or individual packages:
pip install langgraph langchain langchain-openai python-dotenv pyboxen duckduckgo-search

# Install web dependencies (in /web directory)
cd web
npm install

# Set up environment variables
# Create .env file with:
OPENAI_API_KEY=your_openai_api_key_here
```

### Running the Application

#### Terminal/CLI Version
```bash
# Run Phase 2 meeting intelligence (with Phase 1 integration)
python agents/meeting_intelligence.py

# The system provides these commands during operation:
# • Enter meeting logs line by line (real-time processing)
# • 'company <name>' - set company context (loads Phase 1 research)
# • 'process' - trigger immediate analysis
# • 'status' - view current system state
# • 'quit' - exit with final processing

# Run Phase 1 prospect research independently
python agents/prospect_research.py

# Test utilities independently
python utils/web_research.py
python config.py
```

#### Web Version
```bash
# Start both frontend and API server together
./start.sh

# Or run individually:
# 1. Start API server (port 8000)
python api_server.py

# 2. Start web frontend (port 3000) - in separate terminal
cd web
npm run dev

# Available web commands:
npm run build     # Build for production
npm run lint      # Check code quality with ESLint
npm run format    # Format code with Prettier
npm run preview   # Preview production build
```

### Database Operations
```bash
# Initialize database schema
python database/models.py

# Test database connection
python -c "from database.models import init_database; init_database()"
```

### Development and Testing
```bash
# Check environment setup
python -c "import os; print('✅ OpenAI API Key:', bool(os.getenv('OPENAI_API_KEY')))"

# Check web setup and linting
cd web && npm run format:check
cd web && npm run lint

# Test Phase 1 API endpoints
curl -X POST "http://localhost:8000/api/phase1/research" -H "Content-Type: application/json" -d '{"company_name": "삼성전자"}'
curl -X GET "http://localhost:8000/api/phase1/companies"
curl -X GET "http://localhost:8000/api/phase1/status/삼성전자"

# Test Phase 2 API endpoints
curl -X POST "http://localhost:8000/api/meeting-logs" -H "Content-Type: application/json" -d '{"content": "test log"}'
curl -X GET "http://localhost:8000/api/captured-context" | jq '.'

# Test integrated workflow
curl -X POST "http://localhost:8000/api/phase1/set-context" -H "Content-Type: application/json" -d '{"company_name": "삼성전자"}'
```

## Key Components

### Phase 1: Multi-Agent Prospect Research
The prospect research system (`agents/prospect_research.py`) implements a sophisticated 4-agent workflow:

**Data Collection Pipeline**:
- **DataCollector**: Performs DuckDuckGo searches across multiple categories (industry, business model, competitors, revenue)
- **Rate Limiting**: Built-in delays and retry mechanisms for API stability
- **Text Extraction**: Converts search results into structured text summaries

**Analysis Pipeline**:
- **IndustryAnalyst**: Extracts industry keywords, explanations, and comprehensive overviews
- **BusinessAnalyst**: Analyzes business models, revenue streams, and competitor landscapes
- **Evaluator**: Assesses data completeness with scoring (0.0-1.0) and identifies missing areas

**LangGraph Orchestration**:
- Parallel execution of data collection → concurrent analysis by IndustryAnalyst and BusinessAnalyst → evaluation → synthesis
- State management through `ProspectResearchState` dataclass
- Error resilience with fallback structures for each agent

### Phase 2: Enhanced Meeting Intelligence
The meeting analysis system (`agents/meeting_intelligence.py`) integrates Phase 1 context:

**Context Integration**:
- Automatic loading of Phase 1 research data when company context is set
- Enhanced meeting log processing with prospect research context
- Contextual question generation leveraging industry and business intelligence

**Real-time Processing Workflow**:
- **Step 1**: Process meeting logs with Phase 1 context enhancement
- **Step 2**: Organize notes with research context integration (every 30 seconds)
- **Step 3**: Generate strategic questions informed by prospect research

**State Management**: Global state pattern with Phase 1 context fields for seamless integration

### Database Architecture
The system uses SQLite with four main entity models (`database/models.py`):

**Core Entities**:
- **User**: Authentication and user management with bcrypt password hashing
- **Client**: Customer company management with industry/location metadata
- **Meeting**: Meeting scheduling and status tracking linked to clients
- **MeetingData**: Meeting session data including logs, summaries, and analysis results

**Key Relationships**:
- Users → Clients (1:many)
- Clients → Meetings (1:many)
- Meetings → MeetingData (1:1)

**Advanced Features**:
- Meeting count aggregation for clients
- Meeting data count for dashboard metrics
- JSON storage for flexible analysis data
- Recent meetings query with limit support

## Development Patterns

### Error Resilience
Comprehensive error handling throughout the system:
- **JSON Parsing Fallbacks**: 4-tier extraction strategy for LLM responses:
  1. Direct JSON parsing
  2. Markdown code block extraction
  3. Largest JSON object pattern matching
  4. Simple JSON pattern fallback
- **LLM Call Protection**: Try-catch blocks around all LLM interactions with fallback structures
- **State Preservation**: Original state returned on processing failures
- **Graceful Degradation**: Empty structures provided when analysis fails
- **Enhanced Debugging**: Comprehensive logging for troubleshooting JSON parsing issues

### Threading and Concurrency
- **Background Timers**: Non-blocking periodic processing using `threading.Timer`
- **Daemon Threads**: Background processing that doesn't prevent program exit
- **Thread Safety**: Global state updates designed for concurrent access
- **Resource Cleanup**: Timer cancellation and resource management

### Prompt Engineering
The system uses sophisticated prompt templates:
- **Role-Based Prompts**: Expert AI Pre-Sales Engineer persona
- **Incremental Analysis**: Integration of previous analysis with new notes
- **Structured Output**: Enforced JSON schema for consistent results
- **Context Preservation**: Accumulated notes maintained across iterations

## Configuration and Environment

### Required Environment Variables
```env
OPENAI_API_KEY=your_openai_api_key_here    # Required for GPT-5 access
```

### System Configuration
- **Analysis Interval**: 30 seconds (configurable via `ANALYSIS_INTERVAL`)
- **LLM Temperature**: 0 for consistent analysis output
- **JSON Response Format**: Enforced for OpenAI provider
- **Processing Timeout**: No explicit timeout (relies on OpenAI defaults)

### Database Schema (SQLite)
User-specific company research data with context manager patterns:
- **Connection Management**: Automatic connection handling with proper cleanup
- **Transaction Safety**: Rollback on errors, commit on success
- **Row Factory**: Dict-like access to query results
- **JSON Storage**: Flexible research data in TEXT fields

## File Structure

### Core System Files
- `agents/prospect_research.py` - Phase 1 multi-agent prospect research system
- `agents/meeting_intelligence.py` - Phase 2 meeting analysis with Phase 1 integration (refactored from deepenclient_agent.py)
- `utils/web_research.py` - DuckDuckGo API integration module
- `utils/llm_utils.py` - Common LLM interaction utilities
- `config.py` - Centralized configuration management
- `api_server.py` - FastAPI web server with Phase 1 and Phase 2 endpoints
- `database/models.py` - SQLite schema for prospect research data storage
- `start.sh` - Startup script to launch both API server and web frontend

### Web Application (`/web` directory)
- `package.json` - Web dependencies and scripts configuration
- `vite.config.ts` - Vite build configuration with path aliases
- `tsconfig.json` - TypeScript configuration with path mapping
- `tailwind.config.js` - Tailwind CSS configuration with shadcn/ui theme
- `components.json` - shadcn/ui component configuration
- `.prettierrc` - Code formatting configuration
- `src/` - React application source code
  - `main.tsx` - Application entry point
  - `App.tsx` - Root component with routing
  - `pages/` - Page components
    - `Dashboard.tsx` - Main dashboard with client/meeting overview
    - `ClientsPage.tsx` - Client management interface
    - `ClientMeetingsPage.tsx` - Meeting list for specific client
    - `MeetingDetailsPage.tsx` - Individual meeting analysis view
    - `MeetingIntelligencePage.tsx` - Real-time meeting analysis interface
    - `ProspectResearch.tsx` - Phase 1 research interface
    - `LoginPage.tsx`, `RegisterPage.tsx` - Authentication pages
    - `LandingPage.tsx` - Marketing landing page
  - `lib/utils.ts` - Utility functions (cn helper)
  - `lib/api.ts` - API client with authentication and error handling
  - `index.css` - Global styles with Pretendard font

### Configuration Files
- `requirements.txt` - Python dependencies including LangChain/LangGraph, DuckDuckGo-search
- `plan.md` - Korean development plan outlining 3-phase service development (updated with Phase 1 implementation)
- `docs/phase1_dev.md` - Detailed Phase 1 development documentation and architecture
- `docs/competitor.md` - Comprehensive competitive analysis and UX improvement roadmap
- `docs/uiux.md` - UI/UX improvement guidelines and specifications
- `workflow.md` - Detailed technical analysis of multi-agent workflow (legacy documentation)
- `venv/` - Python virtual environment (if created locally)

### Development Context
- `.env` - Environment variables (OpenAI API key configuration)
- `CLAUDE.md` - This documentation file for Claude Code guidance

## Key Design Decisions

### Real-time vs Batch Processing
The system balances immediate responsiveness with processing efficiency:
- **Immediate Log Capture**: No delay in meeting log reception
- **Periodic Analysis**: Batched processing every 30 seconds for efficiency
- **Manual Override**: On-demand processing for urgent analysis needs

### State Management Strategy
- **Global State Pattern**: Single source of truth for meeting analysis
- **Incremental Updates**: Previous analysis integrated into new processing
- **Memory Efficiency**: String concatenation for organized notes, JSON for structured data

### User Experience Design
- **Progressive Display**: Visual feedback for each processing step
- **Status Transparency**: Clear indicators of system state and timing
- **Command Flexibility**: Multiple input methods (logs, commands, status checks)
- **Graceful Exit**: Final processing ensures no data loss on termination

## Future Development Notes

### Phase-based Development Plan (from plan.md)
- **Phase 1** (Pre-meeting): Multi-agent company research and industry analysis - **FULLY IMPLEMENTED**
- **Phase 2** (During meeting): Real-time meeting analysis with Phase 1 integration - **FULLY IMPLEMENTED**
- **Phase 3** (Post-meeting): Report generation and export - **PARTIALLY IMPLEMENTED**

### Potential Improvements
- **Multi-language Support**: Korean output preferences mentioned in legacy code
- **Enhanced Question Engine**: More sophisticated qualification question generation
- **Meeting Context Memory**: Cross-session meeting history
- **Integration APIs**: Export capabilities for sales engineering teams

## Web Extension Architecture

### Technology Stack
- **Frontend Framework**: React 18 with TypeScript
- **Build Tool**: Vite for fast development and optimized builds (port 3000)
- **Backend API**: FastAPI Python server (port 8000)
- **Styling**: Tailwind CSS with shadcn/ui components
- **Font**: Pretendard for Korean/English text support
- **Date/Time**: dayjs for lightweight date manipulation
- **Icons**: Lucide React for consistent iconography
- **Forms**: react-hook-form with Zod validation
- **Notifications**: react-hot-toast for user feedback
- **Routing**: React Router DOM for navigation

### Development Standards
- **Code Formatting**: Prettier with single quotes, 120 print width, trailing commas
- **Component Architecture**: Atomic design with shadcn/ui as base layer
- **Type Safety**: Strict TypeScript configuration with path mapping
- **State Management**: React hooks with future consideration for Zustand/Redux
- **Accessibility**: WCAG compliance through shadcn/ui foundation

### Integration Points
The web interface integrates with the terminal agent via FastAPI server:
- **REST API Communication**: HTTP endpoints for meeting logs, summaries, questions, and captured context
- **Session Management**: UUID-based session tracking with thread-safe state management
- **Real-time Updates**: Frontend polls API every 5 minutes for auto-analysis
- **CORS Enabled**: Cross-origin requests allowed from React development server
- **State Synchronization**: Shared DeepenClient Agent instance between web and terminal
- **Enhanced Timeouts**: API client uses differentiated timeouts (2 minutes for captured context, 10 minutes for AI processing)

### API Endpoints (api_server.py)

**Phase 1 - Prospect Research Endpoints**:
```bash
POST /api/phase1/research           # Start company research
GET  /api/phase1/status/{company}   # Get research status
GET  /api/phase1/results/{company}  # Get research results
POST /api/phase1/set-context        # Set company context for meeting
GET  /api/phase1/companies          # List researched companies
```

**Phase 2 - Meeting Intelligence Endpoints**:
```bash
GET  /                              # API health check and session info
POST /api/meeting-logs              # Add meeting log entries
GET  /api/meeting-logs              # Retrieve all meeting logs for session
GET  /api/summary                   # Get organized meeting summary
POST /api/process-summary           # Trigger manual analysis processing
GET  /api/questions                 # Generate strategic questions from analysis
GET  /api/captured-context          # Get captured context with technical keywords for sales teams
```

**User Management & Client Endpoints**:
```bash
POST /api/auth/register             # User registration
POST /api/auth/login                # User authentication
POST /api/auth/logout               # User logout
GET  /api/clients                   # Get all clients with meeting count
POST /api/clients                   # Create new client
POST /api/clients/with-research     # Create client with AI prospect research
GET  /api/clients/{id}              # Get specific client
PUT  /api/clients/{id}              # Update client
DELETE /api/clients/{id}            # Delete client
```

**Meeting Management Endpoints**:
```bash
GET  /api/meetings/recent           # Get recent meetings across all clients
GET  /api/meetings/{id}             # Get specific meeting
PUT  /api/meetings/{id}             # Update meeting
DELETE /api/meetings/{id}           # Delete meeting
GET  /api/clients/{id}/meetings     # Get meetings for specific client
POST /api/clients/{id}/meetings     # Create new meeting for client
GET  /api/meetings/{id}/data        # Get complete meeting session data
POST /api/meetings/{id}/logs        # Add meeting log entry
GET  /api/meetings/{id}/logs        # Get meeting logs
GET  /api/meetings/{id}/summary     # Get meeting summary
GET  /api/meetings/{id}/questions   # Get strategic questions
GET  /api/meetings/{id}/context     # Get captured context
POST /api/meetings/{id}/process-with-ai # Process meeting with AI analysis
```

**Integration Pattern**: Set company context via Phase 1 endpoints, then use Phase 2 endpoints for enhanced meeting analysis with research context.

### Startup Scripts
```bash
# Make startup script executable (first time only)
chmod +x start.sh

# Comprehensive system startup (recommended)
./start.sh
# Starts: API server (port 8000) + Web frontend (port 3000)
# Handles: Environment validation, process management, graceful shutdown
```

## Authentication and Security

### User Authentication System
The system implements JWT-based authentication with the following features:
- **Password Security**: bcrypt hashing with salt rounds
- **Session Management**: JWT tokens with configurable expiration
- **Protected Routes**: API endpoints require valid authentication headers
- **CORS Configuration**: Properly configured for React development server

### API Security Patterns
```bash
# Authentication headers required for protected endpoints
Authorization: Bearer <jwt_token>

# Authentication flow:
POST /api/auth/login → Returns JWT token
Use token in Authorization header for subsequent API calls
POST /api/auth/logout → Invalidates token
```

## Testing and Quality Assurance

### No Formal Test Suite
Currently, the project does not have a formal testing framework but includes manual testing capabilities:

### Manual Testing Commands
```bash
# Test API connectivity
curl -X GET "http://localhost:8000/"

# Test Phase 1 research
curl -X POST "http://localhost:8000/api/phase1/research" \
  -H "Content-Type: application/json" \
  -d '{"company_name": "삼성전자"}'

# Test authentication flow
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "password"}'

# Test meeting intelligence
curl -X POST "http://localhost:8000/api/meeting-logs" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <token>" \
  -d '{"content": "test meeting log"}'
```

### Database Testing
```bash
# Test database initialization
python -c "from database.models import init_database; init_database(); print('✅ Database OK')"

# Test database connections
python -c "from database.models import User; print('✅ User model OK')"
```

## Competitive Intelligence

### Market Positioning
The system is designed to compete with meeting intelligence tools like:
- **Otter.ai**: Real-time transcription and collaboration
- **Gong.io**: B2B sales analytics and coaching
- **Fireflies.ai**: Automated meeting analysis and CRM integration
- **Chorus.ai**: Conversation intelligence and sentiment analysis

### Differentiation Strategy
Key competitive advantages documented in `docs/competitor.md`:
- **Korean B2B Market Focus**: Specialized for Korean business culture
- **3-Phase Workflow**: Pre-meeting research integration with real-time analysis
- **AI-Powered Prospect Research**: Automated company intelligence gathering
- **Sales Engineering Focus**: Technical qualification and strategic questioning