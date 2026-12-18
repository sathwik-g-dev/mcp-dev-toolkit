"""
Tests for Database Tools
"""

import pytest
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.db_tools import (
    list_tables,
    describe_table,
    run_readonly_query,
    is_readonly_query,
    init_database,
)


class TestDatabaseTools:
    """Test cases for database tools."""
    
    def setup_method(self):
        """Initialize database before each test."""
        init_database()
    
    def test_list_tables(self):
        """Test listing tables returns expected tables."""
        result = list_tables()
        assert "tables" in result
        assert "students" in result["tables"]
        assert "projects" in result["tables"]
        assert "drives" in result["tables"]
    
    def test_describe_table_students(self):
        """Test describing students table returns columns."""
        result = describe_table("students")
        assert "table" in result
        assert result["table"] == "students"
        assert "columns" in result
        column_names = [c["name"] for c in result["columns"]]
        assert "id" in column_names
        assert "name" in column_names
        assert "email" in column_names
        assert "major" in column_names
        assert "gpa" in column_names
    
    def test_describe_table_nonexistent(self):
        """Test describing non-existent table returns error."""
        result = describe_table("nonexistent")
        assert "error" in result
        assert "not found" in result["error"].lower()
    
    def test_run_readonly_query_select(self):
        """Test SELECT query works."""
        result = run_readonly_query("SELECT * FROM students LIMIT 2")
        assert "rows" in result
        assert "columns" in result
        assert result["row_count"] == 2
        assert len(result["rows"]) == 2
    
    def test_run_readonly_query_with_where(self):
        """Test SELECT with WHERE clause."""
        result = run_readonly_query("SELECT name, major FROM students WHERE major = 'Computer Science'")
        assert "rows" in result
        assert result["row_count"] >= 1
        for row in result["rows"]:
            assert row["major"] == "Computer Science"
    
    def test_run_readonly_query_join(self):
        """Test SELECT with JOIN."""
        result = run_readonly_query("""
            SELECT s.name, p.title 
            FROM students s 
            JOIN projects p ON s.id = p.student_id 
            LIMIT 3
        """)
        assert "rows" in result
        assert result["row_count"] == 3
    
    def test_run_readonly_query_blocked_insert(self):
        """Test INSERT is blocked."""
        result = run_readonly_query("INSERT INTO students (name, email) VALUES ('Test', 'test@test.com')")
        assert "error" in result
        assert "rejected" in result["error"].lower()
    
    def test_run_readonly_query_blocked_update(self):
        """Test UPDATE is blocked."""
        result = run_readonly_query("UPDATE students SET name = 'Hacked' WHERE id = 1")
        assert "error" in result
        assert "rejected" in result["error"].lower()
    
    def test_run_readonly_query_blocked_delete(self):
        """Test DELETE is blocked."""
        result = run_readonly_query("DELETE FROM students WHERE id = 1")
        assert "error" in result
        assert "rejected" in result["error"].lower()
    
    def test_run_readonly_query_blocked_drop(self):
        """Test DROP is blocked."""
        result = run_readonly_query("DROP TABLE students")
        assert "error" in result
        assert "rejected" in result["error"].lower()
    
    def test_run_readonly_query_blocked_alter(self):
        """Test ALTER is blocked."""
        result = run_readonly_query("ALTER TABLE students ADD COLUMN test_col TEXT")
        assert "error" in result
        assert "rejected" in result["error"].lower()
    
    def test_run_readonly_query_blocked_pragma(self):
        """Test PRAGMA is blocked."""
        result = run_readonly_query("PRAGMA table_info(students)")
        assert "error" in result
        assert "rejected" in result["error"].lower()
    
    def test_run_readonly_query_blocked_create(self):
        """Test CREATE is blocked."""
        result = run_readonly_query("CREATE TABLE test (id INTEGER)")
        assert "error" in result
        assert "rejected" in result["error"].lower()
    
    def test_run_readonly_query_invalid_sql(self):
        """Test invalid SQL returns error."""
        result = run_readonly_query("SELECT * FROM nonexistent_table")
        assert "error" in result
        assert "SQL error" in result["error"]
    
    def test_is_readonly_query_select(self):
        """Test is_readonly_query allows SELECT."""
        assert is_readonly_query("SELECT * FROM students") is True
        assert is_readonly_query("select * from students") is True
        assert is_readonly_query("  SELECT  *  FROM  students  ") is True
    
    def test_is_readonly_query_with_cte(self):
        """Test is_readonly_query allows WITH (CTE)."""
        assert is_readonly_query("WITH cte AS (SELECT * FROM students) SELECT * FROM cte") is True
    
    def test_is_readonly_query_blocked_keywords(self):
        """Test is_readonly_query blocks write keywords."""
        assert is_readonly_query("INSERT INTO students VALUES (1, 'test')") is False
        assert is_readonly_query("UPDATE students SET name='x'") is False
        assert is_readonly_query("DELETE FROM students") is False
        assert is_readonly_query("DROP TABLE students") is False
        assert is_readonly_query("ALTER TABLE students ADD COLUMN x INT") is False
        assert is_readonly_query("PRAGMA table_info(students)") is False
        assert is_readonly_query("CREATE TABLE x (id INT)") is False
        assert is_readonly_query("TRUNCATE TABLE students") is False
        assert is_readonly_query("REPLACE INTO students VALUES (1, 'test')") is False
    
    def test_is_readonly_query_not_starting_with_select(self):
        """Test queries not starting with SELECT/WITH are blocked."""
        assert is_readonly_query("EXPLAIN SELECT * FROM students") is False
        assert is_readonly_query("SHOW TABLES") is False
        assert is_readonly_query("") is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])