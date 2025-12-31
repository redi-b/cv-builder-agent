"""Info extractor node - extracts structured information from raw input using LLM."""
import os
import json
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from src.state import CVBuilderState

console = Console()


def info_extractor(state: CVBuilderState) -> dict:
    """Extract structured information from user's free-form input.
    
    This node looks for:
    - Candidate Info (Name, Email, Skills, Experience)
    """
    console.print(Panel(
        "[bold yellow]Analyzing Your Information...[/bold yellow]",
        border_style="yellow"
    ))
    
    raw_input = state.get("raw_input", "")
    
    # Initialize LLM
    llm = ChatGroq(
        model="llama-3.1-8b-instant",
        temperature=0.1,
        api_key=os.getenv("GROQ_API_KEY")
    )
    
    extraction_prompt = f"""Extract information from this input:

INPUT:
{raw_input}

Return a SINGLE JSON object with these fields:
{{
    "name": "Full name",
    "email": "Email or null",
    "phone": "Phone or null",
    "summary": "Summary or null",
    "skills": ["list", "of", "skills"],
    "experience": [
        {{ "title": "...", "company": "...", "duration": "...", "description": "..." }}
    ],
    "education": [
        {{ "degree": "...", "institution": "...", "year": "..." }}
    ],
    "target_job_title": "Job title or null",
    "target_job_company": "Job company or null",
    "target_job_description": "Job description or null"
}}

Required fields: name, email, skills.
Return ONLY the JSON."""

    response = llm.invoke([
        SystemMessage(content="You are an expert JSON extractor."),
        HumanMessage(content=extraction_prompt)
    ])
    
    # Parse JSON response
    try:
        json_text = response.content.strip()
        if json_text.startswith("```"):
            json_text = json_text.split("```")[1]
            if json_text.startswith("json"):
                json_text = json_text[4:]
        extracted = json.loads(json_text.strip())
    except json.JSONDecodeError:
        console.print("[red]Extraction failed. Using raw input fallback.[/red]")
        extracted = {}

    # Determine what's missing
    missing_fields = []
    if not extracted.get("name") and not state.get("user_name"): missing_fields.append("name")
    if not extracted.get("email") and not state.get("user_email"): missing_fields.append("email")
    if not extracted.get("skills") and not state.get("user_skills"): missing_fields.append("skills")
    if not extracted.get("summary") and not state.get("user_summary"): missing_fields.append("summary")
    if not extracted.get("target_job_title") and not state.get("job_title"): missing_fields.append("job_title")
    if not extracted.get("target_job_company") and not state.get("job_company"): missing_fields.append("job_company")
    if not extracted.get("target_job_description") and not state.get("job_description"): missing_fields.append("job_description")
    
    # Display results
    display_extraction_results(extracted, missing_fields)
    
    return {
        "user_name": extracted.get("name", state.get("user_name", "")),
        "user_email": extracted.get("email", state.get("user_email", "")),
        "user_phone": extracted.get("phone", state.get("user_phone", "")),
        "user_skills": extracted.get("skills", state.get("user_skills", [])),
        "user_experience": extracted.get("experience", state.get("user_experience", [])),
        "user_education": extracted.get("education", state.get("user_education", [])),
        "user_summary": extracted.get("summary", state.get("user_summary", "")),
        "job_title": extracted.get("target_job_title", state.get("job_title", "")),
        "job_company": extracted.get("target_job_company", state.get("job_company", "")),
        "job_description": extracted.get("target_job_description", state.get("job_description", "")),
        
        "extraction_complete": len(missing_fields) == 0,
        "missing_fields": missing_fields,
        "current_node": "info_extractor"
    }


def display_extraction_results(candidate: dict, missing: list):
    table = Table(title="Extracted Information", border_style="green")
    table.add_column("Field", style="cyan")
    table.add_column("Status", justify="center")
    
    table.add_row("Name", "✓" if candidate.get("name") else "✗")
    table.add_row("Email", "✓" if candidate.get("email") else "✗")
    table.add_row("Skills", "✓" if candidate.get("skills") else "✗")
    table.add_row("Experiences", str(len(candidate.get("experience", []))))
    table.add_row("Education", str(len(candidate.get("education", []))))
    table.add_row("Job Title", "✓" if candidate.get("job_title") else "✗")
    table.add_row("Job Company", "✓" if candidate.get("job_company") else "✗")
    table.add_row("Job Description", "✓" if candidate.get("job_description") else "✗")
    
    console.print(table)
    if missing:
        console.print(f"[yellow]Missing: {', '.join(missing)}[/yellow]")
