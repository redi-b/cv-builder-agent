from pathlib import Path
from typing import Callable, Dict, Optional
from rich.console import Console

# Import optional dependencies to avoid crashing if a package is missing
try:
    from docx import Document
except ImportError:
    Document = None

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

console = Console()

def _read_docx(path: Path) -> str:
    """Extract text from a DOCX file."""
    if Document is None:
        raise ImportError("python-docx is not installed.")
    
    doc = Document(path)
    # Join paragraphs with newlines
    return "\n".join([para.text for para in doc.paragraphs if para.text])

def _read_pdf(path: Path) -> str:
    """Extract text from a PDF file."""
    if PdfReader is None:
        raise ImportError("pypdf is not installed.")
    
    reader = PdfReader(path)
    text_content = []
    
    for page in reader.pages:
        text = page.extract_text()
        if text:
            text_content.append(text)
            
    return "\n".join(text_content)

def _read_text_fallback(path: Path) -> str:
    """Fallback for unknown binary/text files."""
    return path.read_text(errors='ignore')

def read_file_content(file_path: str, strict: bool = False) -> str:
    """Read content from a file, supporting .txt, .md, .pdf, and .docx.
    
    Args:
        file_path: Path to the file
        strict: If True, show error and return empty string if file not found
    """
    path = Path(file_path).expanduser()
    
    if not path.exists():
        if strict:
            console.print(f"[red]✗ File not found: {path}[/red]")
        return ""

    # Map extensions to handler functions
    # You can easily add more formats here (e.g., .json, .csv)
    handlers: Dict[str, Callable[[Path], str]] = {
        ".docx": _read_docx,
        ".pdf": _read_pdf,
        ".txt": lambda p: p.read_text(encoding="utf-8"),
        ".md": lambda p: p.read_text(encoding="utf-8"),
        ".text": lambda p: p.read_text(encoding="utf-8"),
    }

    suffix = path.suffix.lower()
    handler = handlers.get(suffix)

    try:
        if handler:
            return handler(path)
        else:
            # Fallback for files without specific handlers
            return _read_text_fallback(path)

    except ImportError as e:
        console.print(f"[yellow]⚠ Missing library for {suffix}: {e}[/yellow]")
        # Optional: Try raw text read if library is missing
        return _read_text_fallback(path)
        
    except Exception as e:
        console.print(f"[red]Error reading file ({suffix}): {e}[/red]")
        return ""


def export_to_pdf(markdown_content: str, output_path: Path) -> bool:
    """Export markdown to PDF using weasyprint."""
    try:
        import markdown
        from weasyprint import HTML, CSS
        
        # Convert markdown to HTML
        html_content = markdown.markdown(markdown_content, extensions=['tables'])
        
        # Wrap in HTML document with styling
        full_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <style>
                body {{
                    font-family: 'Helvetica', 'Arial', sans-serif;
                    font-size: 11pt;
                    line-height: 1.4;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 40px;
                }}
                h1 {{ font-size: 24pt; margin-bottom: 5px; color: #333; }}
                h2 {{ font-size: 14pt; margin-top: 20px; color: #555; border-bottom: 1px solid #ddd; padding-bottom: 5px; }}
                h3 {{ font-size: 12pt; margin-top: 15px; color: #666; }}
                ul {{ padding-left: 20px; }}
                li {{ margin-bottom: 5px; }}
                p {{ margin: 10px 0; }}
            </style>
        </head>
        <body>
            {html_content}
        </body>
        </html>
        """
        
        # Generate PDF
        HTML(string=full_html).write_pdf(str(output_path))
        console.print(f"[green]✓ PDF exported[/green]")
        return True
        
    except ImportError:
        console.print("[yellow]⚠ PDF export requires weasyprint. Install with: pip install weasyprint[/yellow]")
        return False
    except Exception as e:
        console.print(f"[red]✗ PDF export failed: {e}[/red]")
        return False


def export_to_docx(markdown_content: str, state: dict, output_path: Path) -> bool:
    """Export to Word document using python-docx."""
    try:
        from docx import Document
        from docx.shared import Pt, Inches
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        import re
        
        doc = Document()
        
        # Set default font
        style = doc.styles['Normal']
        style.font.name = 'Calibri'
        style.font.size = Pt(11)
        
        # Parse markdown and add to document
        lines = markdown_content.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Headers
            if line.startswith('# '):
                p = doc.add_heading(line[2:], level=1)
            elif line.startswith('## '):
                doc.add_heading(line[3:], level=2)
            elif line.startswith('### '):
                doc.add_heading(line[4:], level=3)
            # Bullet points
            elif line.startswith('- ') or line.startswith('* '):
                doc.add_paragraph(line[2:], style='List Bullet')
            # Regular text
            else:
                # Remove markdown formatting
                clean_line = re.sub(r'\*\*([^*]+)\*\*', r'\1', line)
                clean_line = re.sub(r'\*([^*]+)\*', r'\1', clean_line)
                if clean_line:
                    doc.add_paragraph(clean_line)
        
        doc.save(str(output_path))
        console.print(f"[green]✓ DOCX exported[/green]")
        return True
        
    except ImportError:
        console.print("[yellow]⚠ DOCX export requires python-docx. Install with: pip install python-docx[/yellow]")
        return False
    except Exception as e:
        console.print(f"[red]✗ DOCX export failed: {e}[/red]")
        return False
