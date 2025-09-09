# ClientScan Web Interface

A Next.js web application that provides a modern interface for the ClientScan AI-powered B2B sales intelligence system.

## Features

- **Clean Web Interface**: Modern, responsive design using Tailwind CSS
- **Real-time Research**: Connects to Python backend for live company analysis
- **Structured Reports**: Displays both quick sales briefings and comprehensive narrative reports
- **Process Transparency**: Shows intermediate analysis steps from specialist agents
- **Error Handling**: Graceful error handling with user-friendly messages

## Setup

### Prerequisites

1. **Python Backend**: Ensure the Python agent system is working in the parent directory
2. **API Keys**: Required environment variables in `../.env`:
   - `TAVILY_API_KEY`
   - `OPENAI_API_KEY` 
   - `DART_API_KEY`

### Installation

1. **Install dependencies**:
   ```bash
   npm install --legacy-peer-deps
   ```

2. **Start the development server**:
   ```bash
   npm run dev
   ```

3. **Open the application**:
   Navigate to [http://localhost:3000](http://localhost:3000)

## Usage

1. **Enter Company Name**: Type in the company name you want to research (supports both Korean and English names)
2. **Click Research**: The system will run the multi-agent analysis
3. **View Results**: 
   - **Analysis Process**: See the intermediate steps from each specialist agent
   - **Sales Strategy Report**: Quick briefing with actionable insights for sales meetings
   - **Comprehensive Narrative Report**: Deep dive analysis with detailed findings

## Architecture

- **Frontend**: Next.js 15 with React 19, TypeScript, and Tailwind CSS
- **API Layer**: Next.js API routes that interface with Python backend
- **Backend**: Python multi-agent system using LangGraph
- **Styling**: Tailwind CSS with Lucide React icons

## API Integration

The web interface communicates with the Python backend through:
- **API Route**: `/api/research` (POST)
- **Python Script**: `../api_main.py` (modified version of main.py for API integration)
- **Data Flow**: Web form → API route → Python agents → Structured response → Web display

## Development

### Project Structure
```
src/
├── app/
│   ├── api/research/route.ts    # API endpoint for Python backend integration
│   ├── page.tsx                 # Main application page
│   └── layout.tsx               # Root layout
└── components/                  # (Future component organization)
```

### Key Components
- **Research Form**: Company name input with loading states
- **Results Display**: Structured presentation of analysis results
- **Error Handling**: User-friendly error messages and retry functionality

## Dependencies

- **React/Next.js**: Latest versions for modern React features
- **Axios**: HTTP client for API requests
- **Lucide React**: Modern icon library
- **Tailwind CSS**: Utility-first CSS framework

## Notes

- The web interface maintains the same functionality as the console version
- All analysis is performed by the Python backend agents
- Results are parsed and formatted for web display
- Loading states provide feedback during the (potentially long) analysis process
