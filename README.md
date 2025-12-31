# CV Builder Agent

An AI-powered CV/Resume customizer built with **LangGraph** that tailors your resume to specific job postings.

![Graph Diagram](graph_diagram.png)

## Features

- **Flexible Input** - Two modes: Chat (free-form) or Guided (step-by-step). Support for file reading.
- **Smart Extraction** - AI extracts info from chat, files, and job postings
- **Missing Info Handling** - Intelligent HITL loop to ask only for missing required information
- **Job Analysis** - AI extracts key requirements from job descriptions
- **CV Generation** - Creates tailored CVs matching job requirements
- **Quality Loop** - Automatic retry if quality is below threshold
- **Human-in-the-Loop** - Review, approve, reject, or edit at key decision points
- **Direct Resume** - Jump straight to review if a CV was already generated in a previous session
- **Multi-Format Export** - Save as PDF, DOCX, Markdown, JSON, or plain text
- **Persistence** - Save and resume sessions with SQLite checkpointing
- **Execution Logging** - Track all node transitions and decisions

## Quick Start

### 1. Setup

```bash
cd cv-builder-agent

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env and add your Groq API key
```

### 2. Get a Free API Key

1. Visit [Groq Console](https://console.groq.com/keys)
2. Sign up for free and create an API key
3. Add to your `.env` file: `GROQ_API_KEY=your_key_here`

### 3. Run

```bash
# Start a new session
python -m src.main --new

# Or use interactive menu
python -m src.main
```

## Input Modes

| Mode | Description |
|------|-------------|
| **Chat** | Describe yourself freely, mention file paths to read from |
| **Guided** | Step-by-step prompts with AI-generated suggestions |

| Command | Description |
|---------|-------------|
| `--new` | Start a new CV building session |
| `--resume ID` | Resume a saved session |
| `--list` | List all saved sessions |
| `--diagram` | Show the workflow diagram |

### Workflow

1. **Input Collection** - Enter info via Chat or Guided mode (supports file reading)
2. **Info Extraction** - AI parses your input into structured data
3. **Missing Info Check** - (HITL) If critical info is missing, the agent asks for it
4. **Job Analysis** - AI extracts requirements from the job description
5. **CV Generation** - AI creates a tailored CV
6. **Quality Check** - Automatic quality validation
7. **Human Review** - Interactive review: Approve, Refine (AI), Edit (Editor), or Regenerate
8. **Export** - Save as PDF, DOCX, Markdown, or JSON

## Project Structure

```
cv-builder-agent/
├── src/
│   ├── main.py           # CLI entry point
│   ├── graph.py          # LangGraph definition
│   ├── state.py          # State schema
│   ├── persistence.py    # SQLite checkpointing
│   ├── logger.py         # Execution tracking
│   ├── utils/            # Helper utilities
│   └── nodes/            # Graph nodes
│       ├── input_collector.py
│       ├── info_extractor.py
│       ├── missing_info_hitl.py
│       ├── job_analyzer.py
│       ├── cv_generator.py
│       ├── quality_checker.py
│       ├── hitl_approval.py
│       └── export_tool.py
├── exports/              # Generated CVs
├── data/sessions/        # Saved sessions
└── docs/                 # Documentation
```

## Features

- 8 nodes (Input, LLM x3, Conditional, HITL x2, Tool)
- State management with SQLite persistence
- Branching (quality check) and loops (retry/feedback)
- Human-in-the-loop with interrupt()
- CLI interface with Rich formatting
- Execution logging and tracking
