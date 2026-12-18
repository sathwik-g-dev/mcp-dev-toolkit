"""
Tests for Document Tools
"""

import pytest
import sys
import tempfile
import os
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.doc_tools import (
    search_docs,
    read_doc,
    is_safe_path,
    DOCS_DIR,
)


class TestDocumentTools:
    """Test cases for document tools."""
    
    def setup_method(self):
        """Create test docs directory and files."""
        # Use a temporary directory for tests
        self.temp_dir = tempfile.mkdtemp()
        self.original_docs_dir = DOCS_DIR
        
        # Monkey patch DOCS_DIR for tests
        import tools.doc_tools as doc_tools_module
        doc_tools_module.DOCS_DIR = Path(self.temp_dir)
        
        # Create test files
        self._create_test_files()
    
    def teardown_method(self):
        """Restore original DOCS_DIR and cleanup."""
        import tools.doc_tools as doc_tools_module
        doc_tools_module.DOCS_DIR = self.original_docs_dir
        
        # Cleanup temp files
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def _create_test_files(self):
        """Create test markdown and text files."""
        docs_path = Path(self.temp_dir)
        
        # Create a simple markdown file
        (docs_path / "readme.md").write_text("""# Project Readme

This is a sample project for testing.

## Features

- Feature 1: Search functionality
- Feature 2: Read functionality
- Feature 3: Path traversal protection

## Installation

Run `pip install -r requirements.txt` to install dependencies.
""")
        
        # Create another markdown file
        (docs_path / "guide.md").write_text("""# User Guide

Welcome to the user guide.

## Getting Started

First, install the package. Then configure your settings.

## Configuration

Edit the config.yaml file to customize behavior.

## Troubleshooting

If you encounter issues, check the logs.
""")
        
        # Create a text file
        (docs_path / "notes.txt").write_text("""Quick Notes

- TODO: Add more tests
- TODO: Improve documentation
- BUG: Fix path traversal edge case
- NOTE: Remember to update README
""")
        
        # Create a subdirectory with a file
        subdir = docs_path / "subdir"
        subdir.mkdir()
        (subdir / "nested.md").write_text("""# Nested Document

This is a nested markdown file in a subdirectory.

It contains information about nested structures.
""")
        
        # Create a file with different extension (should be ignored)
        (docs_path / "ignored.py").write_text("print('hello')")
    
    def test_search_docs_happy_path(self):
        """Test search_docs finds keyword in files."""
        result = search_docs("functionality")
        assert "results" in result
        assert result["total_files_matched"] >= 1
        # Should find in readme.md
        filenames = [r["filename"] for r in result["results"]]
        assert "readme.md" in filenames
    
    def test_search_docs_case_insensitive(self):
        """Test search is case insensitive."""
        result = search_docs("FEATURE")
        assert result["total_files_matched"] >= 1
        result2 = search_docs("feature")
        assert result2["total_files_matched"] >= 1
    
    def test_search_docs_returns_snippets(self):
        """Test search returns line snippets with context."""
        result = search_docs("Search")
        assert result["total_files_matched"] >= 1
        for file_result in result["results"]:
            for match in file_result["matches"]:
                assert "line_number" in match
                assert "snippet" in match
                assert "Search" in match["snippet"] or "search" in match["snippet"].lower()
    
    def test_search_docs_no_matches(self):
        """Test search with no matches returns empty results."""
        result = search_docs("nonexistentkeywordxyz")
        assert result["total_files_matched"] == 0
        assert result["results"] == []
    
    def test_search_docs_empty_keyword(self):
        """Test search with empty keyword returns error."""
        result = search_docs("")
        assert "error" in result
        assert "empty" in result["error"].lower()
        
        result = search_docs("   ")
        assert "error" in result
    
    def test_search_docs_subdirectory(self):
        """Test search finds files in subdirectories."""
        result = search_docs("nested")
        assert result["total_files_matched"] >= 1
        filenames = [r["filename"] for r in result["results"]]
        assert "subdir/nested.md" in filenames
    
    def test_search_docs_ignores_non_allowed_extensions(self):
        """Test search ignores .py files."""
        result = search_docs("print")
        # Should not find in ignored.py
        filenames = [r["filename"] for r in result["results"]]
        assert "ignored.py" not in filenames
    
    def test_read_doc_happy_path(self):
        """Test reading an existing file."""
        result = read_doc("readme.md")
        assert "content" in result
        assert "Project Readme" in result["content"]
        assert result["filename"] == "readme.md"
        assert "size_bytes" in result
    
    def test_read_doc_subdirectory(self):
        """Test reading a file in subdirectory."""
        result = read_doc("subdir/nested.md")
        assert "content" in result
        assert "Nested Document" in result["content"]
    
    def test_read_doc_nonexistent(self):
        """Test reading non-existent file returns error."""
        result = read_doc("nonexistent.md")
        assert "error" in result
        assert "not found" in result["error"].lower()
    
    def test_read_doc_empty_filename(self):
        """Test reading with empty filename returns error."""
        result = read_doc("")
        assert "error" in result
        assert "empty" in result["error"].lower()
    
    def test_read_doc_path_traversal_blocked(self):
        """Test path traversal with ../ is blocked."""
        result = read_doc("../server.py")
        assert "error" in result
        assert "traversal" in result["error"].lower() or "denied" in result["error"].lower()
    
    def test_read_doc_absolute_path_blocked(self):
        """Test absolute path outside docs is blocked."""
        # Try to read a file using absolute path
        result = read_doc("/etc/passwd")
        assert "error" in result
        assert "traversal" in result["error"].lower() or "denied" in result["error"].lower()
    
    def test_read_doc_disallowed_extension(self):
        """Test reading file with disallowed extension is blocked."""
        # Create a test file with disallowed extension
        test_file = Path(self.temp_dir) / "test.exe"
        test_file.write_text("binary")
        
        result = read_doc("test.exe")
        assert "error" in result
        assert "not allowed" in result["error"].lower() or "type" in result["error"].lower()
    
    def test_is_safe_path_within_docs(self):
        """Test is_safe_path allows paths within docs."""
        import tools.doc_tools as doc_tools_module
        test_path = Path(self.temp_dir) / "readme.md"
        assert doc_tools_module.is_safe_path(test_path) is True
    
    def test_is_safe_path_outside_docs(self):
        """Test is_safe_path blocks paths outside docs."""
        import tools.doc_tools as doc_tools_module
        test_path = Path("/etc/passwd")
        assert doc_tools_module.is_safe_path(test_path) is False
    
    def test_is_safe_path_traversal(self):
        """Test is_safe_path blocks directory traversal."""
        import tools.doc_tools as doc_tools_module
        test_path = Path(self.temp_dir) / ".." / "server.py"
        assert doc_tools_module.is_safe_path(test_path) is False


if __name__ == "__main__":
    pytest.main([__file__, "-v"])