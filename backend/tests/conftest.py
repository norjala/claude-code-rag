"""
Shared test fixtures and configuration for the RAG system tests.
"""

import pytest
import tempfile
import shutil
import os
import sys
from unittest.mock import Mock, patch
from pathlib import Path

# Add parent directory to path to import modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from fastapi.testclient import TestClient
from rag_system import RAGSystem
from config import config


@pytest.fixture(scope="session")
def test_config():
    """Provide test configuration with overrides"""
    from dataclasses import replace
    test_config = replace(
        config,
        CHUNK_SIZE=500,  # Smaller for testing
        CHUNK_OVERLAP=50,
        MAX_RESULTS=3,
        MAX_HISTORY=1,
        CHROMA_PATH="./test_chroma_db"  # Use different DB for tests
    )
    return test_config


@pytest.fixture(scope="session")
def sample_course_content():
    """Sample course content for testing"""
    return """Course Title: Introduction to AI Testing
Course Link: https://example.com/ai-testing
Course Instructor: Dr. Test Case

Lesson 0: Introduction
Lesson Link: https://example.com/lesson0
Welcome to Introduction to AI Testing. This course covers the fundamentals of testing AI systems, including unit tests, integration tests, and API tests.

Lesson 1: Unit Testing
Lesson Link: https://example.com/lesson1
Unit testing is the foundation of testing. It involves testing individual components in isolation. For AI systems, this means testing each module separately.

Lesson 2: Integration Testing
Lesson Link: https://example.com/lesson2
Integration testing checks how different components work together. In AI systems, this includes testing the interaction between data processing, model inference, and output generation.

Lesson 3: API Testing
Lesson Link: https://example.com/lesson3
API testing ensures that the application programming interfaces work correctly. This includes testing endpoints, request/response handling, and error scenarios.
"""


@pytest.fixture(scope="session")
def test_docs_dir(sample_course_content):
    """Create a temporary directory with test documents"""
    temp_dir = tempfile.mkdtemp()
    
    # Create a test document
    test_file = os.path.join(temp_dir, "test_course.txt")
    with open(test_file, "w", encoding="utf-8") as f:
        f.write(sample_course_content)
    
    yield temp_dir
    
    # Cleanup
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture(scope="session")
def test_rag_system(test_config, test_docs_dir):
    """Create a RAG system instance with test data"""
    rag_system = RAGSystem(test_config)
    
    # Load test documents
    try:
        rag_system.add_course_folder(test_docs_dir, clear_existing=True)
    except Exception as e:
        print(f"Warning: Could not load test documents: {e}")
    
    yield rag_system
    
    # Cleanup
    try:
        rag_system.vector_store.clear_all_data()
    except Exception:
        pass


@pytest.fixture
def mock_anthropic_client():
    """Mock Anthropic client for testing without API calls"""
    with patch('anthropic.Anthropic') as mock_client:
        mock_instance = Mock()
        mock_client.return_value = mock_instance
        
        # Mock response structure
        mock_response = Mock()
        mock_response.content = [Mock()]
        mock_response.content[0].text = "This is a mocked response from Claude."
        mock_response.content[0].type = "text"
        
        mock_instance.messages.create.return_value = mock_response
        
        yield mock_instance


@pytest.fixture
def api_client():
    """Create a test client for API testing"""
    # Import here to avoid circular imports and static file mounting issues
    from fastapi import FastAPI, HTTPException
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel
    from typing import List, Optional
    
    # Create a minimal test app that mirrors the main app structure
    test_app = FastAPI(title="Test Course Materials RAG System")
    
    # Add CORS middleware
    test_app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Import models and system components
    from rag_system import RAGSystem
    from config import config
    
    # Initialize test RAG system
    test_rag_system = RAGSystem(config)
    
    # Pydantic models
    class QueryRequest(BaseModel):
        query: str
        session_id: Optional[str] = None

    class QueryResponse(BaseModel):
        answer: str
        sources: List[str]
        session_id: str

    class CourseStats(BaseModel):
        total_courses: int
        course_titles: List[str]
    
    # API endpoints
    @test_app.post("/api/query", response_model=QueryResponse)
    async def query_documents(request: QueryRequest):
        try:
            session_id = request.session_id
            if not session_id:
                session_id = test_rag_system.session_manager.create_session()
            
            answer, sources = test_rag_system.query(request.query, session_id)
            
            return QueryResponse(
                answer=answer,
                sources=sources,
                session_id=session_id
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @test_app.get("/api/courses", response_model=CourseStats)
    async def get_course_stats():
        try:
            analytics = test_rag_system.get_course_analytics()
            return CourseStats(
                total_courses=analytics["total_courses"],
                course_titles=analytics["course_titles"]
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    @test_app.get("/")
    async def root():
        return {"message": "Course Materials RAG System Test API"}
    
    return TestClient(test_app)


@pytest.fixture
def mock_session_id():
    """Provide a mock session ID for testing"""
    return "test-session-12345"


@pytest.fixture(autouse=True)
def suppress_warnings():
    """Suppress common warnings during testing"""
    import warnings
    warnings.filterwarnings("ignore", message=".*resource_tracker.*")
    warnings.filterwarnings("ignore", category=DeprecationWarning)
    warnings.filterwarnings("ignore", category=PendingDeprecationWarning)


@pytest.fixture
def mock_course_analytics():
    """Mock course analytics data for testing"""
    return {
        "total_courses": 1,
        "course_titles": ["Introduction to AI Testing"],
        "total_chunks": 4,
        "courses": [
            {
                "title": "Introduction to AI Testing",
                "instructor": "Dr. Test Case",
                "link": "https://example.com/ai-testing",
                "lessons": 4
            }
        ]
    }


@pytest.fixture
def mock_query_response():
    """Mock query response for testing"""
    return (
        "This is a test response about AI testing fundamentals. "
        "The course covers unit testing, integration testing, and API testing.",
        ["Introduction to AI Testing - Lesson 0: Introduction"]
    )


@pytest.fixture(scope="function")
def clean_test_session(test_rag_system):
    """Ensure clean session state for each test"""
    # Clear any existing sessions
    test_rag_system.session_manager.sessions.clear()
    yield test_rag_system


@pytest.fixture
def sample_queries():
    """Common test queries for reuse across tests"""
    return {
        "basic": "What is testing?",
        "course_specific": "Tell me about the AI Testing course",
        "lesson_specific": "What is unit testing?",
        "general": "What is the capital of France?",
        "empty": "",
        "complex": "Compare unit testing and integration testing approaches"
    }


# Utility functions for tests
def assert_valid_response(response, sources):
    """Helper function to validate response format"""
    assert isinstance(response, str), "Response should be a string"
    assert len(response) > 0, "Response should not be empty"
    assert isinstance(sources, list), "Sources should be a list"


def assert_api_response_format(response_json):
    """Helper function to validate API response format"""
    assert "answer" in response_json, "Response should contain 'answer'"
    assert "sources" in response_json, "Response should contain 'sources'"
    assert "session_id" in response_json, "Response should contain 'session_id'"
    assert isinstance(response_json["answer"], str), "Answer should be a string"
    assert isinstance(response_json["sources"], list), "Sources should be a list"
    assert isinstance(response_json["session_id"], str), "Session ID should be a string"