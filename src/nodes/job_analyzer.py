"""Job analyzer node - extracts key requirements from job description using LLM."""
import os
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from rich.console import Console
from rich.panel import Panel
from src.state import CVBuilderState

console = Console()


def job_analyzer(state: CVBuilderState) -> dict:
    """Analyze job description and extract key requirements.
    
    This node uses the LLM to:
    - Parse the job description
    - Extract required skills and qualifications
    - Identify key responsibilities
    - Understand company culture hints
    """
    console.print(Panel(
        "[bold yellow]Analyzing Job Requirements...[/bold yellow]",
        border_style="yellow"
    ))
    
    # Initialize LLM
    llm = ChatGroq(
        model="llama-3.1-8b-instant",
        temperature=0.3,
        api_key=os.getenv("GROQ_API_KEY")
    )
    
    # Create analysis prompt
    system_prompt = """You are an expert HR analyst and career coach. 
Analyze the job description and extract structured information.
Be concise and focus on actionable insights for CV customization."""

    analysis_prompt = f"""Analyze this job posting and extract:

1. **Required Skills** (technical and soft skills)
2. **Key Qualifications** (education, experience level, certifications)
3. **Main Responsibilities** (what the role involves)
4. **Keywords to Include** (important terms to match in the CV)
5. **Company Culture Hints** (values, work style if mentioned)

Job Title: {state.get('job_title', 'Not specified')}
Company: {state.get('job_company', 'Not specified')}

Job Description:
{state.get('job_description', '')}

Provide a structured analysis that will help tailor a CV for this role."""

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=analysis_prompt)
    ]
    
    # Get LLM response
    response = llm.invoke(messages)
    analysis = response.content
    
    # Extract requirements as a list (simplified extraction)
    requirements = extract_requirements(analysis)
    
    # Display analysis
    console.print(Panel(
        analysis,
        title="[bold]Job Analysis Results[/bold]",
        border_style="green"
    ))
    
    return {
        "job_requirements": requirements,
        "messages": [HumanMessage(content=f"Job Analysis:\n{analysis}")],
        "current_node": "job_analyzer"
    }


def extract_requirements(analysis: str) -> list[str]:
    """Extract key requirements from the analysis text."""
    requirements = []
    
    # Simple extraction - look for bullet points and key phrases
    lines = analysis.split("\n")
    for line in lines:
        line = line.strip()
        if line.startswith(("-", "*", "•")) or line.startswith(tuple("123456789")):
            # Clean the line
            clean = line.lstrip("-*•0123456789.) ")
            if clean and len(clean) > 5:
                requirements.append(clean)
    
    # If no bullets found, take first 10 non-empty lines
    if not requirements:
        requirements = [l.strip() for l in lines if l.strip()][:10]
    
    return requirements[:15]  # Limit to 15 requirements
