"""LangGraph definition for the CV Builder Agent."""
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.sqlite import SqliteSaver
from src.state import CVBuilderState
from src.nodes.input_collector import input_collector
from src.nodes.info_extractor import info_extractor
from src.nodes.missing_info_hitl import missing_info_hitl
from src.nodes.job_analyzer import job_analyzer
from src.nodes.cv_generator import cv_generator
from src.nodes.quality_checker import quality_checker, should_retry
from src.nodes.hitl_approval import hitl_approval
from src.nodes.export_tool import export_tool
from src.persistence import get_checkpointer


def route_after_extraction(state: CVBuilderState) -> str:
    """Route based on whether extraction is complete."""
    if state.get("extraction_complete", False):
        return "job_analyzer"
    else:
        return "missing_info_hitl"


def build_graph(checkpointer: SqliteSaver = None) -> StateGraph:
    """Build and compile the CV Builder workflow graph.
    
    Graph Structure:
    START → Input Collector → Info Extractor → (conditional) → Missing Info HITL ─┐
                                     │                                             │
                                     └─── Job Analyzer ←──────────────────────────┘
                                              │
                                              ▼
                                        CV Generator ←──────────┐
                                              │                 │
                                              ▼                 │
                                       Quality Checker          │
                                              │                 │
                                        ┌─────┴─────┐           │
                                        │           │           │
                                      Pass        Fail ────────►│
                                        │                       │
                                        ▼                       │
                                   HITL Approval                │
                                        │                       │
                                  ┌─────┴─────┐                 │
                                  │           │                 │
                              Approve     Reject ───────────────┘
                                  │
                                  ▼
                               Export → END
    
    Args:
        checkpointer: Optional SQLite checkpointer for persistence.
                     If None, a default one will be created.
    
    Returns:
        Compiled StateGraph ready for execution
    """
    # Create the graph builder
    builder = StateGraph(CVBuilderState)
    
    # Add nodes
    builder.add_node("input_collector", input_collector)
    builder.add_node("info_extractor", info_extractor)
    builder.add_node("missing_info_hitl", missing_info_hitl)
    builder.add_node("job_analyzer", job_analyzer)
    builder.add_node("cv_generator", cv_generator)
    builder.add_node("quality_checker", quality_checker)
    builder.add_node("hitl_approval", hitl_approval)
    builder.add_node("export", export_tool)
    
    # Define edges
    # Start → Input Collection
    builder.add_edge(START, "input_collector")
    
    # Input → Info Extraction
    builder.add_edge("input_collector", "info_extractor")
    
    # Info Extraction → Conditional routing
    builder.add_conditional_edges(
        "info_extractor",
        route_after_extraction,
        {
            "job_analyzer": "job_analyzer",
            "missing_info_hitl": "missing_info_hitl"
        }
    )
    
    # Missing Info HITL uses Command to route dynamically
    # (it returns Command objects with goto attribute)
    # This edge exists for graphing reasons only
    builder.add_conditional_edges(
        "missing_info_hitl",
        lambda state: "continue",  # dummy router
        {
            "continue": "job_analyzer",
            "incomplete": "missing_info_hitl",
        }
    )
    
    # Job Analysis → CV Generation
    builder.add_edge("job_analyzer", "cv_generator")
    
    # CV Generation → Quality Check
    builder.add_edge("cv_generator", "quality_checker")
    
    # Quality Check → Conditional routing
    builder.add_conditional_edges(
        "quality_checker",
        should_retry,
        {
            "regenerate": "cv_generator",  # Loop back for retry
            "approve": "hitl_approval"      # Proceed to human review
        }
    )
    
    # HITL Approval uses Command to route dynamically
    # (it returns Command objects with goto attribute)
    # This edge exists for graphing reasons only
    builder.add_conditional_edges(
        "hitl_approval",
        lambda state: "approve",
        {
            "approve": "export",
            "reject/feedback": "cv_generator",
        }
    )
    
    # Export → End
    builder.add_edge("export", END)
    
    # Use provided checkpointer or create default
    if checkpointer is None:
        checkpointer = get_checkpointer()
    
    # Compile the graph
    graph = builder.compile(checkpointer=checkpointer)
    
    return graph


def get_graph_diagram() -> str:
    """Get a text representation of the graph for documentation."""
    return """
    ┌──────────────────────────────────────────────────────────────────┐
    │                    CV Builder Agent Graph                         │
    ├──────────────────────────────────────────────────────────────────┤
    │                                                                   │
    │  START                                                            │
    │    │                                                              │
    │    ▼                                                              │
    │  ┌───────────────────┐                                           │
    │  │  Input Collector  │  Chat / File / Guided modes               │
    │  └─────────┬─────────┘                                           │
    │            │                                                      │
    │            ▼                                                      │
    │  ┌───────────────────┐                                           │
    │  │  Info Extractor   │  LLM: Parse & extract structured data     │
    │  └─────────┬─────────┘                                           │
    │            │                                                      │
    │      ┌─────┴─────┐                                               │
    │      │           │                                               │
    │  Complete?    Missing?                                           │
    │      │           │                                               │
    │      │           ▼                                               │
    │      │  ┌───────────────────┐                                    │
    │      │  │ Missing Info HITL │  Ask only for gaps + suggestions   │
    │      │  └─────────┬─────────┘                                    │
    │      │            │                                              │
    │      ▼            ▼                                              │
    │  ┌───────────────────┐                                           │
    │  │   Job Analyzer    │  LLM: Extract requirements                │
    │  └─────────┬─────────┘                                           │
    │            │                                                      │
    │            ▼                                                      │
    │  ┌───────────────────┐ ◄──────────────────────────────┐          │
    │  │   CV Generator    │  LLM: Create tailored CV       │          │
    │  └─────────┬─────────┘                                │          │
    │            │                                          │          │
    │            ▼                                          │          │
    │  ┌───────────────────┐                                │          │
    │  │  Quality Checker  │  Conditional routing           │          │
    │  └─────────┬─────────┘                                │          │
    │            │                                          │          │
    │      ┌─────┴─────┐                                    │          │
    │      │           │                                    │          │
    │    Pass?      Fail? ──────────────────────────────────┘          │
    │      │                                                           │
    │      ▼                                                           │
    │  ┌───────────────────┐                                           │
    │  │  HITL Approval    │  Human review & feedback                  │
    │  └─────────┬─────────┘                                           │
    │            │                                   │                 │
    │      ┌─────┴─────┐                            │                 │
    │      │           │                            │                 │
    │   Approve     Reject ─────────────────────────┘                 │
    │      │                                                           │
    │      ▼                                                           │
    │  ┌───────────────────┐                                           │
    │  │    Export Tool    │  Save to MD/PDF/DOCX/JSON/TXT               │
    │  └─────────┬─────────┘                                           │
    │            │                                                      │
    │            ▼                                                      │
    │          END                                                      │
    │                                                                   │
    └──────────────────────────────────────────────────────────────────┘
    
    Nodes: 8 total
    - Input Collector (interactive)
    - Info Extractor (LLM)
    - Missing Info HITL (human-in-the-loop)
    - Job Analyzer (LLM)
    - CV Generator (LLM)
    - Quality Checker (conditional)
    - HITL Approval (human-in-the-loop)
    - Export Tool (tool)
    """
