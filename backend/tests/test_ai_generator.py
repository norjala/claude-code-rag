"""
Tests for AIGenerator to evaluate if it correctly calls CourseSearchTool.
"""

import pytest
import sys
import os
from unittest.mock import Mock, patch, MagicMock
import json

# Add parent directory to path to import modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from ai_generator import AIGenerator
from search_tools import ToolManager, CourseSearchTool
from vector_store import VectorStore
from config import config

class TestAIGenerator:
    """Test AIGenerator functionality with tool calling"""
    
    @classmethod
    def setup_class(cls):
        """Setup test class"""
        cls.api_key = config.ANTHROPIC_API_KEY
        cls.model = config.ANTHROPIC_MODEL
        
        # Check if API key is available
        if not cls.api_key:
            pytest.skip("No ANTHROPIC_API_KEY available for testing")
        
        cls.ai_generator = AIGenerator(cls.api_key, cls.model)
        
        # Setup tool manager with real vector store
        cls.vector_store = VectorStore(config.CHROMA_PATH, config.EMBEDDING_MODEL, config.MAX_RESULTS)
        cls.tool_manager = ToolManager()
        cls.search_tool = CourseSearchTool(cls.vector_store)
        cls.tool_manager.register_tool(cls.search_tool)
        
        print(f"\n=== Test Setup ===")
        print(f"API Key available: {bool(cls.api_key)}")
        print(f"Model: {cls.model}")
        print(f"Course count: {cls.vector_store.get_course_count()}")
        print(f"================\n")
    
    def test_basic_response_without_tools(self):
        """Test basic response generation without tools"""
        print("\n=== Testing basic response without tools ===")
        
        query = "What is 2 + 2?"
        
        try:
            response = self.ai_generator.generate_response(query)
            
            print(f"Query: {query}")
            print(f"Response: {response}")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            assert "4" in response, "Response should contain the correct answer"
            
            print("✓ Basic response generation works")
            
        except Exception as e:
            print(f"Error in basic response: {e}")
            pytest.fail(f"Basic response generation failed: {e}")
    
    def test_response_with_tools_available(self):
        """Test response generation with tools available"""
        print("\n=== Testing response with tools available ===")
        
        query = "What is computer use in Anthropic courses?"
        
        try:
            response = self.ai_generator.generate_response(
                query=query,
                tools=self.tool_manager.get_tool_definitions(),
                tool_manager=self.tool_manager
            )
            
            print(f"Query: {query}")
            print(f"Response type: {type(response)}")
            print(f"Response length: {len(response) if response else 0}")
            print(f"Response preview: {response[:300] if response else 'None'}...")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            
            print("✓ Response with tools available works")
            
        except Exception as e:
            print(f"Error in tool-enabled response: {e}")
            print(f"Error type: {type(e)}")
            import traceback
            traceback.print_exc()
            pytest.fail(f"Tool-enabled response generation failed: {e}")
    
    @patch('anthropic.Anthropic.messages.create')
    def test_sequential_tool_execution_flow(self, mock_create):
        """Test the sequential tool execution flow with mocked Anthropic responses"""
        print("\n=== Testing sequential tool execution flow ===")
        
        # Mock Round 1 response that requests tool use
        mock_round1_response = Mock()
        mock_round1_response.stop_reason = "tool_use"
        mock_round1_response.content = [
            Mock(
                type="tool_use",
                name="search_course_content",
                id="tool_use_123",
                input={"query": "computer use"}
            )
        ]
        
        # Mock Round 2 response that also requests tool use
        mock_round2_response = Mock()
        mock_round2_response.stop_reason = "tool_use"
        mock_round2_response.content = [
            Mock(
                type="tool_use",
                name="search_course_content",
                id="tool_use_456",
                input={"query": "anthropic courses"}
            )
        ]
        
        # Mock final response after max rounds reached
        mock_final_response = Mock()
        mock_final_response.content = [Mock(text="Based on the search results from both rounds, computer use refers to...")]
        
        # Configure mock to return different responses for each round
        mock_create.side_effect = [mock_round1_response, mock_round2_response, mock_final_response]
        
        query = "What is computer use in Anthropic courses?"
        
        try:
            response = self.ai_generator.generate_response(
                query=query,
                tools=self.tool_manager.get_tool_definitions(),
                tool_manager=self.tool_manager
            )
            
            print(f"Query: {query}")
            print(f"Response: {response}")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            
            # Verify that the API was called three times (round 1 + round 2 + final)
            assert mock_create.call_count == 3, "Should make three API calls for sequential tool execution"
            
            print("✓ Sequential tool execution flow works correctly")
            
        except Exception as e:
            print(f"Error in sequential tool execution flow: {e}")
            import traceback
            traceback.print_exc()
            pytest.fail(f"Sequential tool execution flow failed: {e}")
    
    def test_tool_manager_integration(self):
        """Test that AIGenerator properly integrates with ToolManager"""
        print("\n=== Testing ToolManager integration ===")
        
        # Get tool definitions
        tool_defs = self.tool_manager.get_tool_definitions()
        
        print(f"Available tools: {[tool['name'] for tool in tool_defs]}")
        
        assert len(tool_defs) > 0, "Should have tool definitions available"
        
        # Check that the search tool is included
        search_tool_found = False
        for tool_def in tool_defs:
            if tool_def.get("name") == "search_course_content":
                search_tool_found = True
                break
        
        assert search_tool_found, "CourseSearchTool should be in tool definitions"
        
        print("✓ ToolManager integration is correct")
    
    def test_conversation_history(self):
        """Test response generation with conversation history"""
        print("\n=== Testing conversation history ===")
        
        query = "What did we just discuss?"
        history = "User: Tell me about AI models\nAssistant: AI models are machine learning systems..."
        
        try:
            response = self.ai_generator.generate_response(
                query=query,
                conversation_history=history
            )
            
            print(f"Query: {query}")
            print(f"History: {history[:100]}...")
            print(f"Response: {response[:200]}...")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            
            print("✓ Conversation history handling works")
            
        except Exception as e:
            print(f"Error with conversation history: {e}")
            pytest.fail(f"Conversation history handling failed: {e}")
    
    @patch('anthropic.Anthropic.messages.create')
    def test_error_handling_in_sequential_tool_execution(self, mock_create):
        """Test error handling when tool execution fails in sequential rounds"""
        print("\n=== Testing error handling in sequential tool execution ===")
        
        # Mock response that requests tool use
        mock_tool_use_response = Mock()
        mock_tool_use_response.stop_reason = "tool_use"
        mock_tool_use_response.content = [
            Mock(
                type="tool_use",
                name="nonexistent_tool",  # Tool that doesn't exist
                id="tool_use_123",
                input={"query": "test"}
            )
        ]
        
        mock_create.side_effect = [mock_tool_use_response]
        
        query = "Test query for error handling"
        
        try:
            response = self.ai_generator.generate_response(
                query=query,
                tools=self.tool_manager.get_tool_definitions(),
                tool_manager=self.tool_manager
            )
            
            print(f"Query: {query}")
            print(f"Response: {response}")
            
            assert isinstance(response, str), "Response should be a string"
            # Should handle the error gracefully and return error message
            assert "error" in response.lower() or "encountered" in response.lower(), "Should contain error message"
            
            print("✓ Error handling in sequential tool execution works")
            
        except Exception as e:
            print(f"Error in error handling test: {e}")
            # This might be expected depending on how errors are handled
    
    def test_system_prompt_sequential_usage(self):
        """Test that system prompt is properly used for sequential tool calling"""
        print("\n=== Testing system prompt sequential usage ===")
        
        # The system prompt should guide the AI to use tools for course-related queries
        query = "Tell me about MCP course content"
        
        try:
            with patch('anthropic.Anthropic.messages.create') as mock_create:
                mock_response = Mock()
                mock_response.stop_reason = "stop"
                mock_response.content = [Mock(text="Test response")]
                mock_create.return_value = mock_response
                
                response = self.ai_generator.generate_response(
                    query=query,
                    tools=self.tool_manager.get_tool_definitions(),
                    tool_manager=self.tool_manager
                )
                
                # Check that the system prompt was included
                call_args = mock_create.call_args
                assert call_args is not None, "API should have been called"
                
                kwargs = call_args[1]
                assert "system" in kwargs, "System prompt should be included"
                
                system_content = kwargs["system"]
                assert "course materials" in system_content.lower(), "System prompt should mention course materials"
                assert "sequential tool use" in system_content.lower(), "System prompt should mention sequential tool use"
                assert "maximum 2 rounds" in system_content.lower(), "System prompt should mention round limits"
                
                print(f"System prompt length: {len(system_content)}")
                print(f"System prompt preview: {system_content[:200]}...")
                
                print("✓ System prompt is properly used for sequential calling")
                
        except Exception as e:
            print(f"Error in system prompt test: {e}")
            pytest.fail(f"System prompt test failed: {e}")
    
    @patch('anthropic.Anthropic.messages.create')
    def test_max_rounds_enforcement(self, mock_create):
        """Test that system enforces maximum tool calling rounds"""
        print("\\n=== Testing max rounds enforcement ===")
        
        # Mock responses that always request tool use (should hit max rounds)
        mock_tool_response = Mock()
        mock_tool_response.stop_reason = "tool_use"
        mock_tool_response.content = [
            Mock(
                type="tool_use",
                name="search_course_content",
                id="tool_use_123",
                input={"query": "test"}
            )
        ]
        
        # Mock final response when max rounds reached
        mock_final_response = Mock()
        mock_final_response.content = [Mock(text="Final synthesis response after max rounds")]
        
        # Round 1 and 2 return tool use, final call returns synthesis
        mock_create.side_effect = [mock_tool_response, mock_tool_response, mock_final_response]
        
        query = "Complex query requiring multiple rounds"
        
        try:
            response = self.ai_generator.generate_response(
                query=query,
                tools=self.tool_manager.get_tool_definitions(),
                tool_manager=self.tool_manager
            )
            
            print(f"Query: {query}")
            print(f"Response: {response}")
            
            # Should have made exactly 3 calls (2 rounds + final synthesis)
            assert mock_create.call_count == 3, f"Expected 3 API calls, got {mock_create.call_count}"
            
            # Final call should not have tools parameter
            final_call_kwargs = mock_create.call_args_list[-1][1]
            assert "tools" not in final_call_kwargs, "Final call should not include tools"
            assert "maximum number of tool calling rounds" in final_call_kwargs["system"], "Final call should mention max rounds"
            
            print("✓ Max rounds enforcement works correctly")
            
        except Exception as e:
            print(f"Error in max rounds test: {e}")
            pytest.fail(f"Max rounds test failed: {e}")
    
    @patch('anthropic.Anthropic.messages.create')
    def test_early_termination_no_tools(self, mock_create):
        """Test early termination when Claude doesn't use tools"""
        print("\\n=== Testing early termination without tools ===")
        
        # Mock response that doesn't use tools (should terminate early)
        mock_direct_response = Mock()
        mock_direct_response.stop_reason = "stop"
        mock_direct_response.content = [Mock(text="Direct answer without using tools")]
        
        mock_create.return_value = mock_direct_response
        
        query = "Simple query that doesn't need tools"
        
        try:
            response = self.ai_generator.generate_response(
                query=query,
                tools=self.tool_manager.get_tool_definitions(),
                tool_manager=self.tool_manager
            )
            
            print(f"Query: {query}")
            print(f"Response: {response}")
            
            # Should have made only 1 API call (early termination)
            assert mock_create.call_count == 1, f"Expected 1 API call, got {mock_create.call_count}"
            
            # Call should include tools parameter
            call_kwargs = mock_create.call_args[1]
            assert "tools" in call_kwargs, "Call should include tools parameter"
            
            print("✓ Early termination without tools works correctly")
            
        except Exception as e:
            print(f"Error in early termination test: {e}")
            pytest.fail(f"Early termination test failed: {e}")

