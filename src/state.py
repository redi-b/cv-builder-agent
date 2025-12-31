"""State schema for the CV Builder Agent."""
from typing import TypedDict, Annotated, Optional
from langgraph.graph.message import add_messages


class CVBuilderState(TypedDict):
    """State maintained throughout the CV building workflow."""
    
    # Input mode and raw data
    input_mode: str  # "chat" or "guided"
    raw_input: str   # User's free-form text or file contents
    file_paths: list[str]  # Paths to uploaded files
    
    # User information (extracted by LLM)
    user_name: str
    user_email: str
    user_phone: str
    user_skills: list[str]
    user_experience: list[dict]  # List of {title, company, duration, description}
    user_education: list[dict]   # List of {degree, institution, year}
    user_summary: str            # Professional summary
    
    # Extraction status
    extraction_complete: bool
    missing_fields: list[str]  # Fields that still need user input
    extraction_confidence: dict  # Confidence scores for each field
    
    # Job information
    job_title: str
    job_company: str
    job_description: str
    job_requirements: list[str]  # Extracted by LLM
    
    # CV generation
    generated_cv: str
    quality_score: float
    quality_feedback: str
    
    # Flow control
    retry_count: int
    max_retries: int
    human_feedback: str
    approved: bool
    
    # Messages for conversation history
    messages: Annotated[list, add_messages]
    
    # Execution tracking
    current_node: str
    node_history: list[dict]  # List of {node, timestamp, duration}
