"""
Tests for CourseSearchTool to evaluate its execute method output.
"""

import pytest
import sys
import os

# Add parent directory to path to import modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from search_tools import CourseSearchTool, ToolManager
from vector_store import VectorStore
from config import config

class TestCourseSearchTool:
    """Test CourseSearchTool functionality with real data"""
    
    @classmethod
    def setup_class(cls):
        """Setup test class with real vector store"""
        cls.vector_store = VectorStore(config.CHROMA_PATH, config.EMBEDDING_MODEL, config.MAX_RESULTS)
        cls.search_tool = CourseSearchTool(cls.vector_store)
        
        # Check if we have any course data
        cls.course_count = cls.vector_store.get_course_count()
        cls.course_titles = cls.vector_store.get_existing_course_titles()
        
        print(f"\n=== Test Setup ===")
        print(f"Course count: {cls.course_count}")
        print(f"Course titles: {cls.course_titles}")
        print(f"================\n")
    
    def test_tool_definition(self):
        """Test that tool definition is properly structured"""
        tool_def = self.search_tool.get_tool_definition()
        
        assert "name" in tool_def
        assert "description" in tool_def
        assert "input_schema" in tool_def
        assert tool_def["name"] == "search_course_content"
        
        # Check required parameters
        schema = tool_def["input_schema"]
        assert "properties" in schema
        assert "query" in schema["properties"]
        assert "required" in schema
        assert "query" in schema["required"]
        
        print("✓ Tool definition is properly structured")
    
    def test_execute_with_valid_query(self):
        """Test execute with a basic content query"""
        print("\n=== Testing basic content query ===")
        
        if self.course_count == 0:
            pytest.skip("No course data available for testing")
        
        # Test with a general query
        result = self.search_tool.execute("computer use")
        
        print(f"Query: 'computer use'")
        print(f"Result type: {type(result)}")
        print(f"Result length: {len(result) if result else 0}")
        print(f"Result preview: {result[:200] if result else 'None'}...")
        
        assert isinstance(result, str), f"Expected string result, got {type(result)}"
        assert len(result) > 0, "Result should not be empty"
        assert "error" not in result.lower() or "no relevant content found" in result.lower()
    
    def test_execute_with_course_filter(self):
        """Test execute with course name filtering"""
        print("\n=== Testing course-filtered query ===")
        
        if self.course_count == 0:
            pytest.skip("No course data available for testing")
        
        if not self.course_titles:
            pytest.skip("No course titles available for testing")
        
        # Use the first available course title
        course_name = self.course_titles[0]
        result = self.search_tool.execute("introduction", course_name=course_name)
        
        print(f"Query: 'introduction' in course '{course_name}'")
        print(f"Result type: {type(result)}")
        print(f"Result length: {len(result) if result else 0}")
        print(f"Result preview: {result[:200] if result else 'None'}...")
        
        assert isinstance(result, str), f"Expected string result, got {type(result)}"
        assert len(result) > 0, "Result should not be empty"
    
    def test_execute_with_invalid_course(self):
        """Test execute with non-existent course name"""
        print("\n=== Testing invalid course query ===")
        
        result = self.search_tool.execute("test query", course_name="NonExistentCourse123")
        
        print(f"Query: 'test query' in course 'NonExistentCourse123'")
        print(f"Result: {result}")
        
        assert isinstance(result, str), f"Expected string result, got {type(result)}"
        assert "no course found" in result.lower() or "error" in result.lower()
    
    def test_execute_with_empty_query(self):
        """Test execute with empty query string"""
        print("\n=== Testing empty query ===")
        
        result = self.search_tool.execute("")
        
        print(f"Query: ''")
        print(f"Result: {result}")
        
        assert isinstance(result, str), f"Expected string result, got {type(result)}"
        # Should either return no results or handle gracefully
    
    def test_execute_with_lesson_filter(self):
        """Test execute with lesson number filtering"""
        print("\n=== Testing lesson-filtered query ===")
        
        if self.course_count == 0:
            pytest.skip("No course data available for testing")
        
        if not self.course_titles:
            pytest.skip("No course titles available for testing")
        
        # Use first available course and lesson 0 (introduction)
        course_name = self.course_titles[0]
        result = self.search_tool.execute("introduction", course_name=course_name, lesson_number=0)
        
        print(f"Query: 'introduction' in course '{course_name}' lesson 0")
        print(f"Result type: {type(result)}")
        print(f"Result length: {len(result) if result else 0}")
        print(f"Result preview: {result[:200] if result else 'None'}...")
        
        assert isinstance(result, str), f"Expected string result, got {type(result)}"
    
    def test_source_tracking(self):
        """Test that sources are properly tracked"""
        print("\n=== Testing source tracking ===")
        
        if self.course_count == 0:
            pytest.skip("No course data available for testing")
        
        # Reset sources first
        self.search_tool.last_sources = []
        
        # Execute a search
        result = self.search_tool.execute("computer")
        
        print(f"Query: 'computer'")
        print(f"Last sources: {self.search_tool.last_sources}")
        
        # Sources should be tracked if results were found
        if "no relevant content found" not in result.lower():
            assert len(self.search_tool.last_sources) > 0, "Sources should be tracked when results are found"
        
        # Check source format
        for source in self.search_tool.last_sources:
            assert isinstance(source, str), "Each source should be a string"
            print(f"Source: {source}")
    
    def test_error_handling(self):
        """Test error handling in various scenarios"""
        print("\n=== Testing error handling ===")
        
        # Test with None query (should be handled gracefully)
        try:
            result = self.search_tool.execute(None)
            print(f"None query result: {result}")
            assert isinstance(result, str), "Should handle None query gracefully"
        except Exception as e:
            print(f"Exception with None query: {e}")
            # This is acceptable - tool should handle or raise appropriate error
        
        # Test with extremely long query
        long_query = "test " * 1000
        result = self.search_tool.execute(long_query)
        print(f"Long query result type: {type(result)}")
        assert isinstance(result, str), "Should handle long queries"

