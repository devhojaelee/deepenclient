# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

DeepenClient is a real-time AI Pre-Sales Engineering agent that analyzes meeting notes incrementally to generate Technical Qualification Briefings. The system empowers non-expert salespeople by providing continuously updated analysis and strategic questions during B2B sales meetings.

## Architecture

### Core Agent System
The DeepenClient Agent implements a 3-step asynchronous workflow using LangGraph StateGraph:

1. **Note Accumulation** (`deepenclient_agent.py:268-287`): Real-time reception of meeting logs from sales representatives
2. **Log Organization** (`deepenclient_agent.py:118-168`): Periodic LLM-powered organization of raw meeting logs every 30 seconds
3. **Technical Analysis** (`deepenclient_agent.py:171-240`): Generation of technical qualification briefing after organization

The system uses a global state management pattern with asynchronous processing cycles.

### LLM Integration
- **Text LLM**: GPT-5 at temperature=0 for meeting log organization
- **JSON LLM**: GPT-5 with JSON response format for structured analysis output
- **Dual Provider Support**: OpenAI integration with environment-based configuration
- **Robust JSON Parsing**: Multiple fallback strategies for different LLM response formats

### State Management
The `GraphState` TypedDict (`deepenclient_agent.py:73-78`) defines the core state structure:
- `raw_meeting_logs`: List of raw meeting entries from salesperson
- `organized_notes`: LLM-organized summary of meeting progress
- `analysis_json`: Structured technical qualification briefing

## Commands

### Setup and Dependencies
```bash
# Install core Python dependencies (using requirements.txt)
pip install -r requirements.txt

# Or individual packages:
pip install langgraph langchain langchain-openai python-dotenv pyboxen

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
# Run the interactive DeepenClient Agent
python deepenclient_agent.py

# The system provides these commands during operation:
# • Enter meeting logs line by line (real-time processing)
# • 'process' - trigger immediate analysis
# • 'status' - view current system state
# • 'quit' - exit with final processing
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

# Check web setup
cd web && npm run format:check
```

## Key Components

### Asynchronous Workflow Engine
The system implements a sophisticated 3-step workflow with timing controls:

**Step 1 - Real-time Log Reception**:
- Immediate capture of meeting logs via `add_meeting_log()` function
- Global state updates without processing delays
- Thread-safe log accumulation

**Step 2 - Periodic Organization** (Every 30 seconds):
- LLM-powered log organization using `organize_meeting_logs_node()`
- Chronological structuring with duplicate removal
- Coherent summary generation preserving technical details

**Step 3 - Technical Analysis** (After organization):
- Structured JSON output generation via `analysis_node()`
- Integration of previous analysis for incremental updates
- Multi-layered qualification questions (Level 1, 2, 3)

### LangGraph StateGraph Implementation
The processing workflow (`deepenclient_agent.py:242-262`) uses LangGraph for:
- **Sequential Node Execution**: organize → analyze → END
- **State Persistence**: Maintained across processing cycles
- **Error Recovery**: Graceful fallback handling
- **Compiled Graph**: Single-instance processing pipeline

### Technical Qualification Analysis Engine
The core prompt template (`deepenclient_agent.py:29-71`) generates structured briefings with:

**Business Goal Analysis**:
- Core business objectives identification
- AS-IS technical situation hypotheses
- Technical challenge categorization

**Strategic Question Generation**:
- Level 1: Surface-level business questions
- Level 2: Technical depth questions  
- Level 3: Strategic implementation questions
- Intent-driven question design for sales conversations

### Interactive Chat Interface
The chat system (`deepenclient_agent.py:353-464`) provides:
- **Real-time Input**: Line-by-line meeting log entry
- **Background Processing**: Timer-driven analysis every 30 seconds
- **Manual Triggers**: On-demand processing commands
- **Status Monitoring**: Current state and processing timeline
- **Session Management**: Graceful exit with final analysis

## Development Patterns

### Error Resilience
Comprehensive error handling throughout the system:
- **JSON Parsing Fallbacks**: Multiple strategies for LLM response parsing including markdown code block extraction and regex-based JSON extraction
- **LLM Call Protection**: Try-catch blocks around all LLM interactions with fallback structures
- **State Preservation**: Original state returned on processing failures
- **Graceful Degradation**: Empty structures provided when analysis fails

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
- `deepenclient_agent.py` - Main DeepenClient Agent with 3-step workflow implementation
- `api_server.py` - FastAPI web server providing REST endpoints for web frontend
- `deepenclient_agent_gemini.py` - Alternative implementation using Gemini model
- `database/models.py` - SQLite schema and context manager-based database operations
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
  - `pages/Dashboard.tsx` - Main dashboard component
  - `lib/utils.ts` - Utility functions (cn helper)
  - `index.css` - Global styles with Pretendard font

### Configuration Files
- `requirements.txt` - Python dependencies (10 packages including LangChain/LangGraph)
- `plan.md` - Korean development plan outlining 3-phase service development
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
- **Phase 1** (Pre-meeting): Company research and industry analysis - NOT CURRENTLY IMPLEMENTED
- **Phase 2** (During meeting): Real-time meeting analysis - CURRENT IMPLEMENTATION
- **Phase 3** (Post-meeting): Report generation and export - PARTIALLY IMPLEMENTED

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
- **REST API Communication**: HTTP endpoints for meeting logs, summaries, and questions
- **Session Management**: UUID-based session tracking with thread-safe state management
- **Real-time Updates**: Frontend polls API every 5 minutes for auto-analysis
- **CORS Enabled**: Cross-origin requests allowed from React development server
- **State Synchronization**: Shared DeepenClient Agent instance between web and terminal

### API Endpoints (api_server.py)
```bash
GET  /                    # API health check and session info
POST /api/meeting-logs    # Add meeting log entries
GET  /api/meeting-logs    # Retrieve all meeting logs for session
GET  /api/summary         # Get organized meeting summary
POST /api/process-summary # Trigger manual analysis processing
GET  /api/questions       # Generate strategic questions from analysis
```

### Startup Scripts
```bash
# Make startup script executable (first time only)
chmod +x start.sh

# Comprehensive system startup (recommended)
./start.sh
# Starts: API server (port 8000) + Web frontend (port 3000)
# Handles: Environment validation, process management, graceful shutdown
```