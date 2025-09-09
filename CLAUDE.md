# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a multi-agent AI system for B2B sales intelligence that researches companies using specialized agents. The system is designed as a comprehensive research platform with both standalone Python research capabilities and a web application interface. It uses DuckDuckGo search instead of Tavily as the primary data source.

## Architecture

### Core Multi-Agent Research System
The system follows an adaptive multi-agent architecture using LangGraph StateGraph with LLM-powered intelligence:

1. **Smart Collector Node** (`agent_graph.py:548-610`): LLM-powered data collection using DuckDuckGo search with company profiling and official English name detection
2. **Industry Analyst Node** (`agent_graph.py:615-698`): Uses configurable LLM to analyze company industry and business model  
3. **Financial Analyst Node** (`agent_graph.py:700-775`): Uses LLM to analyze financial news and investment signals
4. **HR Analyst Node** (`agent_graph.py:777-853`): Uses LLM to research hiring trends and organizational changes
5. **Sales Strategist Node** (`agent_graph.py:857-908`): Synthesizes all data into actionable B2B sales insights
6. **Supervisor Node** (`agent_graph.py:910-958`): LLM-based quality evaluation and gap analysis
7. **Story Synthesizer Node** (`agent_graph.py:960-1033`): Creates comprehensive narrative reports

The workflow features intelligent data collection with company profiling, automatic English name detection, gap-driven targeted searches, and adaptive quality control with multiple iteration support.

### Multi-Provider LLM Support
The system supports both OpenAI and Ollama providers:
- **OpenAI**: GPT-4-turbo for complex analysis, GPT-4o-mini for lighter tasks
- **Ollama**: Configurable models with API key support for self-hosted deployments
- **Provider Selection**: Environment variable controlled (`LLM_PROVIDER=openai|ollama`)

### Web Application
- **Next.js Frontend** (`agent-prepper-web/`): Modern web interface using Next.js 15.5.2
- **Python API Backend** (`api_main.py`): RESTful integration with the research system
- **SQLite Database** (`database/models.py`): Lightweight database for research data persistence

## Commands

### Setup and Dependencies
```bash
# Install Python dependencies
pip install -r requirements.txt

# Set up environment variables
# Create .env file with required API keys (see Environment Variables section)

# For web application, install Node.js dependencies
cd agent-prepper-web
npm install --legacy-peer-deps
```

### Running the Application

#### Standalone Research System
```bash
# Run the interactive research application
python main.py

# Run with command line argument
python main.py "Company Name"

# Run via API (for web integration)
python api_main.py "Company Name" [user_id]
```

#### Web Application  
```bash
# Start the web frontend (in agent-prepper-web directory)
cd agent-prepper-web
npm run dev          # Development server on http://localhost:3000

# Production build
npm run build        # Build for production
npm run start        # Start production server
```

#### Database Setup
```bash
# Initialize SQLite database schema (automatic on first run)
python database/models.py

# Test database connection
python -c "from database.models import DatabaseConnection, init_database; init_database(); print('Database initialized successfully!')"
```

### Testing and Development
```bash
# Test Ollama connection (if using Ollama provider)
python test_ollama.py

# Web application development commands (in agent-prepper-web/)
cd agent-prepper-web
npm run lint         # Run ESLint
```

## Key Components

### State Management
The `AgentState` TypedDict (`agent_graph.py:109-125`) defines shared state with comprehensive fields:
- Company research data (`industry_report`, `financial_report`, `hr_report`)
- Official company name tracking (`official_names`)
- Data gap analysis and targeted search queries
- Final outputs (`final_insight`, `narrative_report`)
- Iteration tracking for adaptive feedback loops

### LLM Integration and Fallbacks
- **Configurable LLM Provider** (`agent_graph.py:21-75`): Supports OpenAI and Ollama with environment-based selection
- **Robust JSON Parsing**: Enhanced JSON extraction with fallback handling for different LLM response formats
- **DuckDuckGo Search**: Primary data source using `duckduckgo-search` library
- **Company Name Intelligence**: LLM-powered official English name detection and validation

