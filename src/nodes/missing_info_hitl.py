"""Missing info HITL node - asks for specific missing information only."""
import os
from langgraph.types import interrupt, Command
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from src.state import CVBuilderState

console = Console()

def missing_info_hitl(state: CVBuilderState) -> Command:
    """Human-in-the-loop node for collecting missing information including Job details."""
    missing_fields = state.get("missing_fields", [])
    
    # If complete, proceed
    if not missing_fields:
        return Command(
            update={"extraction_complete": True, "current_node": "missing_info_hitl"},
            goto="job_analyzer"
        )
    
    # Interrupt for missing info
    decision = interrupt({
        "type": "missing_info",
        "message": f"Please provide: {', '.join(missing_fields)}",
        "missing_fields": missing_fields
    })
    
    # Process additional info
    additional_info = decision.get("additional_info", {})
    generate_suggestions = decision.get("generate_suggestions", [])
    
    update = {"current_node": "missing_info_hitl"}
    
    # Candidate updates
    if "name" in additional_info: update["user_name"] = additional_info["name"]
    if "email" in additional_info: update["user_email"] = additional_info["email"]
    if "skills" in additional_info: update["user_skills"] = additional_info["skills"]
    if "experience" in additional_info: update["user_experience"] = additional_info["experience"]
    if "summary" in additional_info: update["user_summary"] = additional_info["summary"]

    # Job updates
    if "job_title" in additional_info: update["job_title"] = additional_info["job_title"]
    if "job_company" in additional_info: update["job_company"] = additional_info["job_company"]
    if "job_description" in additional_info:
        update["job_description"] = additional_info["job_description"]
        
    # Generate suggestions if requested (keep existing feature)
    if generate_suggestions:
        suggestions = generate_field_suggestions(state, generate_suggestions)
        for field, value in suggestions.items():
            if field == "summary":
                update["user_summary"] = value
    
    # Check if we cleared the blockers
    still_missing = []
    
    # Check essential candidate fields
    if not update.get("user_name") and not state.get("user_name"): still_missing.append("name")
    if not update.get("user_email") and not state.get("user_email"): still_missing.append("email")
    
    # Check essential job field (CRITICAL check)
    if not update.get("job_description") and not state.get("job_description"):
        still_missing.append("job_description")
    
    if still_missing:
        update["missing_fields"] = still_missing
        update["extraction_complete"] = False
        return Command(update=update, goto="missing_info_hitl")
    
    update["extraction_complete"] = True
    update["missing_fields"] = []
    
    return Command(update=update, goto="job_analyzer")


def generate_field_suggestions(state: CVBuilderState, fields: list) -> dict:
    """Generate AI suggestions for specified fields."""
    suggestions = {}
    if "summary" in fields:
        llm = ChatGroq(model="llama-3.1-8b-instant", temperature=0.7, api_key=os.getenv("GROQ_API_KEY"))
        prompt = f"Write professional summary for {state.get('user_name', 'candidate')}." 
        response = llm.invoke([HumanMessage(content=prompt)])
        summary = response.content.strip()
        console.print(Panel(summary, title="Draft"))
        if Confirm.ask("Use this?"):
            suggestions["summary"] = summary
    return suggestions
