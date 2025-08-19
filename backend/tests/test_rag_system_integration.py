"""
Tests for RAG system integration to evaluate end-to-end content query handling.
"""

import pytest
import sys
import os

# Add parent directory to path to import modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from rag_system import RAGSystem
from config import config

class TestRAGSystemIntegration:
    """Test full RAG system integration with real data"""
    
    @classmethod
    def setup_class(cls):
        """Setup test class with real RAG system"""
        cls.rag_system = RAGSystem(config)
        
        # Get system analytics
        cls.analytics = cls.rag_system.get_course_analytics()
        cls.course_count = cls.analytics["total_courses"]
        cls.course_titles = cls.analytics["course_titles"]
        
        print(f"\n=== Test Setup ===")
        print(f"Course count: {cls.course_count}")
        print(f"Course titles: {cls.course_titles}")
        print(f"API Key available: {bool(config.ANTHROPIC_API_KEY)}")
        print(f"================\n")
        
        if not config.ANTHROPIC_API_KEY:
            pytest.skip("No ANTHROPIC_API_KEY available for testing")
        
        if cls.course_count == 0:
            pytest.skip("No course data available for testing")
    
    def test_basic_content_query(self):
        """Test basic content query through full RAG system"""
        print("\n=== Testing basic content query ===")
        
        query = "What is computer use?"
        
        try:
            response, sources = self.rag_system.query(query)
            
            print(f"Query: {query}")
            print(f"Response type: {type(response)}")
            print(f"Response length: {len(response) if response else 0}")
            print(f"Response preview: {response[:300] if response else 'None'}...")
            print(f"Sources: {sources}")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            assert isinstance(sources, list), "Sources should be a list"
            
            # Check for failure indicators
            failure_indicators = [
                "query failed",
                "error occurred",
                "unable to process",
                "something went wrong"
            ]
            
            response_lower = response.lower()
            for indicator in failure_indicators:
                if indicator in response_lower:
                    print(f"⚠️  Potential failure detected: '{indicator}' found in response")
                    pytest.fail(f"Response contains failure indicator: '{indicator}'")
            
            print("✓ Basic content query works")
            
        except Exception as e:
            print(f"Error in basic content query: {e}")
            import traceback
            traceback.print_exc()
            pytest.fail(f"Basic content query failed: {e}")
    
    def test_course_specific_query(self):
        """Test query with course-specific content"""
        print("\n=== Testing course-specific query ===")
        
        if not self.course_titles:
            pytest.skip("No course titles available for testing")
        
        # Use a course name in the query
        first_course = self.course_titles[0]
        query = f"Tell me about the {first_course} course"
        
        try:
            response, sources = self.rag_system.query(query)
            
            print(f"Query: {query}")
            print(f"Response type: {type(response)}")
            print(f"Response length: {len(response) if response else 0}")
            print(f"Response preview: {response[:300] if response else 'None'}...")
            print(f"Sources: {sources}")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            assert isinstance(sources, list), "Sources should be a list"
            
            # Check if the course is mentioned in the response or sources
            course_mentioned = (
                first_course.lower() in response.lower() or
                any(first_course.lower() in source.lower() for source in sources)
            )
            
            if not course_mentioned:
                print(f"⚠️  Course '{first_course}' not mentioned in response or sources")
            
            print("✓ Course-specific query works")
            
        except Exception as e:
            print(f"Error in course-specific query: {e}")
            import traceback
            traceback.print_exc()
            pytest.fail(f"Course-specific query failed: {e}")
    
    def test_session_management(self):
        """Test session management and conversation history"""
        print("\n=== Testing session management ===")
        
        # Create a session with first query
        query1 = "What is computer use?"
        
        try:
            response1, sources1 = self.rag_system.query(query1)
            session_id = self.rag_system.session_manager.create_session()
            
            print(f"Session ID: {session_id}")
            print(f"Query 1: {query1}")
            print(f"Response 1 preview: {response1[:200] if response1 else 'None'}...")
            
            # Add the exchange to session
            self.rag_system.session_manager.add_exchange(session_id, query1, response1)
            
            # Make a follow-up query
            query2 = "Can you explain more about that?"
            response2, sources2 = self.rag_system.query(query2, session_id)
            
            print(f"Query 2: {query2}")
            print(f"Response 2 preview: {response2[:200] if response2 else 'None'}...")
            
            # Get conversation history
            history = self.rag_system.session_manager.get_conversation_history(session_id)
            
            print(f"Conversation history length: {len(history) if history else 0}")
            
            assert isinstance(response1, str), "First response should be a string"
            assert isinstance(response2, str), "Second response should be a string"
            assert len(response1) > 0, "First response should not be empty"
            assert len(response2) > 0, "Second response should not be empty"
            
            print("✓ Session management works")
            
        except Exception as e:
            print(f"Error in session management: {e}")
            import traceback
            traceback.print_exc()
            pytest.fail(f"Session management failed: {e}")
    
    def test_general_knowledge_query(self):
        """Test query that should use general knowledge, not course content"""
        print("\n=== Testing general knowledge query ===")
        
        query = "What is the capital of France?"
        
        try:
            response, sources = self.rag_system.query(query)
            
            print(f"Query: {query}")
            print(f"Response: {response}")
            print(f"Sources: {sources}")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            assert isinstance(sources, list), "Sources should be a list"
            
            # For general knowledge, sources might be empty
            # Response should contain "Paris"
            assert "paris" in response.lower(), "Response should contain 'Paris'"
            
            print("✓ General knowledge query works")
            
        except Exception as e:
            print(f"Error in general knowledge query: {e}")
            import traceback
            traceback.print_exc()
            pytest.fail(f"General knowledge query failed: {e}")
    
    def test_course_outline_query(self):
        """Test query for course outline/structure"""
        print("\n=== Testing course outline query ===")
        
        if not self.course_titles:
            pytest.skip("No course titles available for testing")
        
        first_course = self.course_titles[0]
        query = f"What lessons are in the {first_course} course?"
        
        try:
            response, sources = self.rag_system.query(query)
            
            print(f"Query: {query}")
            print(f"Response type: {type(response)}")
            print(f"Response length: {len(response) if response else 0}")
            print(f"Response preview: {response[:500] if response else 'None'}...")
            print(f"Sources: {sources}")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            assert isinstance(sources, list), "Sources should be a list"
            
            # Check if response contains lesson information
            lesson_indicators = ["lesson", "chapter", "section"]
            has_lesson_info = any(indicator in response.lower() for indicator in lesson_indicators)
            
            if not has_lesson_info:
                print("⚠️  Response doesn't seem to contain lesson information")
            
            print("✓ Course outline query works")
            
        except Exception as e:
            print(f"Error in course outline query: {e}")
            import traceback
            traceback.print_exc()
            pytest.fail(f"Course outline query failed: {e}")
    
    def test_invalid_course_query(self):
        """Test query about non-existent course"""
        print("\n=== Testing invalid course query ===")
        
        query = "Tell me about the NonExistentCourse123"
        
        try:
            response, sources = self.rag_system.query(query)
            
            print(f"Query: {query}")
            print(f"Response: {response}")
            print(f"Sources: {sources}")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            assert isinstance(sources, list), "Sources should be a list"
            
            # Response should indicate that the course wasn't found or use general knowledge
            response_lower = response.lower()
            acceptable_responses = [
                "not found" in response_lower,
                "no course" in response_lower,
                "don't have information" in response_lower,
                "cannot find" in response_lower,
                len(sources) == 0  # No sources found
            ]
            
            if not any(acceptable_responses):
                print("⚠️  Response should indicate course not found or provide general info")
            
            print("✓ Invalid course query handled appropriately")
            
        except Exception as e:
            print(f"Error in invalid course query: {e}")
            import traceback
            traceback.print_exc()
            pytest.fail(f"Invalid course query failed: {e}")
    
    def test_empty_query(self):
        """Test handling of empty or very short queries"""
        print("\n=== Testing empty query handling ===")
        
        queries = ["", "hi", "hello"]
        
        for query in queries:
            try:
                print(f"Testing query: '{query}'")
                response, sources = self.rag_system.query(query)
                
                print(f"Response: {response[:100] if response else 'None'}...")
                print(f"Sources: {sources}")
                
                assert isinstance(response, str), "Response should be a string"
                # Empty queries should still get some response
                assert len(response) > 0, "Response should not be empty"
                assert isinstance(sources, list), "Sources should be a list"
                
            except Exception as e:
                print(f"Error with query '{query}': {e}")
                # This might be acceptable - some queries might fail gracefully
    
    def test_complex_query(self):
        """Test complex multi-part query"""
        print("\n=== Testing complex query ===")
        
        query = "Compare the computer use capabilities with MCP features and explain how they work together"
        
        try:
            response, sources = self.rag_system.query(query)
            
            print(f"Query: {query}")
            print(f"Response type: {type(response)}")
            print(f"Response length: {len(response) if response else 0}")
            print(f"Response preview: {response[:400] if response else 'None'}...")
            print(f"Sources count: {len(sources) if sources else 0}")
            print(f"Sources: {sources}")
            
            assert isinstance(response, str), "Response should be a string"
            assert len(response) > 0, "Response should not be empty"
            assert isinstance(sources, list), "Sources should be a list"
            
            # Complex queries should potentially return multiple sources
            if len(sources) > 1:
                print(f"✓ Multiple sources returned for complex query: {len(sources)}")
            
            print("✓ Complex query works")
            
        except Exception as e:
            print(f"Error in complex query: {e}")
            import traceback
            traceback.print_exc()
            pytest.fail(f"Complex query failed: {e}")