### Adaptive Quality Control System
The supervisor node (`agent_graph.py:910-958`) implements intelligent analysis:
- LLM-based data quality evaluation (0.0-1.0 scoring)
- Automated gap identification and targeted search query generation  
- Prevents infinite loops with maximum iteration limits (default: 2)
- Smart query generation for missing data areas

### Database and Persistence
- **SQLite Database** (`database/models.py`): Context manager-based connection handling
- **User-specific Data Isolation**: Company research data separated by user_id
- **JSON Storage**: Flexible research data storage with structured access methods

## Environment Variables Required

```env
# LLM Provider Configuration
LLM_PROVIDER=openai                    # or "ollama" for self-hosted models
OPENAI_API_KEY=your_openai_api_key     # Required for OpenAI provider

# Ollama Configuration (when LLM_PROVIDER=ollama)
OLLAMA_BASE_URL=http://localhost:15000 # Ollama server URL
OLLAMA_MODEL=deepseek-r1:8b           # Model name
OLLAMA_API_KEY=your_ollama_key        # Optional API key for secured Ollama instances
```

## Development Notes

### Research System Design
- **Multi-Provider LLM Support**: Seamless switching between OpenAI and Ollama providers
- **Intelligent Search Strategy**: LLM-powered company profiling and customized query generation
- **Robust Error Handling**: Extensive JSON parsing fallbacks and connection error recovery
- **Adaptive Iteration**: Quality-based feedback loops with targeted data collection
- **Official Name Detection**: LLM validates and finds accurate English company names
- **Korean/English Support**: Bilingual analysis capabilities with Korean output preference

### Web Application Architecture  
- **Next.js 15.5.2** with TypeScript support and React 19.1.0
- **TailwindCSS v4** for modern styling with PostCSS integration
- **Recharts** for data visualization and analytics dashboards
- **Axios** for HTTP API communication with Python backend
- **Lucide React** for consistent modern iconography

### Backend Architecture
- **LangChain/LangGraph**: Agent orchestration and state management
- **DuckDuckGo Search**: Primary data collection source (no API key required)
- **SQLite**: Lightweight database with context manager patterns
- **Python-dotenv**: Environment variable management

## File Structure Overview

### Core Research Files
- `agent_graph.py` - Main multi-agent workflow with LangGraph StateGraph and LLM integration
- `main.py` - Interactive standalone research application
- `api_main.py` - API-compatible research endpoint for web integration

### Database & Persistence
- `database/models.py` - SQLite schema and context manager-based database operations

### Web Application  
- `agent-prepper-web/` - Next.js 15.5.2 frontend with TypeScript and Tailwind CSS v4
- `agent-prepper-web/src/app/api/research/route.ts` - API endpoint for Python backend integration
- `agent-prepper-web/package.json` - Node.js dependencies and modern React setup

### Configuration & Testing
- `requirements.txt` - Python dependencies (10 core packages including LangChain/LangGraph)
- `test_ollama.py` - Ollama connection testing utility
- `.env` - Environment variables (LLM provider configuration and API keys)

## Key Architecture Patterns

### Error Resilience
The system implements comprehensive error handling:
- **JSON Response Parsing**: Multiple fallback strategies for different LLM response formats
- **Search Fallbacks**: Graceful degradation when search queries fail  
- **Provider Switching**: Seamless fallback between OpenAI and Ollama providers
- **Database Transactions**: Context manager patterns for safe database operations

### Intelligent Data Flow
1. **Company Profiling**: LLM analyzes basic search results to determine company characteristics
2. **Smart Query Generation**: Customized search queries based on company profile
3. **Quality Assessment**: LLM evaluates data completeness and identifies gaps
4. **Targeted Collection**: Additional searches focused on missing information areas
5. **Multi-format Output**: Both quick sales briefings and comprehensive narrative reports