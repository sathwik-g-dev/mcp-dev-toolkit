"""
Document Tools for MCP Dev Toolkit

Provides safe local file/document operations scoped to a docs/ folder.
Includes path traversal protection.
"""

import os
from pathlib import Path
from typing import Any


DOCS_DIR = Path(__file__).parent.parent / "docs"
ALLOWED_EXTENSIONS = {'.md', '.txt', '.markdown'}


def ensure_docs_dir() -> None:
    """Ensure the docs directory exists."""
    DOCS_DIR.mkdir(parents=True, exist_ok=True)


def is_safe_path(filepath: Path) -> bool:
    """
    Check if a path is safe (within docs/ directory, no traversal).
    Blocks .. and absolute paths outside docs/.
    """
    try:
        # Resolve both paths
        resolved_docs = DOCS_DIR.resolve()
        resolved_file = filepath.resolve()
        
        # Check if the resolved file is within the docs directory
        return resolved_file.is_relative_to(resolved_docs)
    except (ValueError, OSError):
        return False


def search_docs(keyword: str) -> dict[str, Any]:
    """
    Search .md and .txt files in docs/ for a keyword.
    Returns matching filenames with line snippets.
    """
    ensure_docs_dir()
    
    if not keyword or not keyword.strip():
        return {"error": "Keyword cannot be empty"}
    
    keyword_lower = keyword.lower()
    results = []
    
    for filepath in DOCS_DIR.rglob('*'):
        if filepath.is_file() and filepath.suffix.lower() in ALLOWED_EXTENSIONS:
            try:
                content = filepath.read_text(encoding='utf-8')
                lines = content.split('\n')
                
                matches = []
                for i, line in enumerate(lines, 1):
                    if keyword_lower in line.lower():
                        # Get context: 1 line before and after
                        start = max(0, i - 2)
                        end = min(len(lines), i + 1)
                        snippet = '\n'.join(lines[start:end])
                        matches.append({
                            "line_number": i,
                            "snippet": snippet.strip()
                        })
                
                if matches:
                    results.append({
                        "filename": filepath.relative_to(DOCS_DIR).as_posix(),
                        "matches": matches[:10]  # Limit to 10 matches per file
                    })
            except (UnicodeDecodeError, OSError):
                # Skip binary or unreadable files
                continue
    
    return {
        "keyword": keyword,
        "total_files_matched": len(results),
        "results": results
    }


def read_doc(filename: str) -> dict[str, Any]:
    """
    Read a file from docs/ with strict path-traversal protection.
    Blocks .. or absolute paths outside docs/.
    """
    ensure_docs_dir()
    
    if not filename or not filename.strip():
        return {"error": "Filename cannot be empty"}
    
    # Construct the target path
    target_path = (DOCS_DIR / filename).resolve()
    
    # Check path safety
    if not is_safe_path(target_path):
        return {
            "error": f"Access denied: Path traversal detected or file outside docs/ directory"
        }
    
    # Check if file exists
    if not target_path.exists() or not target_path.is_file():
        return {"error": f"File '{filename}' not found in docs/"}
    
    # Check extension
    if target_path.suffix.lower() not in ALLOWED_EXTENSIONS:
        return {"error": f"File type not allowed. Only {', '.join(ALLOWED_EXTENSIONS)} files can be read."}
    
    try:
        content = target_path.read_text(encoding='utf-8')
        return {
            "filename": filename,
            "content": content,
            "size_bytes": len(content.encode('utf-8'))
        }
    except UnicodeDecodeError:
        return {"error": "File is not valid UTF-8 text"}
    except OSError as e:
        return {"error": f"Error reading file: {str(e)}"}


def register_doc_tools(mcp) -> None:
    """Register document tools with the FastMCP server."""
    
    @mcp.tool()
    def search_docs_tool(keyword: str) -> dict[str, Any]:
        """Search .md and .txt files in docs/ for a keyword."""
        return search_docs(keyword)
    
    @mcp.tool()
    def read_doc_tool(filename: str) -> dict[str, Any]:
        """Read a file from docs/ with path traversal protection."""
        return read_doc(filename)