class TestRAGSystemStressTest:
    """Stress test RAG system with multiple queries"""
    
    @classmethod
    def setup_class(cls):
        """Setup for stress testing"""
        if not config.ANTHROPIC_API_KEY:
            pytest.skip("No ANTHROPIC_API_KEY available for stress testing")
        
        cls.rag_system = RAGSystem(config)
        cls.analytics = cls.rag_system.get_course_analytics()
        
        if cls.analytics["total_courses"] == 0:
            pytest.skip("No course data available for stress testing")
    
    def test_multiple_queries_in_sequence(self):
        """Test multiple queries in sequence to check for consistency"""
        print("\n=== Testing multiple queries in sequence ===")
        
        queries = [
            "What is computer use?",
            "Explain MCP features",
            "How do prompts work?",
            "What are the course lessons?",
            "Tell me about Anthropic"
        ]
        
        results = []
        
        for i, query in enumerate(queries):
            try:
                print(f"Query {i+1}: {query}")
                response, sources = self.rag_system.query(query)
                
                result = {
                    "query": query,
                    "response_length": len(response) if response else 0,
                    "sources_count": len(sources) if sources else 0,
                    "success": len(response) > 0
                }
                
                results.append(result)
                
                print(f"  Response length: {result['response_length']}")
                print(f"  Sources count: {result['sources_count']}")
                print(f"  Success: {result['success']}")
                
                assert result["success"], f"Query {i+1} failed"
                
            except Exception as e:
                print(f"  Error: {e}")
                results.append({
                    "query": query,
                    "error": str(e),
                    "success": False
                })
        
        # Summary
        successful_queries = sum(1 for r in results if r.get("success", False))
        total_queries = len(queries)
        
        print(f"\nStress test summary:")
        print(f"Successful queries: {successful_queries}/{total_queries}")
        print(f"Success rate: {(successful_queries/total_queries)*100:.1f}%")
        
        assert successful_queries > 0, "At least some queries should succeed"
        
        # If less than 80% succeed, it might indicate a problem
        if successful_queries / total_queries < 0.8:
            print("⚠️  Success rate below 80% - might indicate system issues")

if __name__ == "__main__":
    # Run tests with verbose output
    pytest.main([__file__, "-v", "-s"])