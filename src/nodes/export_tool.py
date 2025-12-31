"""Export tool node - saves the final CV in various formats."""
import json
from datetime import datetime
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from src.state import CVBuilderState
from src.utils.file import export_to_pdf, export_to_docx

console = Console()

# Get project root for exports directory
PROJECT_ROOT = Path(__file__).parent.parent.parent


def export_tool(state: CVBuilderState) -> dict:
    """Export the approved CV to various formats.
    
    Supported formats:
    - Markdown (.md) - Primary format
    - PDF (.pdf) - Portable document format
    - DOCX (.docx) - Microsoft Word document
    - JSON (.json) - Structured data
    
    Files are saved to the exports/ directory.
    """
    console.print(Panel(
        "[bold blue]Exporting Your CV...[/bold blue]",
        border_style="blue"
    ))
    
    generated_cv = state.get("generated_cv", "")
    user_name = state.get("user_name", "user")
    job_title = state.get("job_title", "position")
    
    # Create safe filename
    safe_name = "".join(c if c.isalnum() else "_" for c in user_name.lower())
    safe_job = "".join(c if c.isalnum() else "_" for c in job_title.lower())
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_filename = f"cv_{safe_name}_{safe_job}_{timestamp}"
    
    # Use absolute path for exports directory
    export_dir = PROJECT_ROOT / "exports"
    export_dir.mkdir(exist_ok=True)
    
    # Ask for export formats
    console.print("\n[bold]Select export formats:[/bold]")
    console.print("  1. Markdown only")
    console.print("  2. PDF")
    console.print("  3. Word Document (DOCX)")
    console.print("  4. JSON")
    console.print("  5. All formats (MD, PDF, DOCX, JSON)")
    
    choice = Prompt.ask("Choice", choices=["1", "2", "3", "4", "5"], default="1")
    
    exported_files = []
    
    # Export Markdown
    if choice in ["1", "5"]:
        md_path = export_dir / f"{base_filename}.md"
        md_path.write_text(generated_cv)
        exported_files.append(str(md_path))
    
    if choice in ["2", "5"]:
        # Export PDF
        pdf_path = export_dir / f"{base_filename}.pdf"
        if export_to_pdf(generated_cv, pdf_path):
            exported_files.append(str(pdf_path))
    
    if choice in ["3", "5"]:
        # Export DOCX
        docx_path = export_dir / f"{base_filename}.docx"
        if export_to_docx(generated_cv, state, docx_path):
            exported_files.append(str(docx_path))
    
    if choice in ["4", "5"]:
        # Export JSON
        json_data = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "target_job": state.get("job_title", ""),
                "target_company": state.get("job_company", ""),
                "quality_score": state.get("quality_score", 0)
            },
            "candidate": {
                "name": state.get("user_name", ""),
                "email": state.get("user_email", ""),
                "phone": state.get("user_phone", ""),
                "skills": state.get("user_skills", []),
                "experience": state.get("user_experience", []),
                "education": state.get("user_education", [])
            },
            "cv_content": generated_cv
        }
        json_path = export_dir / f"{base_filename}.json"
        json_path.write_text(json.dumps(json_data, indent=2))
        exported_files.append(str(json_path))
    
    # Display success message
    console.print("\n")
    console.print(Panel(
        "[bold green]CV Exported Successfully![/bold green]\n\n" +
        "Files created:\n" +
        "\n".join(f"- {f}" for f in exported_files),
        title="Export Complete",
        border_style="green"
    ))
    
    return {
        "current_node": "export",
        "messages": [{"role": "system", "content": f"CV exported to: {', '.join(exported_files)}"}]
    }