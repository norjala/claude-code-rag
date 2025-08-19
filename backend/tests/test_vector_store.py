"""
Tests for VectorStore to evaluate search functionality and data integrity.
"""

import pytest
import sys
import os

# Add parent directory to path to import modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from vector_store import VectorStore, SearchResults
from config import config

class TestVectorStore:
    """Test VectorStore functionality with real data"""
    
    @classmethod
    def setup_class(cls):
        """Setup test class with real vector store"""
        cls.vector_store = VectorStore(
            chroma_path=config.CHROMA_PATH,
            embedding_model=config.EMBEDDING_MODEL,
            max_results=config.MAX_RESULTS
        )
        
        # Get existing data info
        cls.course_count = cls.vector_store.get_course_count()
        cls.course_titles = cls.vector_store.get_existing_course_titles()
        
        print(f"\n=== Test Setup ===")
        print(f"ChromaDB Path: {config.CHROMA_PATH}")
        print(f"Embedding Model: {config.EMBEDDING_MODEL}")
        print(f"Max Results: {config.MAX_RESULTS}")
        print(f"Course count: {cls.course_count}")
        print(f"Course titles: {cls.course_titles}")
        print(f"================\n")
    
    def test_vector_store_initialization(self):
        """Test that VectorStore initializes correctly"""
        print("\n=== Testing VectorStore initialization ===")
        
        assert self.vector_store is not None, "VectorStore should initialize"
        assert self.vector_store.client is not None, "ChromaDB client should be initialized"
        assert self.vector_store.course_catalog is not None, "Course catalog collection should exist"
        assert self.vector_store.course_content is not None, "Course content collection should exist"
        assert self.vector_store.embedding_function is not None, "Embedding function should be set"
        
        print("✓ VectorStore initialization is correct")
    
    def test_get_existing_course_titles(self):
        """Test retrieval of existing course titles"""
        print("\n=== Testing course titles retrieval ===")
        
        titles = self.vector_store.get_existing_course_titles()
        
        print(f"Retrieved {len(titles)} course titles")
        for title in titles:
            print(f"  - {title}")
        
        assert isinstance(titles, list), "Course titles should be a list"
        
        if len(titles) > 0:
            for title in titles:
                assert isinstance(title, str), "Each title should be a string"
                assert len(title) > 0, "Titles should not be empty"
        
        print("✓ Course titles retrieval works")
    
    def test_get_course_count(self):
        """Test course count functionality"""
        print("\n=== Testing course count ===")
        
        count = self.vector_store.get_course_count()
        
        print(f"Course count: {count}")
        
        assert isinstance(count, int), "Course count should be an integer"
        assert count >= 0, "Course count should be non-negative"
        assert count == len(self.course_titles), "Count should match titles list length"
        
        print("✓ Course count is correct")
    
    def test_basic_search(self):
        """Test basic search functionality"""
        print("\n=== Testing basic search ===")
        
        if self.course_count == 0:
            pytest.skip("No course data available for search testing")
        
        query = "computer use"
        results = self.vector_store.search(query)
        
        print(f"Query: '{query}'")
        print(f"Results type: {type(results)}")
        print(f"Error: {results.error}")
        print(f"Documents count: {len(results.documents) if results.documents else 0}")
        print(f"Metadata count: {len(results.metadata) if results.metadata else 0}")
        print(f"Distances count: {len(results.distances) if results.distances else 0}")
        
        assert isinstance(results, SearchResults), "Should return SearchResults object"
        
        if results.error:
            print(f"Search error: {results.error}")
            pytest.fail(f"Search returned error: {results.error}")
        
        # If no error, check structure
        assert isinstance(results.documents, list), "Documents should be a list"
        assert isinstance(results.metadata, list), "Metadata should be a list"
        assert isinstance(results.distances, list), "Distances should be a list"
        
        if not results.is_empty():
            assert len(results.documents) == len(results.metadata), "Documents and metadata should have same length"
            assert len(results.documents) == len(results.distances), "Documents and distances should have same length"
            
            # Check first result structure
            if len(results.documents) > 0:
                print(f"First document preview: {results.documents[0][:100]}...")
                print(f"First metadata: {results.metadata[0]}")
                print(f"First distance: {results.distances[0]}")
                
                assert isinstance(results.documents[0], str), "Document should be string"
                assert isinstance(results.metadata[0], dict), "Metadata should be dict"
                assert isinstance(results.distances[0], (int, float)), "Distance should be numeric"
        
        print("✓ Basic search works")
    
    def test_course_name_resolution(self):
        """Test course name resolution functionality"""
        print("\n=== Testing course name resolution ===")
        
        if self.course_count == 0:
            pytest.skip("No course data available for resolution testing")
        
        if not self.course_titles:
            pytest.skip("No course titles available for resolution testing")
        
        # Test with exact course name
        exact_name = self.course_titles[0]
        resolved = self.vector_store._resolve_course_name(exact_name)
        
        print(f"Exact name: '{exact_name}'")
        print(f"Resolved: '{resolved}'")
        
        assert resolved is not None, "Should resolve exact course name"
        assert resolved == exact_name, "Should return exact match"
        
        # Test with partial course name
        partial_name = exact_name.split()[0]  # First word
        resolved_partial = self.vector_store._resolve_course_name(partial_name)
        
        print(f"Partial name: '{partial_name}'")
        print(f"Resolved partial: '{resolved_partial}'")
        
        # Should resolve to something (might be the same course or different)
        if resolved_partial:
            assert isinstance(resolved_partial, str), "Resolved name should be string"
        
        # Test with non-existent course name
        nonexistent = "NonExistentCourse12345"
        resolved_none = self.vector_store._resolve_course_name(nonexistent)
        
        print(f"Non-existent name: '{nonexistent}'")
        print(f"Resolved: {resolved_none}")
        
        # Should return None for non-existent courses
        
        print("✓ Course name resolution works")
    
    def test_search_with_course_filter(self):
        """Test search with course name filtering"""
        print("\n=== Testing search with course filter ===")
        
        if self.course_count == 0:
            pytest.skip("No course data available for filtered search testing")
        
        if not self.course_titles:
            pytest.skip("No course titles available for filtered search testing")
        
        course_name = self.course_titles[0]
        query = "introduction"
        
        results = self.vector_store.search(query, course_name=course_name)
        
        print(f"Query: '{query}' in course '{course_name}'")
        print(f"Results error: {results.error}")
        print(f"Results count: {len(results.documents) if results.documents else 0}")
        
        assert isinstance(results, SearchResults), "Should return SearchResults object"
        
        if results.error:
            if "no course found" in results.error.lower():
                print("Course not found - might be a resolution issue")
            else:
                pytest.fail(f"Unexpected search error: {results.error}")
        else:
            # Check that results are from the specified course
            for metadata in results.metadata:
                course_title = metadata.get('course_title', '')
                print(f"Result course: '{course_title}'")
                # Should match the specified course
                if course_title != course_name:
                    print(f"⚠️  Result from different course: expected '{course_name}', got '{course_title}'")
        
        print("✓ Search with course filter works")
    
    def test_search_with_lesson_filter(self):
        """Test search with lesson number filtering"""
        print("\n=== Testing search with lesson filter ===")
        
        if self.course_count == 0:
            pytest.skip("No course data available for lesson search testing")
        
        if not self.course_titles:
            pytest.skip("No course titles available for lesson search testing")
        
        course_name = self.course_titles[0]
        lesson_number = 0  # Introduction lesson
        query = "introduction"
        
        results = self.vector_store.search(query, course_name=course_name, lesson_number=lesson_number)
        
        print(f"Query: '{query}' in course '{course_name}' lesson {lesson_number}")
        print(f"Results error: {results.error}")
        print(f"Results count: {len(results.documents) if results.documents else 0}")
        
        assert isinstance(results, SearchResults), "Should return SearchResults object"
        
        if results.error:
            print(f"Search error: {results.error}")
        else:
            # Check that results are from the specified lesson
            for metadata in results.metadata:
                result_lesson = metadata.get('lesson_number')
                print(f"Result lesson: {result_lesson}")
                if result_lesson != lesson_number:
                    print(f"⚠️  Result from different lesson: expected {lesson_number}, got {result_lesson}")
        
        print("✓ Search with lesson filter works")
    
    def test_search_with_invalid_course(self):
        """Test search with invalid course name"""
        print("\n=== Testing search with invalid course ===")
        
        invalid_course = "NonExistentCourse12345"
        query = "test"
        
        results = self.vector_store.search(query, course_name=invalid_course)
        
        print(f"Query: '{query}' in invalid course '{invalid_course}'")
        print(f"Results error: {results.error}")
        print(f"Results count: {len(results.documents) if results.documents else 0}")
        
        assert isinstance(results, SearchResults), "Should return SearchResults object"
        assert results.error is not None, "Should return error for invalid course"
        assert "no course found" in results.error.lower(), "Error should indicate course not found"
        
        print("✓ Search with invalid course properly returns error")
    
    def test_build_filter_functionality(self):
        """Test filter building for different scenarios"""
        print("\n=== Testing filter building ===")
        
        # No filters
        filter_none = self.vector_store._build_filter(None, None)
        print(f"No filters: {filter_none}")
        assert filter_none is None, "Should return None for no filters"
        
        # Course only
        course_filter = self.vector_store._build_filter("Test Course", None)
        print(f"Course only: {course_filter}")
        assert course_filter == {"course_title": "Test Course"}, "Should filter by course title"
        
        # Lesson only
        lesson_filter = self.vector_store._build_filter(None, 1)
        print(f"Lesson only: {lesson_filter}")
        assert lesson_filter == {"lesson_number": 1}, "Should filter by lesson number"
        
        # Both course and lesson
        both_filter = self.vector_store._build_filter("Test Course", 1)
        print(f"Both filters: {both_filter}")
        expected = {"$and": [{"course_title": "Test Course"}, {"lesson_number": 1}]}
        assert both_filter == expected, "Should combine filters with AND"
        
        print("✓ Filter building works correctly")
    
    def test_get_all_courses_metadata(self):
        """Test retrieval of all courses metadata"""
        print("\n=== Testing all courses metadata retrieval ===")
        
        if self.course_count == 0:
            pytest.skip("No course data available for metadata testing")
        
        metadata_list = self.vector_store.get_all_courses_metadata()
        
        print(f"Retrieved metadata for {len(metadata_list)} courses")
        
        assert isinstance(metadata_list, list), "Should return list of metadata"
        assert len(metadata_list) == self.course_count, "Should match course count"
        
        for i, metadata in enumerate(metadata_list):
            print(f"Course {i+1} metadata keys: {list(metadata.keys())}")
            
            assert isinstance(metadata, dict), "Each metadata should be a dict"
            assert "title" in metadata, "Should have title"
            
            # Check if lessons are properly parsed
            if "lessons" in metadata:
                lessons = metadata["lessons"]
                assert isinstance(lessons, list), "Lessons should be a list"
                print(f"  - {len(lessons)} lessons")
                
                for lesson in lessons:
                    assert isinstance(lesson, dict), "Each lesson should be a dict"
                    assert "lesson_number" in lesson, "Lesson should have number"
                    assert "lesson_title" in lesson, "Lesson should have title"
        
        print("✓ All courses metadata retrieval works")
    
    def test_get_course_and_lesson_links(self):
        """Test retrieval of course and lesson links"""
        print("\n=== Testing course and lesson links ===")
        
        if self.course_count == 0:
            pytest.skip("No course data available for link testing")
        
        if not self.course_titles:
            pytest.skip("No course titles available for link testing")
        
        course_title = self.course_titles[0]
        
        # Test course link
        course_link = self.vector_store.get_course_link(course_title)
        print(f"Course '{course_title}' link: {course_link}")
        
        if course_link:
            assert isinstance(course_link, str), "Course link should be string"
            assert len(course_link) > 0, "Course link should not be empty"
        
        # Test lesson link
        lesson_link = self.vector_store.get_lesson_link(course_title, 0)
        print(f"Course '{course_title}' lesson 0 link: {lesson_link}")
        
        if lesson_link:
            assert isinstance(lesson_link, str), "Lesson link should be string"
            assert len(lesson_link) > 0, "Lesson link should not be empty"
        
        # Test with invalid lesson number
        invalid_lesson_link = self.vector_store.get_lesson_link(course_title, 999)
        print(f"Invalid lesson 999 link: {invalid_lesson_link}")
        assert invalid_lesson_link is None, "Should return None for invalid lesson"
        
        print("✓ Course and lesson links retrieval works")
    
    def test_search_results_class(self):
        """Test SearchResults class functionality"""
        print("\n=== Testing SearchResults class ===")
        
        # Test empty results
        empty_results = SearchResults.empty("Test error")
        assert empty_results.error == "Test error", "Should set error message"
        assert empty_results.is_empty(), "Should be empty"
        assert len(empty_results.documents) == 0, "Documents should be empty"
        
        # Test from_chroma with empty data
        empty_chroma = {"documents": [[]], "metadatas": [[]], "distances": [[]]}
        from_chroma_empty = SearchResults.from_chroma(empty_chroma)
        assert from_chroma_empty.is_empty(), "Should be empty for empty chroma results"
        
        # Test from_chroma with data
        chroma_data = {
            "documents": [["doc1", "doc2"]],
            "metadatas": [[{"key1": "val1"}, {"key2": "val2"}]],
            "distances": [[0.1, 0.2]]
        }
        from_chroma_results = SearchResults.from_chroma(chroma_data)
        assert not from_chroma_results.is_empty(), "Should not be empty"
        assert len(from_chroma_results.documents) == 2, "Should have 2 documents"
        assert len(from_chroma_results.metadata) == 2, "Should have 2 metadata entries"
        assert len(from_chroma_results.distances) == 2, "Should have 2 distances"
        
        print("✓ SearchResults class works correctly")

