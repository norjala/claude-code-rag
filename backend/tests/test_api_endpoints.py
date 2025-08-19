"""
API endpoint tests for the FastAPI application.
Tests all REST endpoints for proper request/response handling.
"""

import pytest
import json
from unittest.mock import patch, Mock


@pytest.mark.api
class TestAPIEndpoints:
    """Test FastAPI endpoints for proper HTTP handling"""
    
    def test_root_endpoint(self, api_client):
        """Test the root endpoint returns basic info"""
        response = api_client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert isinstance(data["message"], str)
    
    def test_query_endpoint_basic(self, api_client, mock_anthropic_client):
        """Test basic query endpoint functionality"""
        with patch('anthropic.Anthropic', return_value=mock_anthropic_client):
            request_data = {
                "query": "What is testing?"
            }
            
            response = api_client.post("/api/query", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            
            # Validate response structure
            assert "answer" in data
            assert "sources" in data  
            assert "session_id" in data
            assert isinstance(data["answer"], str)
            assert isinstance(data["sources"], list)
            assert isinstance(data["session_id"], str)
            assert len(data["answer"]) > 0
    
    def test_query_endpoint_with_session_id(self, api_client, mock_anthropic_client):
        """Test query endpoint with existing session ID"""
        with patch('anthropic.Anthropic', return_value=mock_anthropic_client):
            request_data = {
                "query": "What is unit testing?",
                "session_id": "test-session-123"
            }
            
            response = api_client.post("/api/query", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["session_id"] == "test-session-123"
    
    def test_query_endpoint_empty_query(self, api_client, mock_anthropic_client):
        """Test query endpoint with empty query"""
        with patch('anthropic.Anthropic', return_value=mock_anthropic_client):
            request_data = {
                "query": ""
            }
            
            response = api_client.post("/api/query", json=request_data)
            
            # Should still return 200 but with appropriate response
            assert response.status_code == 200
            data = response.json()
            assert "answer" in data
            assert "sources" in data
            assert "session_id" in data
    
    def test_query_endpoint_missing_query(self, api_client):
        """Test query endpoint with missing query field"""
        request_data = {
            "session_id": "test-session"
        }
        
        response = api_client.post("/api/query", json=request_data)
        
        # Should return 422 for validation error
        assert response.status_code == 422
    
    def test_query_endpoint_invalid_json(self, api_client):
        """Test query endpoint with invalid JSON"""
        response = api_client.post(
            "/api/query", 
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        
        assert response.status_code == 422
    
    def test_query_endpoint_wrong_method(self, api_client):
        """Test query endpoint with wrong HTTP method"""
        response = api_client.get("/api/query")
        
        assert response.status_code == 405  # Method Not Allowed
    
    def test_courses_endpoint_basic(self, api_client):
        """Test courses endpoint returns analytics"""
        response = api_client.get("/api/courses")
        
        assert response.status_code == 200
        data = response.json()
        
        # Validate response structure
        assert "total_courses" in data
        assert "course_titles" in data
        assert isinstance(data["total_courses"], int)
        assert isinstance(data["course_titles"], list)
        assert data["total_courses"] >= 0
    
    def test_courses_endpoint_wrong_method(self, api_client):
        """Test courses endpoint with wrong HTTP method"""
        response = api_client.post("/api/courses")
        
        assert response.status_code == 405  # Method Not Allowed
    
    def test_courses_endpoint_with_data(self, api_client, test_rag_system):
        """Test courses endpoint with actual course data"""
        # Load some test data if possible
        response = api_client.get("/api/courses")
        
        assert response.status_code == 200
        data = response.json()
        
        # Should have structure even if no courses loaded
        assert "total_courses" in data
        assert "course_titles" in data
    
    def test_nonexistent_endpoint(self, api_client):
        """Test request to non-existent endpoint"""
        response = api_client.get("/api/nonexistent")
        
        assert response.status_code == 404
    
    def test_query_endpoint_server_error(self, api_client):
        """Test query endpoint when server error occurs"""
        with patch('rag_system.RAGSystem.query', side_effect=Exception("Test error")):
            request_data = {
                "query": "What is testing?"
            }
            
            response = api_client.post("/api/query", json=request_data)
            
            assert response.status_code == 500
            data = response.json()
            assert "detail" in data
            assert "Test error" in data["detail"]
    
    def test_courses_endpoint_server_error(self, api_client):
        """Test courses endpoint when server error occurs"""
        with patch('rag_system.RAGSystem.get_course_analytics', side_effect=Exception("Analytics error")):
            response = api_client.get("/api/courses")
            
            assert response.status_code == 500
            data = response.json()
            assert "detail" in data
            assert "Analytics error" in data["detail"]


@pytest.mark.api
class TestAPIRequestValidation:
    """Test API request validation and edge cases"""
    
    def test_query_endpoint_extra_fields(self, api_client, mock_anthropic_client):
        """Test query endpoint ignores extra fields"""
        with patch('anthropic.Anthropic', return_value=mock_anthropic_client):
            request_data = {
                "query": "What is testing?",
                "session_id": "test-session",
                "extra_field": "should be ignored",
                "another_field": 123
            }
            
            response = api_client.post("/api/query", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert data["session_id"] == "test-session"
    
    def test_query_endpoint_type_validation(self, api_client):
        """Test query endpoint validates field types"""
        request_data = {
            "query": 123,  # Should be string
            "session_id": ["not", "a", "string"]  # Should be string
        }
        
        response = api_client.post("/api/query", json=request_data)
        
        assert response.status_code == 422
    
    def test_query_endpoint_unicode_support(self, api_client, mock_anthropic_client):
        """Test query endpoint supports Unicode characters"""
        with patch('anthropic.Anthropic', return_value=mock_anthropic_client):
            request_data = {
                "query": "What is 测试? How about émoji 🧪?"
            }
            
            response = api_client.post("/api/query", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data["answer"], str)
    
    def test_query_endpoint_very_long_query(self, api_client, mock_anthropic_client):
        """Test query endpoint with very long query"""
        with patch('anthropic.Anthropic', return_value=mock_anthropic_client):
            long_query = "What is testing? " * 1000  # Very long query
            request_data = {
                "query": long_query
            }
            
            response = api_client.post("/api/query", json=request_data)
            
            # Should handle long queries gracefully
            assert response.status_code == 200
            data = response.json()
            assert isinstance(data["answer"], str)


@pytest.mark.api
class TestAPIResponseFormat:
    """Test API response format consistency"""
    
    def test_query_response_schema(self, api_client, mock_anthropic_client):
        """Test query response matches expected schema"""
        with patch('anthropic.Anthropic', return_value=mock_anthropic_client):
            request_data = {"query": "What is testing?"}
            
            response = api_client.post("/api/query", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            
            # Check required fields
            required_fields = ["answer", "sources", "session_id"]
            for field in required_fields:
                assert field in data, f"Missing required field: {field}"
            
            # Check field types
            assert isinstance(data["answer"], str)
            assert isinstance(data["sources"], list)
            assert isinstance(data["session_id"], str)
            
            # Check field constraints
            assert len(data["session_id"]) > 0
    
    def test_courses_response_schema(self, api_client):
        """Test courses response matches expected schema"""
        response = api_client.get("/api/courses")
        
        assert response.status_code == 200
        data = response.json()
        
        # Check required fields
        required_fields = ["total_courses", "course_titles"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"
        
        # Check field types
        assert isinstance(data["total_courses"], int)
        assert isinstance(data["course_titles"], list)
        
        # Check field constraints
        assert data["total_courses"] >= 0
        assert len(data["course_titles"]) == data["total_courses"]
    
    def test_error_response_format(self, api_client):
        """Test error responses follow FastAPI format"""
        # Invalid request to trigger error
        response = api_client.post("/api/query", json={})
        
        assert response.status_code == 422
        data = response.json()
        
        # FastAPI validation error format
        assert "detail" in data
        assert isinstance(data["detail"], list)
    
    def test_server_error_response_format(self, api_client):
        """Test server error responses follow expected format"""
        with patch('rag_system.RAGSystem.query', side_effect=Exception("Test error")):
            request_data = {"query": "test"}
            
            response = api_client.post("/api/query", json=request_data)
            
            assert response.status_code == 500
            data = response.json()
            
            # Server error format
            assert "detail" in data
            assert isinstance(data["detail"], str)
            assert "Test error" in data["detail"]


@pytest.mark.api
@pytest.mark.slow
class TestAPIPerformance:
    """Test API performance and concurrent requests"""
    
    def test_multiple_concurrent_queries(self, api_client, mock_anthropic_client):
        """Test multiple concurrent queries don't interfere"""
        import concurrent.futures
        import threading
        
        with patch('anthropic.Anthropic', return_value=mock_anthropic_client):
            def make_query(query_num):
                request_data = {"query": f"What is test {query_num}?"}
                response = api_client.post("/api/query", json=request_data)
                return response.status_code, response.json()
            
            # Test concurrent requests
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                futures = [executor.submit(make_query, i) for i in range(5)]
                results = [future.result() for future in futures]
            
            # All requests should succeed
            for status_code, data in results:
                assert status_code == 200
                assert "answer" in data
                assert "session_id" in data
            
            # Session IDs should be unique
            session_ids = [data["session_id"] for _, data in results]
            assert len(set(session_ids)) == len(session_ids)
    
    def test_query_endpoint_timeout_handling(self, api_client):
        """Test query endpoint handles slow operations"""
        import time
        
        def slow_query(*args, **kwargs):
            time.sleep(0.1)  # Simulate slow operation
            return "Slow response", ["source1"]
        
        with patch('rag_system.RAGSystem.query', side_effect=slow_query):
            request_data = {"query": "Slow query"}
            
            start_time = time.time()
            response = api_client.post("/api/query", json=request_data)
            end_time = time.time()
            
            assert response.status_code == 200
            assert end_time - start_time >= 0.1  # Should take at least the sleep time
    
    def test_large_response_handling(self, api_client, mock_anthropic_client):
        """Test API handles large responses"""
        # Mock a large response
        large_response = "Large response content. " * 1000
        
        # Create a properly structured mock response
        mock_response = Mock()
        mock_response.content = [Mock()]
        mock_response.content[0].text = large_response
        mock_response.content[0].type = "text"
        mock_anthropic_client.messages.create.return_value = mock_response
        
        with patch('anthropic.Anthropic', return_value=mock_anthropic_client):
            request_data = {"query": "Generate large response"}
            
            response = api_client.post("/api/query", json=request_data)
            
            assert response.status_code == 200
            data = response.json()
            # The actual response length depends on the Claude integration
            # Just verify we get a response
            assert len(data["answer"]) > 0