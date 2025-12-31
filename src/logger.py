"""Execution logging and tracking."""
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


class ExecutionLogger:
    """Tracks node execution order, timing, and outcomes."""
    
    def __init__(self, session_id: str, log_dir: Path = None):
        self.session_id = session_id
        self.log_dir = log_dir or Path("data/sessions")
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / f"{session_id}_execution.json"
        self.logs: list[dict] = []
        self.node_counts: dict[str, int] = {}  # Track node executions
        self._load_existing()
    
    def _load_existing(self):
        """Load existing logs if resuming session."""
        if self.log_file.exists():
            with open(self.log_file, "r") as f:
                data = json.load(f)
                self.logs = data.get("logs", []) if isinstance(data, dict) else data
                self.node_counts = data.get("node_counts", {}) if isinstance(data, dict) else {}
    
    def log_node_start(self, node_name: str) -> str:
        """Log when a node starts execution."""
        entry = {
            "node": node_name,
            "event": "start",
            "timestamp": datetime.now().isoformat(),
            "entry_id": len(self.logs)
        }
        self.logs.append(entry)
        self._save()
        
        # Display to console
        console.print(Panel(
            f"[bold cyan]→ Entering:[/bold cyan] {node_name}",
            border_style="cyan",
            padding=(0, 1)
        ))
        return str(entry["entry_id"])
    
    def log_node_end(self, node_name: str, outcome: str = "success", details: dict = None):
        """Log when a node completes execution."""
        # Track the node execution
        self.node_counts[node_name] = self.node_counts.get(node_name, 0) + 1
        
        entry = {
            "node": node_name,
            "event": "end",
            "outcome": outcome,
            "timestamp": datetime.now().isoformat(),
            "details": details or {}
        }
        self.logs.append(entry)
        self._save()
        
        # Display to console
        style = "green" if outcome == "success" else "yellow" if outcome == "retry" else "red"
        console.print(Panel(
            f"[bold {style}]✓ Completed:[/bold {style}] {node_name} [{outcome}]",
            border_style=style,
            padding=(0, 1)
        ))
    
    def log_decision(self, node_name: str, decision: str, reason: str = ""):
        """Log a decision point (branching/conditional)."""
        entry = {
            "node": node_name,
            "event": "decision",
            "decision": decision,
            "reason": reason,
            "timestamp": datetime.now().isoformat()
        }
        self.logs.append(entry)
        self._save()
        
        console.print(f"  [dim]Decision: {decision}[/dim]" + (f" - {reason}" if reason else ""))
    
    def _save(self):
        """Save logs to file."""
        with open(self.log_file, "w") as f:
            json.dump({
                "logs": self.logs,
                "node_counts": self.node_counts,
                "session_id": self.session_id,
                "last_updated": datetime.now().isoformat()
            }, f, indent=2)
    
    def get_summary(self) -> dict:
        """Get execution summary."""
        return {
            "session_id": self.session_id,
            "total_events": len(self.logs),
            "node_executions": self.node_counts,
            "start_time": self.logs[0]["timestamp"] if self.logs else None,
            "end_time": self.logs[-1]["timestamp"] if self.logs else None
        }
    
    def display_summary(self):
        """Display execution summary in console."""
        summary = self.get_summary()
        
        # Build node execution display
        if summary['node_executions']:
            node_lines = []
            for node, count in summary['node_executions'].items():
                node_lines.append(f"  • {node}: {count}x")
            nodes_display = "\n".join(node_lines)
        else:
            nodes_display = "  (no nodes recorded)"
        
        console.print("\n")
        console.print(Panel(
            f"[bold]Execution Summary[/bold]\n"
            f"Session: {summary['session_id']}\n"
            f"Total Events: {summary['total_events']}\n\n"
            f"[bold]Nodes Executed:[/bold]\n{nodes_display}",
            title="Summary",
            border_style="blue"
        ))