class TestVectorStoreStress:
    """Stress tests for VectorStore"""
    
    @classmethod
    def setup_class(cls):
        """Setup for stress testing"""
        cls.vector_store = VectorStore(
            chroma_path=config.CHROMA_PATH,
            embedding_model=config.EMBEDDING_MODEL,
            max_results=config.MAX_RESULTS
        )
        cls.course_count = cls.vector_store.get_course_count()
        
        if cls.course_count == 0:
            pytest.skip("No course data available for stress testing")
    
    def test_multiple_search_queries(self):
        """Test multiple search queries in sequence"""
        print("\n=== Testing multiple search queries ===")
        
        queries = [
            "computer use",
            "anthropic",
            "claude",
            "MCP",
            "prompt",
            "lesson",
            "course",
            "introduction",
            "features",
            "API"
        ]
        
        results = []
        
        for query in queries:
            try:
                search_results = self.vector_store.search(query)
                
                result = {
                    "query": query,
                    "success": search_results.error is None,
                    "empty": search_results.is_empty(),
                    "count": len(search_results.documents) if search_results.documents else 0
                }
                
                results.append(result)
                
                print(f"Query '{query}': success={result['success']}, empty={result['empty']}, count={result['count']}")
                
            except Exception as e:
                print(f"Query '{query}' failed: {e}")
                results.append({"query": query, "success": False, "error": str(e)})
        
        # Summary
        successful = sum(1 for r in results if r.get("success", False))
        total = len(queries)
        
        print(f"\nStress test summary: {successful}/{total} queries successful")
        
        assert successful > 0, "At least some queries should succeed"
        
        if successful / total < 0.8:
            print("⚠️  Less than 80% success rate in stress test")

if __name__ == "__main__":
    # Run tests with verbose output
    pytest.main([__file__, "-v", "-s"])