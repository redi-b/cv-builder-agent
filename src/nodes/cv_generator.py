"""CV generator node - creates tailored CV content using LLM."""
import os
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from src.state import CVBuilderState

console = Console()


def cv_generator(state: CVBuilderState) -> dict:
    """Generate a tailored CV based on user profile and job requirements.
    
    This node creates:
    - A professional summary tailored to the job
    - Skills section highlighting relevant abilities
    - Experience section emphasizing relevant accomplishments
    - Education section
    - All in Markdown format
    """
    retry_count = state.get("retry_count", 0)
    human_feedback = state.get("human_feedback", "")
    
    console.print(Panel(
        f"[bold magenta]Generating Tailored CV...[/bold magenta]" + 
        (f"\n[dim]Attempt {retry_count + 1} - Incorporating feedback[/dim]" if retry_count > 0 else ""),
        border_style="magenta"
    ))
    
    # Initialize LLM
    llm = ChatGroq(
        model="llama-3.1-8b-instant",
        temperature=0.7,
        api_key=os.getenv("GROQ_API_KEY")
    )
    
    # Build the prompt
    system_prompt = """You are an expert CV/resume writer with years of experience in HR and recruitment.
Create professional, ATS-friendly CVs that highlight relevant experience and skills.
Use action verbs, quantify achievements where possible, and tailor content to the target role.
Output the CV in clean Markdown format."""

    # Format user information
    experience_text = format_experience(state.get("user_experience", []))
    education_text = format_education(state.get("user_education", []))
    skills_text = ", ".join(state.get("user_skills", []))
    requirements_text = "\n".join(f"- {r}" for r in state.get("job_requirements", []))
    
    generation_prompt = f"""Create a tailored CV/resume for this candidate applying to the specified role.

**Candidate Information:**
- Name: {state.get('user_name', '')}
- Email: {state.get('user_email', '')}
- Phone: {state.get('user_phone', '')}
- Current Summary: {state.get('user_summary', 'Not provided')}
- Skills: {skills_text}

**Work Experience:**
{experience_text}

**Education:**
{education_text}

**Target Position:**
- Title: {state.get('job_title', '')}
- Company: {state.get('job_company', '')}

**Key Job Requirements to Address:**
{requirements_text}

{"**Previous Feedback to Incorporate:**" + chr(10) + human_feedback if human_feedback else ""}

Generate a complete, professional CV in Markdown format. Include:
1. Header with contact info
2. Professional Summary (tailored to the role)
3. Skills (highlighting those matching job requirements)
4. Professional Experience (emphasizing relevant achievements)
5. Education

Make sure the CV:
- Is ATS-friendly with clear section headers
- Uses bullet points for achievements
- Incorporates keywords from the job requirements
- Is concise but comprehensive (1-2 pages worth of content)
"""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=generation_prompt)
    ]
    
    # Get LLM response
    response = llm.invoke(messages)
    generated_cv = response.content
    
    # Display preview
    console.print("\n")
    console.print(Panel(
        Markdown(generated_cv),
        title="[bold]Generated CV Preview[/bold]",
        border_style="green",
        padding=(1, 2)
    ))
    
    return {
        "generated_cv": generated_cv,
        "retry_count": retry_count + 1,
        "messages": [HumanMessage(content=f"Generated CV (attempt {retry_count + 1})")],
        "current_node": "cv_generator"
    }


def format_experience(experience: list[dict]) -> str:
    """Format experience list for the prompt."""
    if not experience:
        return "No experience provided"
    
    formatted = []
    for exp in experience:
        formatted.append(f"""
**{exp.get('title', '')}** at {exp.get('company', '')}
Duration: {exp.get('duration', '')}
{exp.get('description', '')}
""")
    return "\n".join(formatted)


def format_education(education: list[dict]) -> str:
    """Format education list for the prompt."""
    if not education:
        return "No education provided"
    
    formatted = []
    for edu in education:
        formatted.append(f"- {edu.get('degree', '')} from {edu.get('institution', '')} ({edu.get('year', '')})")
    return "\n".join(formatted)
