"""Quality checker node - validates CV quality and decides on retry/approval."""
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from src.state import CVBuilderState

console = Console()


def quality_checker(state: CVBuilderState) -> dict:
    """Check the quality of the generated CV.
    
    This conditional node evaluates:
    - Presence of required sections
    - Keyword matching with job requirements
    - Content length appropriateness
    - Overall structure
    
    Returns a quality score and determines next routing.
    """
    console.print(Panel(
        "[bold cyan]🔎 Checking CV Quality...[/bold cyan]",
        border_style="cyan"
    ))
    
    generated_cv = state.get("generated_cv", "")
    job_requirements = state.get("job_requirements", [])
    
    # Quality checks
    checks = {}
    
    # 1. Check for required sections
    required_sections = ["summary", "skills", "experience", "education"]
    section_score = 0
    for section in required_sections:
        if section.lower() in generated_cv.lower():
            section_score += 1
    checks["sections"] = section_score / len(required_sections)
    
    # 2. Check content length (should be substantial)
    word_count = len(generated_cv.split())
    if word_count < 100:
        checks["length"] = 0.3
    elif word_count < 300:
        checks["length"] = 0.7
    else:
        checks["length"] = 1.0
    
    # 3. Check keyword matching
    if job_requirements:
        matched = 0
        for req in job_requirements[:10]:  # Check first 10 requirements
            # Check if any significant word from the requirement is in the CV
            req_words = [w.lower() for w in req.split() if len(w) > 4]
            for word in req_words:
                if word in generated_cv.lower():
                    matched += 1
                    break
        checks["keywords"] = matched / min(len(job_requirements), 10)
    else:
        checks["keywords"] = 0.5  # Neutral if no requirements
    
    # 4. Check for contact information
    has_email = "@" in generated_cv
    has_name = state.get("user_name", "").split()[0].lower() in generated_cv.lower() if state.get("user_name") else False
    checks["contact"] = (1 if has_email else 0) + (1 if has_name else 0)
    checks["contact"] = checks["contact"] / 2
    
    # Calculate overall score
    weights = {"sections": 0.3, "length": 0.2, "keywords": 0.3, "contact": 0.2}
    quality_score = sum(checks[k] * weights[k] for k in checks)
    
    # Generate feedback
    feedback_items = []
    if checks["sections"] < 1.0:
        feedback_items.append("Missing some required sections (summary, skills, experience, education)")
    if checks["length"] < 0.7:
        feedback_items.append("CV content seems too brief")
    if checks["keywords"] < 0.5:
        feedback_items.append("Could include more keywords from job requirements")
    if checks["contact"] < 1.0:
        feedback_items.append("Contact information may be incomplete")
    
    quality_feedback = "; ".join(feedback_items) if feedback_items else "CV meets quality standards"
    
    # Display quality report
    display_quality_report(checks, quality_score, quality_feedback)
    
    return {
        "quality_score": quality_score,
        "quality_feedback": quality_feedback,
        "current_node": "quality_checker"
    }


def display_quality_report(checks: dict, score: float, feedback: str):
    """Display a quality report table."""
    table = Table(title="Quality Assessment", border_style="cyan")
    table.add_column("Check", style="cyan")
    table.add_column("Score", justify="center")
    table.add_column("Status", justify="center")
    
    check_names = {
        "sections": "Required Sections",
        "length": "Content Length",
        "keywords": "Keyword Matching",
        "contact": "Contact Info"
    }
    
    for check, value in checks.items():
        status = "✅" if value >= 0.7 else "⚠️" if value >= 0.4 else "❌"
        table.add_row(check_names.get(check, check), f"{value:.0%}", status)
    
    console.print(table)
    
    # Overall score
    score_color = "green" if score >= 0.7 else "yellow" if score >= 0.5 else "red"
    console.print(f"\n[bold]Overall Quality Score:[/bold] [{score_color}]{score:.0%}[/{score_color}]")
    console.print(f"[dim]{feedback}[/dim]\n")


def should_retry(state: CVBuilderState) -> str:
    """Routing function: determine if CV should be regenerated or sent for approval.
    
    Returns:
        "regenerate" if quality is low and retries available
        "approve" if quality is acceptable or max retries reached
    """
    quality_score = state.get("quality_score", 0)
    retry_count = state.get("retry_count", 0)
    max_retries = state.get("max_retries", 3)
    
    # If quality is acceptable, proceed to approval
    if quality_score >= 0.7:
        console.print("[green]✓ Quality check passed! Proceeding to review.[/green]\n")
        return "approve"
    
    # If we have retries left and quality is low, regenerate
    if retry_count < max_retries:
        console.print(f"[yellow]⚠ Quality below threshold. Regenerating (attempt {retry_count + 1}/{max_retries})...[/yellow]\n")
        return "regenerate"
    
    # Max retries reached, proceed to approval anyway
    console.print("[yellow]⚠ Max retries reached. Proceeding to manual review.[/yellow]\n")
    return "approve"
