#!/usr/bin/env python3
"""Main CLI entry point for the CV Builder Agent."""
import argparse
import os
import sys
import uuid
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm

# Get project root directory
PROJECT_ROOT = Path(__file__).parent.parent

# Add project root to path
sys.path.insert(0, str(PROJECT_ROOT))

from src.graph import build_graph, get_graph_diagram
from src.persistence import list_sessions, get_checkpointer
from src.logger import ExecutionLogger

console = Console()


def main():
    """Main entry point for the CV Builder Agent CLI."""
    parser = argparse.ArgumentParser(
        description="CV Builder Agent - Create tailored CVs using AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.main --new          Start a new CV building session
  python -m src.main --resume       Resume a previous session
  python -m src.main --list         List all saved sessions
  python -m src.main --diagram      Show the workflow diagram
        """
    )
    parser.add_argument("--new", action="store_true", help="Start a new session")
    parser.add_argument("--resume", type=str, metavar="SESSION_ID", help="Resume a session by ID")
    parser.add_argument("--list", action="store_true", help="List all saved sessions")
    parser.add_argument("--diagram", action="store_true", help="Show the workflow diagram")
    
    args = parser.parse_args()
    
    # Load environment variables from project root
    load_dotenv(PROJECT_ROOT / ".env")
    
    # Check for API key
    if not os.getenv("GROQ_API_KEY") and not (args.list or args.diagram):
        console.print(Panel(
            "[bold red] GROQ_API_KEY not found![/bold red]\n\n"
            "Please set your Groq API key:\n"
            "1. Get a free key at: https://console.groq.com/keys\n"
            "2. Create a .env file with: GROQ_API_KEY=your_key_here\n"
            "   Or copy .env.example to .env and fill in your key",
            title="Configuration Required",
            border_style="red"
        ))
        sys.exit(1)
    
    if args.diagram:
        show_diagram()
    elif args.list:
        list_saved_sessions()
    elif args.resume:
        resume_session(args.resume)
    elif args.new:
        start_new_session()
    else:
        # Interactive menu if no args
        interactive_menu()


def show_diagram():
    """Display the workflow diagram."""
    console.print(Panel(
        get_graph_diagram(),
        title="[bold]CV Builder Agent Workflow[/bold]",
        border_style="blue"
    ))


def list_saved_sessions():
    """List all saved sessions from the database."""
    sessions = list_sessions(
        PROJECT_ROOT / "data" / "sessions" / "checkpoints.db",
        PROJECT_ROOT / "data" / "sessions"
    )
    
    if not sessions:
        console.print("[yellow]No saved sessions found.[/yellow]")
        return
    
    table = Table(title="Saved Sessions", border_style="blue")
    table.add_column("Session ID", style="cyan")
    table.add_column("Job Title", style="white")
    table.add_column("Last Updated", style="dim")
    table.add_column("Status", justify="center")
    
    for session in sessions:
        status = session.get("status", "unknown")
        status_display = {
            "complete": "[green]✓ Complete[/green]",
            "in-progress": "[yellow]In Progress[/yellow]",
            "unknown": "[dim]?[/dim]"
        }.get(status, status)
        
        table.add_row(
            session["thread_id"],
            session.get("job_title", "-") or "-",
            session.get("timestamp", "-") or "-",
            status_display
        )
    
    console.print(table)


def start_new_session():
    """Start a new CV building session."""
    session_id = str(uuid.uuid4())[:8]
    
    console.print(Panel(
        f"[bold green]Starting New Session[/bold green]\n"
        f"Session ID: [cyan]{session_id}[/cyan]\n\n"
        f"[dim]Your progress will be saved automatically.[/dim]",
        border_style="green"
    ))
    
    # Initialize logger
    logger = ExecutionLogger(session_id, PROJECT_ROOT / "data" / "sessions")
    
    # Build and run the graph
    checkpointer = get_checkpointer(PROJECT_ROOT / "data" / "sessions" / "checkpoints.db")
    graph = build_graph(checkpointer)
    
    config = {"configurable": {"thread_id": session_id}}
    
    run_graph_with_hitl(graph, config, logger, session_id)


def run_graph_with_hitl(graph, config, logger, session_id, resume_value=None):
    """Run the graph with proper HITL interrupt handling.
    
    This function properly detects interrupts and pauses for user input.
    Supports multiple HITL nodes: missing_info_hitl and hitl_approval.
    """
    try:
        # Start or resume the graph
        stream_input = resume_value if resume_value is not None else {}
        
        while True:
            # Run the graph until completion or interrupt
            events_processed = False
            
            for event in graph.stream(stream_input, config, stream_mode="updates"):
                events_processed = True
                # Log each node execution
                for node_name in event.keys():
                    if node_name != "__interrupt__":
                        logger.log_node_end(node_name)
            
            # Check graph state after streaming completes
            state = graph.get_state(config)
            
            # If there are pending tasks (interrupt), handle HITL
            if state.next:
                if "hitl_approval" in state.next:
                    # CV approval HITL
                    decision = get_hitl_decision_interactive(state)
                    stream_input = Command(resume=decision)
                elif "missing_info_hitl" in state.next:
                    # Missing info HITL
                    decision = get_missing_info_interactive(state)
                    stream_input = Command(resume=decision)
                else:
                    # Other interrupt - just continue
                    stream_input = None
            else:
                # Graph completed
                break
        
        # Show completion
        console.print(Panel(
            "[bold green]CV Building Complete![/bold green]\n\n"
            "Your tailored CV has been generated and exported.\n"
            f"Check the '{PROJECT_ROOT / 'exports'}' folder for your files.",
            title="Success",
            border_style="green"
        ))
        
        # Show execution summary
        logger.display_summary()
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Session interrupted. Your progress has been saved.[/yellow]")
        console.print(f"[dim]Resume with: python -m src.main --resume {session_id}[/dim]")
    except Exception as e:
        console.print(f"[red]Error: {e}[/red]")
        import traceback
        traceback.print_exc()
        raise


def get_hitl_decision_interactive(state) -> dict:
    """Get HITL decision from user interactively during graph execution."""
    from rich.markdown import Markdown
    import os
    import subprocess
    import tempfile
    
    # Display the CV for review
    values = state.values
    generated_cv = values.get("generated_cv", "No CV generated")
    quality_score = values.get("quality_score", 0)
    quality_feedback = values.get("quality_feedback", "None")
    
    console.print("\n")
    console.print(Panel(
        "[bold green]Human Review Required[/bold green]\n"
        "Please review the generated CV and provide your decision.",
        border_style="green"
    ))
    
    console.print(Panel(
        Markdown(generated_cv),
        title="[bold]Your Tailored CV[/bold]",
        border_style="blue",
        padding=(1, 2)
    ))
    
    console.print(f"\n[dim]Quality Score: {quality_score:.0%}[/dim]")
    console.print(f"[dim]Quality Notes: {quality_feedback}[/dim]\n")
    
    console.print("[bold]What would you like to do?[/bold]")
    console.print("  [green]1. Approve[/green] - Accept this CV and export")
    console.print("  [yellow]2. Regenerate[/yellow] - Start fresh with feedback")
    console.print("  [cyan]3. Refine[/cyan] - Make specific changes (AI-assisted)")
    console.print("  [blue]4. Edit in Editor[/blue] - Open in your text editor")
    
    choice = Prompt.ask(
        "Your choice",
        choices=["1", "2", "3", "4"],
        default="1"
    )
    
    if choice == "1":
        return {"action": "approve", "feedback": ""}
        
    elif choice == "2":
        console.print("\n[bold cyan]What would you like changed in the regenerated CV?[/bold cyan]")
        console.print("[dim]Be specific about what to emphasize, change, or remove.[/dim]")
        feedback = Prompt.ask("Feedback")
        return {"action": "reject", "feedback": feedback}
        
    elif choice == "3":
        # LLM-based refinement - keep the CV but make specific changes
        console.print("\n[bold cyan]Refine Mode[/bold cyan]")
        console.print("[dim]Tell me what to change. Examples:[/dim]")
        console.print("[dim]  - 'Make the summary shorter'[/dim]")
        console.print("[dim]  - 'Add more emphasis on Python skills'[/dim]")
        console.print("[dim]  - 'Remove the education section'[/dim]")
        console.print("[dim]  - 'Make it more formal'[/dim]\n")
        
        refinement = Prompt.ask("[cyan]What changes would you like?[/cyan]")
        return {"action": "refine", "feedback": refinement, "original_cv": generated_cv}
        
    else:  # choice == "4" - Edit in Editor
        console.print("\n[bold cyan]Opening in Editor...[/bold cyan]")
        
        # Get editor from environment
        editor = os.environ.get("EDITOR", os.environ.get("VISUAL", "nano"))
        
        # Create temp file with CV content
        with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
            f.write(generated_cv)
            temp_path = f.name
        
        try:
            # Try to open in editor
            console.print(f"[dim]Opening with: {editor}[/dim]")
            console.print(f"[dim]File: {temp_path}[/dim]")
            console.print("[yellow]Save and close the editor when done.[/yellow]\n")
            
            result = subprocess.run([editor, temp_path])
            
            if result.returncode == 0:
                # Read back the edited content
                with open(temp_path, 'r') as f:
                    edited_cv = f.read()
                
                if edited_cv.strip() and edited_cv != generated_cv:
                    console.print("[green]✓ Changes detected![/green]")
                    return {"action": "edit", "feedback": "", "edited_cv": edited_cv}
                else:
                    console.print("[yellow]No changes detected.[/yellow]")
                    return {"action": "approve", "feedback": ""}
            else:
                console.print("[red]Editor closed with error. Keeping original.[/red]")
                return {"action": "approve", "feedback": ""}
                
        except FileNotFoundError:
            console.print(f"[red]Editor '{editor}' not found.[/red]")
            console.print("[dim]Set EDITOR environment variable or install nano/vim.[/dim]")
            
            # Fallback to prompt-based
            if Confirm.ask("Would you like to use prompt-based refinement instead?"):
                refinement = Prompt.ask("[cyan]What changes would you like?[/cyan]")
                return {"action": "refine", "feedback": refinement, "original_cv": generated_cv}
            return {"action": "approve", "feedback": ""}
            
        finally:
            # Clean up temp file
            try:
                os.unlink(temp_path)
            except:
                pass


def get_missing_info_interactive(state) -> dict:
    """Get missing information interactively from the user."""
    from rich.table import Table
    
    values = state.values
    missing_fields = values.get("missing_fields", [])
    
    console.print(Panel(
        "[bold yellow]Additional Information Needed[/bold yellow]\n"
        "A few more details will help create a better CV.",
        border_style="yellow"
    ))
    
    # Show what we already have
    table = Table(title="Extracted Information", border_style="green")
    table.add_column("Field", style="cyan")
    table.add_column("Status", justify="center")
    
    fields_status = [
        ("Name", values.get("user_name")),
        ("Email", values.get("user_email")),
        ("Skills", values.get("user_skills")),
        ("Experience", values.get("user_experience")),
    ]
    for field, value in fields_status:
        has_value = bool(value) if not isinstance(value, list) else len(value) > 0
        status = "[green]✓[/green]" if has_value else "[red]✗[/red]"
        table.add_row(field, status)
    console.print(table)
    
    console.print(f"\n[yellow]Missing: {', '.join(missing_fields)}[/yellow]\n")
    
    additional_info = {}
    generate_suggestions = []
    
    for field in missing_fields:
        if field == "name":
            console.print("[bold]Your Name[/bold]")
            additional_info["name"] = Prompt.ask("[cyan]Full name[/cyan]")
            
        elif field == "email":
            console.print("[bold]Contact Email[/bold]")
            additional_info["email"] = Prompt.ask("[cyan]Email address[/cyan]")
            
        elif field == "skills":
            console.print("[bold]Skills[/bold]")
            console.print("[dim]List your key skills, separated by commas[/dim]")
            skills_input = Prompt.ask("[cyan]Skills[/cyan]")
            additional_info["skills"] = [s.strip() for s in skills_input.split(",")]
            
        elif field == "experience":
            console.print("[bold]Work Experience[/bold]")
            console.print("[dim]Add at least one position[/dim]")
            exp = {
                "title": Prompt.ask("  [cyan]Job title[/cyan]"),
                "company": Prompt.ask("  [cyan]Company[/cyan]"),
                "duration": Prompt.ask("  [cyan]Duration[/cyan]"),
                "description": Prompt.ask("  [cyan]Brief description[/cyan]")
            }
            additional_info["experience"] = [exp]
            
        elif field == "summary":
            console.print("[bold]Professional Summary[/bold]")
            from rich.prompt import Confirm
            if Confirm.ask("Would you like me to generate a draft summary?", default=True):
                generate_suggestions.append("summary")
            else:
                additional_info["summary"] = Prompt.ask("[cyan]Your summary[/cyan]")

        elif field == "job_title":
            additional_info["job_title"] = Prompt.ask("Job Title")
        elif field == "job_company":
            additional_info["job_company"] = Prompt.ask("Job Company")
        elif field == "job_description":
            additional_info["job_description"] = Prompt.ask("Job Description")
    
    return {
        "additional_info": additional_info,
        "generate_suggestions": generate_suggestions
    }


def resume_session(session_id: str):
    """Resume a previously saved session."""
    console.print(Panel(
        f"[bold blue]Resuming Session[/bold blue]\n"
        f"Session ID: [cyan]{session_id}[/cyan]",
        border_style="blue"
    ))
    
    # Initialize logger
    logger = ExecutionLogger(session_id, PROJECT_ROOT / "data" / "sessions")
    
    # Build and restore the graph
    checkpointer = get_checkpointer(PROJECT_ROOT / "data" / "sessions" / "checkpoints.db")
    graph = build_graph(checkpointer)
    
    config = {"configurable": {"thread_id": session_id}}
    
    # Check current state
    state = graph.get_state(config)
    
    # Direct resume logic: If we have a generated CV, offer to jump to review
    if state.values.get("generated_cv") and state.values.get("approved") is not False:
        console.print(Panel(
            "[bold green]Found generated CV![/bold green]\n"
            "This session already has a tailored CV.",
            border_style="green"
        ))
        if Confirm.ask("Would you like to jump directly to the review/editing functionality?", default=True):
             # Manually update state to position us before HITL Approval
             # We update current_node to ensure the graph knows where we are functionally
             graph.update_state(config, {"current_node": "quality_checker"}, as_node="cv_generator") 
             console.print("[dim]Jumping to review...[/dim]")
             run_graph_with_hitl(graph, config, logger, session_id)
             return

    if state.next:
        console.print(f"[dim]Resuming from: {state.next}[/dim]")
        run_graph_with_hitl(graph, config, logger, session_id)
    else:
        # If completed but user wants to restart/modify that's handled above or:
        console.print("[yellow]Session appears to be complete![/yellow]")
        if Confirm.ask("Would you like to restart from input?", default=False):
            start_new_session() # Or we could clear state but safer to start new

def show_diagram():
    """Generate and open a diagram of the graph."""
    try:
        checkpointer = get_checkpointer(PROJECT_ROOT / "data" / "sessions" / "checkpoints.db")
        graph = build_graph(checkpointer)
        
        # Generate PNG logic - requires optional dependency
        # For simplicity we'll try to use draw_mermaid_png if available
        # or output mermaid text
        
        png_data = graph.get_graph().draw_mermaid_png()
        
        output_path = PROJECT_ROOT / "graph_diagram.png"
        with open(output_path, "wb") as f:
            f.write(png_data)
        
        console.print(f"\n[green]Graph diagram saved to: {output_path}[/green]")
        
        # Try to open it
        try:
            import subprocess
            subprocess.run(["xdg-open", str(output_path)], stderr=subprocess.DEVNULL)
        except:
            console.print(f"[dim]Open {output_path} to view it.[/dim]")
            
    except Exception as e:
        console.print(f"[red]Could not generate diagram: {e}[/red]")
        console.print("[dim]Note: Requires graphviz installed on system[/dim]")

def interactive_menu():
    """Show interactive menu when no arguments provided."""
    console.print(Panel(
        "[bold blue]CV Builder Agent[/bold blue]\n"
        "AI-powered CV customization for job applications",
        border_style="blue"
    ))
    
    console.print("\n[bold]What would you like to do?[/bold]")
    console.print("  [cyan]1.[/cyan] Start a new CV session")
    console.print("  [cyan]2.[/cyan] Resume a previous session")
    console.print("  [cyan]3.[/cyan] View workflow diagram")
    console.print("  [cyan]4.[/cyan] List saved sessions")
    console.print("  [cyan]5.[/cyan] Exit")
    
    choice = Prompt.ask("\nChoice", choices=["1", "2", "3", "4", "5"], default="1")
    
    if choice == "1":
        start_new_session()
    elif choice == "2":
        sessions = list_sessions()
        if sessions:
            list_saved_sessions()
            session_id = Prompt.ask("Enter session ID to resume")
            resume_session(session_id)
        else:
            console.print("[yellow]No saved sessions. Starting new session.[/yellow]")
            start_new_session()
    elif choice == "3":
        show_diagram()
    elif choice == "4":
        list_saved_sessions()
    else:
        console.print("[dim]Goodbye![/dim]")


# Import Command for HITL resume
from langgraph.types import Command

if __name__ == "__main__":
    main()
