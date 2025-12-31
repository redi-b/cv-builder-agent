"""Input collector node - flexible chat-based input with multiple modes."""
import os
import re
from pathlib import Path
from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich.table import Table
from src.state import CVBuilderState
from src.utils.file import read_file_content

console = Console()


def input_collector(state: CVBuilderState) -> dict:
    """Collect user information flexibly through chat, files, or guided mode.
    
    This node offers three input modes:
    1. Chat - Free-form text description with file path detection
    2. Guided - Step-by-step with draft suggestions
    """
    console.print(Panel(
        "[bold blue]CV Builder Agent[/bold blue]\n"
        "Let's create a tailored CV for your job application!",
        border_style="blue"
    ))
    
    # Check if resuming with existing data
    if state.get("user_name") and state.get("raw_input"):
        if Confirm.ask(f"[cyan]Resume with existing data for {state['user_name']}?[/cyan]"):
            return {"current_node": "input_collector"}
    
    # Show input mode options
    console.print("\n[bold]How would you like to provide your information?[/bold]\n")
    console.print("  [cyan]1.[/cyan] [bold]Chat[/bold] - Describe yourself freely (can include file paths)")
    console.print("  [cyan]2.[/cyan] [bold]Guided[/bold] - I'll help you step by step with suggestions")
    
    mode_choice = Prompt.ask("\nYour choice", choices=["1", "2"], default="1")
    
    if mode_choice == "1":
        return collect_chat_input()
    else:
        return collect_guided_input()


def collect_chat_input() -> dict:
    """Collect free-form text input with loop until user is satisfied."""
    console.print(Panel(
        "[bold cyan]Chat Mode[/bold cyan]\n"
        "Tell me about yourself and the job you're applying for.\n"
        "You can include file paths like: 'my CV is at ~/Documents/resume.pdf'\n"
        "Type 'done' when you've provided all information.",
        border_style="cyan"
    ))
    
    all_input = []
    file_paths = []
    
    console.print("\n[bold]Start chatting:[/bold]")
    console.print("[dim]Share your background, skills, experience, and job details.[/dim]")
    console.print("[dim]Type 'done' when finished.[/dim]\n")
    
    # Chat loop - keep collecting until user says done
    while True:
        user_input = Prompt.ask("[cyan]You[/cyan]")
        
        if user_input.lower().strip() == "done":
            if not all_input:
                console.print("[yellow]Please provide some information first![/yellow]")
                continue
            break
        
        # Detect and process file paths in the input
        detected_files, processed_input = detect_and_read_files(user_input)
        file_paths.extend(detected_files)
        all_input.append(processed_input)
        
        # Acknowledge
        if detected_files:
            console.print(f"[green]✓ Found and read {len(detected_files)} file(s)[/green]")
        console.print("[dim]Got it! Anything else? (type 'done' when finished)[/dim]")
    
    # Get job info if not mentioned
    combined_input = "\n".join(all_input)
    
    console.print("\n[green]✓ Information collected! Analyzing...[/green]")
    
    return {
        "input_mode": "chat",
        "raw_input": combined_input,
        "file_paths": file_paths,
        "extraction_complete": False,
        "missing_fields": [],
        "retry_count": 0,
        "max_retries": 3,
        "approved": False,
        "current_node": "input_collector"
    }


def detect_and_read_files(text: str) -> tuple[list[str], str]:
    """Detect file paths in text and read their contents.
    
    Handles patterns like:
    - "my CV is at /path/to/file.pdf"
    - "here's my resume: ~/Documents/cv.txt"
    - "/home/user/file.md"
    
    Returns:
        Tuple of (list of file paths found, text with file contents inserted)
    """
    file_paths = set()
    result_text = text
    
    # Pattern to match file paths (absolute or ~/)
    path_patterns = [
        r'(?:at|from|in|is|:)\s*([~/][^\s\'"]+\.[a-zA-Z]{2,4})',  # "at /path/to/file.pdf"
        r'(?:^|\s)(/[^\s\'"]+\.[a-zA-Z]{2,4})(?:\s|$)',  # standalone /path/file.ext
        r'(?:^|\s)(~/[^\s\'"]+\.[a-zA-Z]{2,4})(?:\s|$)',  # standalone ~/path/file.ext
    ]
    
    for pattern in path_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            path = match.strip()
            content = read_file_content(path, strict=True)
            if content:
                file_paths.add(path)
                # Add file content to the result
                result_text += f"\n\n=== Content from {path} ===\n{content}"
    
    return list(file_paths), result_text


