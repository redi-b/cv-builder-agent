# User Guide - CV Builder Agent

## Getting Started

### Prerequisites
- Python 3.10 or higher
- A free Groq API key ([get one here](https://console.groq.com/keys))

### Installation

```bash
cd cv-builder-agent

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Setup API key
cp .env.example .env
# Edit .env with your GROQ_API_KEY
```

---

## Running the Agent

### Interactive Mode
```bash
python -m src.main
```
This shows a menu with options to start new sessions, resume previous ones, or view the workflow diagram.

### Command Line Options
```bash
python -m src.main --new          # Start fresh
python -m src.main --resume abc123  # Resume session
python -m src.main --list         # List sessions
python -m src.main --diagram      # View workflow
```

---

## Workflow Guide

### Step 1: Enter Your Information

You'll be prompted to enter:
- **Personal Info**: Name, email, phone
- **Professional Summary**: 2-3 sentence overview
- **Skills**: Comma-separated list
- **Experience**: Job title, company, duration, description (can add multiple)
- **Education**: Degree, institution, year (can add multiple)

### Step 2: Paste Job Description

Copy the job posting you're applying to and paste it when prompted. Press Enter twice when done.

### Step 3: Review AI Analysis

The AI will analyze the job and extract:
- Required skills
- Key qualifications
- Main responsibilities
- Keywords to include

### Step 4: Review Generated CV

The AI generates a tailored CV. You'll see a quality score and the CV preview.

### Step 5: Make Your Decision

You have three options:

| Option | What Happens |
|--------|--------------|
| **Approve** | CV is saved and exported |
| **Reject** | Provide feedback, CV is regenerated |
| **Edit** | Make manual changes, then export |

### Step 6: Export

Choose export formats:
- Markdown (`.md`) - Best for further editing
- JSON (`.json`) - Structured data with metadata
- Text (`.txt`) - Plain text for any system

Files are saved to the `exports/` folder.

---

## Tips for Best Results

1. **Be Specific in Skills**: List technical skills, tools, and frameworks
2. **Quantify Experience**: Include numbers in job descriptions (e.g., "Led team of 5")
3. **Match Keywords**: The AI prioritizes keywords from the job posting
4. **Use Feedback Loop**: If rejected, be specific about what to change

---

## Resuming Sessions

If you close the program mid-way, your progress is saved. To resume:

```bash
python -m src.main --list    # Find your session ID
python -m src.main --resume abc123
```

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "GROQ_API_KEY not found" | Create `.env` file with your API key |
| Session not saving | Check write permissions in `data/sessions/` |
| Quality score too low | Add more detail to your experience descriptions |
