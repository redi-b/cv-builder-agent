"""SQLite-based persistence for LangGraph checkpointing."""
from langgraph.checkpoint.sqlite import SqliteSaver
from pathlib import Path
from datetime import datetime
import sqlite3
import json


def get_checkpointer(db_path: Path = None) -> SqliteSaver:
    """Create a SQLite checkpointer for graph state persistence.
    
    Args:
        db_path: Path to SQLite database file. Defaults to data/sessions/checkpoints.db
        
    Returns:
        SqliteSaver instance for use with LangGraph
    """
    if db_path is None:
        db_path = Path("data/sessions/checkpoints.db")
    
    db_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Create connection
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    
    return SqliteSaver(conn)


def list_sessions(db_path: Path = None, log_dir: Path = None) -> list[dict]:
    """List all saved sessions with metadata.
    
    Returns:
        List of session info dicts with thread_id, job_title, timestamp, status
    """
    if db_path is None:
        db_path = Path("data/sessions/checkpoints.db")
    if log_dir is None:
        log_dir = Path("data/sessions")
    
    if not db_path.exists():
        return []
    
    conn = sqlite3.connect(str(db_path))
    cursor = conn.cursor()
    
    sessions = []
    
    try:
        cursor.execute("""
            SELECT DISTINCT thread_id 
            FROM checkpoints 
            ORDER BY thread_id
        """)
        rows = cursor.fetchall()
        
        for row in rows:
            thread_id = row[0]
            session_info = {
                "thread_id": thread_id,
                "job_title": "",
                "timestamp": "",
                "status": "unknown"
            }
            
            # Try to get metadata from execution log
            log_file = log_dir / f"{thread_id}_execution.json"
            if log_file.exists():
                try:
                    with open(log_file, "r") as f:
                        log_data = json.load(f)
                        session_info["timestamp"] = log_data.get("last_updated", "")[:16].replace("T", " ")
                        
                        # Check if session is complete (has export node)
                        node_counts = log_data.get("node_counts", {})
                        if "export" in node_counts:
                            session_info["status"] = "complete"
                        elif node_counts:
                            session_info["status"] = "in-progress"
                except:
                    pass
            
            # Try to get job title from checkpoint state
            try:
                cursor.execute("""
                    SELECT checkpoint 
                    FROM checkpoints 
                    WHERE thread_id = ? 
                    ORDER BY checkpoint_id DESC 
                    LIMIT 1
                """, (thread_id,))
                checkpoint_row = cursor.fetchone()
                if checkpoint_row and checkpoint_row[0]:
                    # The checkpoint is msgpack encoded, handle gracefully
                    try:
                        import ormsgpack
                        state = ormsgpack.unpackb(checkpoint_row[0])
                        if isinstance(state, dict):
                            channel_values = state.get("channel_values", {})
                            session_info["job_title"] = channel_values.get("job_title", "")[:30]
                    except:
                        pass
            except:
                pass
            
            sessions.append(session_info)
            
    except sqlite3.OperationalError:
        return []
    finally:
        conn.close()
    
    return sessions
