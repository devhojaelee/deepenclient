# DeepenClient Agent Workflow Documentation

## System Overview

DeepenClient is a real-time AI Pre-Sales Engineering agent that analyzes meeting notes incrementally to generate Technical Qualification Briefings. The system uses a 3-step asynchronous workflow to continuously process meeting data and provide strategic insights.

## Architecture Flow Diagram

```mermaid
graph TD
    A[👤 Sales Rep] -->|Enter Meeting Log| B[📝 Step 1: Log Reception]
    B --> C{Raw Logs Queue}
    C --> D[⏰ 30-Second Timer]
    D -->|Auto Trigger| E[📋 Step 2: Log Organization]
    C -->|Manual 'process'| E
    E --> F[🔄 Step 3: Technical Analysis]
    F --> G[📊 Display Results]
    G --> H[💾 Update Global State]
    H --> I[🔄 Continue Loop]
    I --> A
    
    style A fill:#e1f5fe
    style B fill:#f3e5f5
    style E fill:#e8f5e8
    style F fill:#fff3e0
    style G fill:#f1f8e9
```

## Detailed Workflow Components

### 1. System Initialization

```mermaid
sequenceDiagram
    participant Main as Main Process
    participant Graph as LangGraph
    participant Timer as Background Timer
    participant State as Global State
    
    Main->>Graph: create_processing_graph()
    Graph->>Graph: Add organize_node + analyze_node
    Graph->>Graph: Set workflow: organize → analyze → END
    Main->>State: Initialize empty state
    Main->>Timer: Start 30-second timer
    Main->>Main: Start chat interface
```

### 2. Step 1: Meeting Log Reception (Real-time)

```python
# Function: add_meeting_log(log_entry)
# Location: deepenclient_agent.py:268-287
```

```mermaid
flowchart LR
    A[📝 User Input] --> B{Valid Log?}
    B -->|Yes| C[Update raw_meeting_logs]
    B -->|No| D[Show Warning]
    C --> E[Display Status]
    E --> F[📊 Show Recent Logs]
    F --> G[✅ Log Added to Queue]
```

**Key Features:**
- Immediate log capture without processing delay
- Global state update with raw meeting logs list
- Real-time feedback to user
- Thread-safe log accumulation

### 3. Step 2: Log Organization (Every 30 seconds)

```python
# Function: organize_meeting_logs_node(state)
# Location: deepenclient_agent.py:118-168
```

```mermaid
flowchart TD
    A[⏰ Timer Trigger] --> B{Raw Logs Exist?}
    B -->|No| C[⚠️ Skip Processing]
    B -->|Yes| D[📋 Join All Raw Logs]
    D --> E[🤖 LLM Text Processing]
    E --> F[📝 Generate Organized Notes]
    F --> G{Success?}
    G -->|Yes| H[✅ Update State]
    G -->|No| I[❌ Return Original State]
    H --> J[Continue to Analysis]
    
    style E fill:#e3f2fd
    style F fill:#e8f5e8
```

**LLM Processing Details:**
- **Model**: GPT-5 (temperature=0)
- **Purpose**: Organize chronological summary
- **Input**: Raw meeting logs (concatenated)
- **Output**: Coherent, structured meeting summary
- **Error Handling**: Returns original state on failure

### 4. Step 3: Technical Analysis (After Organization)

```python
# Function: analysis_node(state)
# Location: deepenclient_agent.py:171-240
```

```mermaid
flowchart TD
    A[📋 Organized Notes Ready] --> B{Notes Available?}
    B -->|No| C[⚠️ Skip Analysis]
    B -->|Yes| D[📊 Format Prompt Template]
    D --> E[🔄 Include Previous Analysis]
    E --> F[🤖 LLM JSON Processing]
    F --> G[📥 Parse JSON Response]
    G --> H{JSON Valid?}
    H -->|Yes| I[✅ Update Analysis State]
    H -->|No| J[🔧 Try Fallback Parsing]
    J --> K{Fallback Success?}
    K -->|Yes| I
    K -->|No| L[📄 Use Empty Structure]
    L --> I
    I --> M[📊 Display Formatted Results]
    
    style F fill:#fff3e0
    style G fill:#f3e5f5
    style J fill:#ffebee
```

**Analysis Components:**
- **Model**: GPT-5 with JSON response format
- **Template**: DEEPENCLIENT_AGENT_PROMPT_TEMPLATE
- **Output Structure**:
  - Core Business Goal
  - AS-IS and Technical Challenges
  - 3-Level Strategic Questions
- **Robustness**: Multiple JSON parsing fallback strategies

## State Management Architecture