class TestToolManager:
    """Test ToolManager integration with CourseSearchTool"""
    
    @classmethod
    def setup_class(cls):
        """Setup test class"""
        cls.vector_store = VectorStore(config.CHROMA_PATH, config.EMBEDDING_MODEL, config.MAX_RESULTS)
        cls.tool_manager = ToolManager()
        cls.search_tool = CourseSearchTool(cls.vector_store)
        cls.tool_manager.register_tool(cls.search_tool)
    
    def test_tool_registration(self):
        """Test tool registration in ToolManager"""
        tool_defs = self.tool_manager.get_tool_definitions()
        
        assert len(tool_defs) >= 1, "At least one tool should be registered"
        
        # Find the search tool
        search_tool_def = None
        for tool_def in tool_defs:
            if tool_def.get("name") == "search_course_content":
                search_tool_def = tool_def
                break
        
        assert search_tool_def is not None, "CourseSearchTool should be registered"
        print("✓ CourseSearchTool is properly registered")
    
    def test_tool_execution_via_manager(self):
        """Test executing tool via ToolManager"""
        print("\n=== Testing tool execution via ToolManager ===")
        
        result = self.tool_manager.execute_tool(
            "search_course_content",
            query="test query"
        )
        
        print(f"Tool execution result: {result[:100] if result else 'None'}...")
        
        assert isinstance(result, str), "ToolManager should return string result"
        assert "tool 'search_course_content' not found" not in result.lower()
    
    def test_source_retrieval(self):
        """Test source retrieval from ToolManager"""
        print("\n=== Testing source retrieval ===")
        
        # Execute a search first
        self.tool_manager.execute_tool(
            "search_course_content", 
            query="computer"
        )
        
        # Get sources
        sources = self.tool_manager.get_last_sources()
        
        print(f"Retrieved sources: {sources}")
        
        assert isinstance(sources, list), "Sources should be a list"
        
        # Reset sources
        self.tool_manager.reset_sources()
        empty_sources = self.tool_manager.get_last_sources()
        
        print(f"Sources after reset: {empty_sources}")
        assert len(empty_sources) == 0, "Sources should be empty after reset"

if __name__ == "__main__":
    # Run tests with verbose output
    pytest.main([__file__, "-v", "-s"])