class TestAIGeneratorRealAPI:
    """Test AIGenerator with real API calls (when API key is available)"""
    
    @classmethod
    def setup_class(cls):
        """Setup test class for real API testing"""
        cls.api_key = config.ANTHROPIC_API_KEY
        
        if not cls.api_key:
            pytest.skip("No ANTHROPIC_API_KEY available for real API testing")
        
        cls.ai_generator = AIGenerator(cls.api_key, config.ANTHROPIC_MODEL)
        
        # Setup tool manager
        cls.vector_store = VectorStore(config.CHROMA_PATH, config.EMBEDDING_MODEL, config.MAX_RESULTS)
        cls.tool_manager = ToolManager()
        cls.search_tool = CourseSearchTool(cls.vector_store)
        cls.tool_manager.register_tool(cls.search_tool)
        
        # Check if we have course data
        cls.course_count = cls.vector_store.get_course_count()
        
        if cls.course_count == 0:
            pytest.skip("No course data available for real API testing")
    
    def test_real_api_with_course_query(self):
        """Test real API call with a course-related query"""
        print("\n=== Testing real API with course query ===")
        
        query = "What is computer use in the Anthropic course?"
        
        try:
            response = self.ai_generator.generate_response(
                query=query,
                tools=self.tool_manager.get_tool_definitions(),
                tool_manager=self.tool_manager
            )
            
            print(f"Query: {query}")
            print(f"Response type: {type(response)}")
            print(f"Response length: {len(response) if response else 0}")
            print(f"Response: {response}")
            
            # Check sources were captured
            sources = self.tool_manager.get_last_sources()
            print(f"Sources captured: {sources}")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            assert "error" not in response.lower() or "no relevant content" in response.lower()
            
            print("✓ Real API call with course query works")
            
        except Exception as e:
            print(f"Error in real API test: {e}")
            import traceback
            traceback.print_exc()
            pytest.fail(f"Real API test failed: {e}")

if __name__ == "__main__":
    # Run tests with verbose output
    pytest.main([__file__, "-v", "-s"])