def collect_guided_input() -> dict:
    """Collect input with step-by-step guidance and suggestions."""
    console.print(Panel(
        "[bold cyan]Guided Mode[/bold cyan]\n"
        "I'll walk you through each section with examples and suggestions.",
        border_style="cyan"
    ))
    
    raw_input = ""
    
    # Name and contact
    console.print("\n[bold]Basic Information[/bold]")
    name = Prompt.ask("[cyan]Your full name[/cyan]")
    email = Prompt.ask("[cyan]Email address[/cyan]")
    phone = Prompt.ask("[cyan]Phone number[/cyan]", default="")
    
    raw_input += f"Name: {name}\nEmail: {email}\nPhone: {phone}\n\n"
    
    # Professional summary with suggestion
    console.print("\n[bold]Professional Summary[/bold]")
    console.print("[dim]A 2-3 sentence overview of your professional identity.[/dim]")
    console.print("\n[yellow]Example:[/yellow]")
    console.print("[italic dim]\"Results-driven software engineer with 5+ years of experience building scalable web applications. Passionate about clean code and mentoring junior developers.\"[/italic dim]\n")
    
    if Confirm.ask("Would you like me to draft a summary after learning more about you?", default=True):
        console.print("[dim]I'll suggest a summary later based on your experience.[/dim]")
        summary = "[TO BE GENERATED]"
    else:
        summary = Prompt.ask("Your summary")
    raw_input += f"Summary: {summary}\n\n"
    
    # Skills
    console.print("\n[bold]Skills[/bold]")
    console.print("[dim]List your key skills, separated by commas.[/dim]")
    console.print("\n[yellow]Examples:[/yellow] Python, JavaScript, AWS, Team Leadership, Agile\n")
    skills = Prompt.ask("Your skills")
    raw_input += f"Skills: {skills}\n\n"
    
    # Experience
    console.print("\n[bold]Work Experience[/bold]")
    experiences = []
    while True:
        console.print("\n[cyan]Add a position:[/cyan]")
        title = Prompt.ask("  Job title")
        company = Prompt.ask("  Company")
        duration = Prompt.ask("  Duration (e.g., 2020-2023)")
        
        console.print("\n[dim]Describe your key achievements. Use bullet points mentally.[/dim]")
        console.print("[yellow]Tip:[/yellow] Start with action verbs: Led, Built, Improved, Reduced...")
        description = Prompt.ask("  Description")
        
        experiences.append({
            "title": title, "company": company, 
            "duration": duration, "description": description
        })
        raw_input += f"Experience: {title} at {company} ({duration})\n{description}\n\n"
        
        if not Confirm.ask("Add another position?", default=False):
            break
    
    # Education
    console.print("\n[bold]Education[/bold]")
    education = []
    while True:
        degree = Prompt.ask("[cyan]Degree/Certification[/cyan]")
        institution = Prompt.ask("[cyan]Institution[/cyan]")
        year = Prompt.ask("[cyan]Year[/cyan]", default="")
        
        education.append({"degree": degree, "institution": institution, "year": year})
        raw_input += f"Education: {degree} from {institution} ({year})\n"
        
        if not Confirm.ask("Add another education entry?", default=False):
            break
    
    # Target job
    console.print("\n[bold]Target Position[/bold]")
    job_title = Prompt.ask("[cyan]Job title you're applying for[/cyan]")
    job_company = Prompt.ask("[cyan]Company name[/cyan]", default="")
    
    console.print("\n[dim]Paste the job description. Press Enter twice when done.[/dim]")
    job_description = collect_multiline_input()
    
    raw_input += f"\nTarget Job: {job_title} at {job_company}\nJob Description:\n{job_description}"
    
    console.print("\n[green]✓ Information collected! Processing...[/green]")
    
    return {
        "input_mode": "guided",
        "raw_input": raw_input,
        "file_paths": [],
        "user_name": name,
        "user_email": email,
        "user_phone": phone,
        "user_skills": [s.strip() for s in skills.split(",")],
        "user_experience": experiences,
        "user_education": education,
        "user_summary": summary if summary != "[TO BE GENERATED]" else "",
        "job_title": job_title,
        "job_company": job_company,
        "job_description": job_description,
        "extraction_complete": True if summary != "[TO BE GENERATED]" else False,
        "missing_fields": ["user_summary"] if summary == "[TO BE GENERATED]" else [],
        "retry_count": 0,
        "max_retries": 3,
        "approved": False,
        "current_node": "input_collector"
    }


def collect_multiline_input() -> str:
    """Collect multi-line input until two consecutive empty lines."""
    lines = []
    empty_count = 0
    while empty_count < 1:
        try:
            line = input()
            if line == "":
                empty_count += 1
            else:
                empty_count = 0
                lines.append(line)
        except EOFError:
            break
    return "\n".join(lines)
