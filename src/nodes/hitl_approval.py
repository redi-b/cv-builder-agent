"""HITL Approval node - human review and feedback for the generated CV."""
import os
from langgraph.types import interrupt, Command
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from src.state import CVBuilderState

console = Console()


def hitl_approval(state: CVBuilderState) -> Command:
    """Human-in-the-loop approval node.
    
    This node uses interrupt() to pause the graph and wait for human input.
    Supports actions:
    - approve: Accept CV and proceed to export
    - reject: Regenerate from scratch with feedback
    - refine: LLM makes specific changes to existing CV
    - edit: Direct edit (from editor)
    
    Returns:
        Command to route to next node based on user decision
    """
    # Trigger interrupt - this pauses the graph
    decision = interrupt({
        "type": "approval",
        "message": "Review the CV and make a decision",
        "options": ["approve", "reject", "refine", "edit"],
        "cv_preview": state.get("generated_cv", "")[:500] + "..."
    })
    
    action = decision.get("action", "approve")
    feedback = decision.get("feedback", "")
    original_cv = decision.get("original_cv", state.get("generated_cv", ""))
    edited_cv = decision.get("edited_cv", "")
    
    if action == "approve":
        console.print("[bold green]CV Approved! Proceeding to export...[/bold green]\n")
        return Command(
            update={
                "approved": True,
                "human_feedback": "",
                "current_node": "hitl_approval"
            },
            goto="export"
        )
        
    elif action == "refine":
        # LLM-based refinement - modify the existing CV
        console.print("[bold cyan]Applying refinements...[/bold cyan]\n")
        
        refined_cv = apply_refinements(original_cv, feedback)
        
        console.print(Panel(
            Markdown(refined_cv),
            title="[bold]Refined CV[/bold]",
            border_style="cyan"
        ))
        
        # Loop back to approval with refined CV
        return Command(
            update={
                "generated_cv": refined_cv,
                "human_feedback": f"Refined: {feedback}",
                "current_node": "hitl_approval"
            },
            goto="hitl_approval"  # Show again for review
        )
        
    elif action == "edit":
        console.print("[bold yellow]Manual edit applied...[/bold yellow]\n")
        return Command(
            update={
                "generated_cv": edited_cv if edited_cv else original_cv,
                "approved": True,
                "human_feedback": "Manual edit applied",
                "current_node": "hitl_approval"
            },
            goto="export"
        )
        
    else:  # reject - regenerate from scratch
        console.print("[bold yellow]Regenerating CV with your feedback...[/bold yellow]\n")
        return Command(
            update={
                "approved": False,
                "human_feedback": feedback,
                "retry_count": state.get("retry_count", 0),
                "current_node": "hitl_approval"
            },
            goto="cv_generator"
        )


def apply_refinements(original_cv: str, refinement_request: str) -> str:
    """Apply LLM-based refinements to the CV.
    
    This keeps the overall structure but makes specific changes.
    """
    llm = ChatGroq(
        model="llama-3.1-8b-instant",
        temperature=0.3,
        api_key=os.getenv("GROQ_API_KEY")
    )
    
    prompt = f"""You are editing an existing CV. Apply the following change while keeping everything else intact.

CURRENT CV:
{original_cv}

REQUESTED CHANGE:
{refinement_request}

Apply ONLY the requested change. Keep all other content, formatting, and structure the same.
Return the complete modified CV in Markdown format."""

    response = llm.invoke([
        SystemMessage(content="You are a precise CV editor. Make only the changes requested, nothing more."),
        HumanMessage(content=prompt)
    ])
    
    return response.content
