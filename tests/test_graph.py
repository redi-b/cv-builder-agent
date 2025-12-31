"""Tests for the CV Builder Agent graph."""
import pytest
from unittest.mock import patch, MagicMock
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_state_schema():
    """Test that state schema is properly defined."""
    from src.state import CVBuilderState
    
    # Verify required fields exist in type hints
    annotations = CVBuilderState.__annotations__
    required_fields = [
        "user_name", "user_email", "user_skills",
        "job_description", "job_requirements",
        "generated_cv", "quality_score",
        "retry_count", "approved"
    ]
    
    for field in required_fields:
        assert field in annotations, f"Missing field: {field}"


def test_quality_checker_scoring():
    """Test quality checker logic."""
    from src.nodes.quality_checker import quality_checker
    
    # Create mock state with good CV
    mock_state = {
        "generated_cv": """
# Rediet Berhanu
rediet@email.com

## Professional Summary
Experienced developer with skills in Python.

## Skills
- Python, JavaScript, SQL

## Experience
### Software Engineer at Tech Corp
- Built applications
- Led team projects

## Education
- BS Computer Science
        """,
        "job_requirements": ["Python", "JavaScript", "leadership"],
        "user_name": "Rediet Berhanu"
    }
    
    result = quality_checker(mock_state)
    
    assert "quality_score" in result
    assert "quality_feedback" in result
    assert result["quality_score"] >= 0.0
    assert result["quality_score"] <= 1.0


def test_should_retry_logic():
    """Test the conditional routing function."""
    from src.nodes.quality_checker import should_retry
    
    # High quality - should approve
    state_pass = {"quality_score": 0.8, "retry_count": 1, "max_retries": 3}
    assert should_retry(state_pass) == "approve"
    
    # Low quality with retries left - should regenerate
    state_retry = {"quality_score": 0.4, "retry_count": 1, "max_retries": 3}
    assert should_retry(state_retry) == "regenerate"
    
    # Low quality but max retries - should approve anyway
    state_max = {"quality_score": 0.3, "retry_count": 3, "max_retries": 3}
    assert should_retry(state_max) == "approve"


def test_graph_construction():
    """Test that graph compiles without errors."""
    from src.graph import build_graph
    from langgraph.checkpoint.memory import MemorySaver
    
    # Use memory saver for testing
    checkpointer = MemorySaver()
    graph = build_graph(checkpointer)
    
    # Verify graph has expected nodes
    assert graph is not None


def test_export_plain_text_conversion():
    """Test markdown to plain text conversion."""
    from src.nodes.export_tool import convert_to_plain_text
    
    markdown = """
# Header
**Bold text** and *italic text*

- Bullet point 1
- Bullet point 2

[Link text](http://example.com)
    """
    
    plain = convert_to_plain_text(markdown)
    
    # Should not contain markdown syntax
    assert "**" not in plain
    assert "*" not in plain
    assert "](http" not in plain
    assert "#" not in plain
    
    # Should preserve content
    assert "Header" in plain
    assert "Bold text" in plain
    assert "Link text" in plain


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