```mermaid
classDiagram
    class GraphState {
        +List~str~ raw_meeting_logs
        +str organized_notes
        +Dict~str,Any~ analysis_json
    }
    
    class GlobalState {
        -GraphState current_state
        +receive_meeting_log()
        +trigger_periodic_processing()
        +display_results()
    }
    
    GraphState ||--|| GlobalState : manages
```

### State Transitions

```mermaid
stateDiagram-v2
    [*] --> Empty: System Start
    Empty --> LogsAccumulated: add_meeting_log()
    LogsAccumulated --> LogsAccumulated: add_meeting_log()
    LogsAccumulated --> NotesOrganized: organize_meeting_logs_node()
    NotesOrganized --> AnalysisComplete: analysis_node()
    AnalysisComplete --> LogsAccumulated: add_meeting_log()
    AnalysisComplete --> AnalysisComplete: analysis_node()
```

## Timer-Based Processing System

```mermaid
sequenceDiagram
    participant Timer as Background Timer
    participant Main as Main Thread
    participant LLM1 as Text LLM
    participant LLM2 as JSON LLM
    participant Display as UI Display
    
    Timer->>Main: Every 30 seconds
    Main->>Main: Check raw_meeting_logs
    alt Has logs
        Main->>LLM1: organize_meeting_logs_node()
        LLM1-->>Main: organized_notes
        Main->>LLM2: analysis_node()
        LLM2-->>Main: analysis_json
        Main->>Display: Format and show results
    else No logs
        Main->>Display: Skip processing message
    end
    Timer->>Timer: Schedule next execution
```

## Error Handling and Resilience

```mermaid
flowchart TD
    A[🔄 Process Start] --> B{Step 2: Organization}
    B -->|Success| C{Step 3: Analysis}
    B -->|Error| D[📄 Return Original State]
    C -->|Success| E[✅ Complete]
    C -->|JSON Parse Error| F[🔧 Try Regex Extraction]
    F -->|Success| E
    F -->|Fail| G[📄 Use Empty Structure]
    G --> E
    D --> H[⚠️ Show Error Message]
    E --> I[📊 Display Results]
    
    style D fill:#ffebee
    style F fill:#fff3e0
    style G fill:#ffebee
```

**Error Recovery Strategies:**
1. **JSON Parsing**: Multiple fallback mechanisms
2. **LLM Failures**: Return original state
3. **Network Issues**: Graceful degradation
4. **State Corruption**: Preserve data integrity

## User Interface Commands

```mermaid
flowchart LR
    A[💬 User Input] --> B{Command Type}
    B -->|Meeting Log| C[📝 add_meeting_log()]
    B -->|'process'| D[🚀 trigger_periodic_processing()]
    B -->|'status'| E[📊 show_current_status()]
    B -->|'quit'| F[👋 final_processing() + exit]
    
    C --> G[✅ Log Added]
    D --> H[🔄 Manual Analysis]
    E --> I[📋 State Display]
    F --> J[💾 Session Summary]
```

## Performance Characteristics

### Processing Timeline
```
T0: Meeting log entry (instant)
T+0-30s: Log accumulation
T+30s: Organization trigger (2-5s processing)
T+35s: Analysis trigger (3-8s processing)
T+43s: Results display
```

### Resource Usage
- **Memory**: O(n) where n = number of meeting logs
- **API Calls**: 2 per processing cycle (organize + analyze)
- **Concurrency**: Single background timer thread
- **State Size**: JSON structure + concatenated logs

## Integration Points

```mermaid
graph LR
    A[Environment Variables] --> B[OpenAI API]
    B --> C[GPT-5 Models]
    C --> D[LangGraph Processing]
    D --> E[State Management]
    E --> F[UI Display]
    F --> G[User Interaction]
    G --> A
    
    H[.env File] --> A
    I[pyboxen] --> F
    J[threading] --> D
```

## System Dependencies

### Core Dependencies
- **langgraph**: StateGraph workflow engine
- **langchain-openai**: GPT-5 model integration
- **python-dotenv**: Environment configuration
- **pyboxen**: Result formatting and display

### Environment Requirements
- **OPENAI_API_KEY**: Required for GPT-5 access
- **Python 3.8+**: Type hints and async support

## Performance Optimization Notes

1. **Parallel Processing**: Organization and analysis run sequentially (dependency)
2. **State Efficiency**: In-memory state management for real-time performance
3. **LLM Optimization**: Separate text/JSON models for appropriate tasks
4. **Timer Management**: Daemon threads prevent hanging on exit
5. **Error Resilience**: Multiple fallback strategies maintain system stability

## Future Enhancement Opportunities

1. **Parallel Analysis**: Separate analysis threads for different aspects
2. **Persistent Storage**: Database integration for session continuity
3. **Real-time WebSocket**: Live updates to connected clients
4. **Advanced Parsing**: More sophisticated JSON extraction methods
5. **Configurable Intervals**: User-adjustable processing frequency