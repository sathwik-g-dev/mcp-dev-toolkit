"""
Database Tools for MCP Dev Toolkit

Provides SQLite database operations with read-only query enforcement.
Auto-seeds a sample database on first run.
"""

import os
import sqlite3
import re
from pathlib import Path
from typing import Any


DB_PATH = Path(__file__).parent.parent / "data" / "sample.db"
SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    major TEXT,
    gpa REAL,
    enrolled_date DATE DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    tech_stack TEXT,
    created_date DATE DEFAULT CURRENT_DATE,
    FOREIGN KEY (student_id) REFERENCES students(id)
);

CREATE TABLE IF NOT EXISTS drives (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL,
    company TEXT NOT NULL,
    role TEXT,
    package_lpa REAL,
    drive_date DATE DEFAULT CURRENT_DATE,
    status TEXT DEFAULT 'applied',
    FOREIGN KEY (student_id) REFERENCES students(id)
);
"""

SAMPLE_DATA = """
INSERT OR IGNORE INTO students (id, name, email, major, gpa, enrolled_date) VALUES
(1, 'Alice Johnson', 'alice@university.edu', 'Computer Science', 3.8, '2022-08-15'),
(2, 'Bob Smith', 'bob@university.edu', 'Data Science', 3.5, '2022-08-15'),
(3, 'Carol Davis', 'carol@university.edu', 'Computer Science', 3.9, '2023-01-10'),
(4, 'David Wilson', 'david@university.edu', 'Cybersecurity', 3.6, '2023-01-10'),
(5, 'Eva Martinez', 'eva@university.edu', 'Computer Science', 3.7, '2022-08-15');

INSERT OR IGNORE INTO projects (id, student_id, title, description, tech_stack, created_date) VALUES
(1, 1, 'E-Commerce Platform', 'Full-stack e-commerce with payment integration', 'React, Node.js, PostgreSQL', '2023-10-01'),
(2, 1, 'ML Image Classifier', 'CNN for medical image classification', 'Python, TensorFlow, OpenCV', '2024-01-15'),
(3, 2, 'Real-time Analytics Dashboard', 'Streaming data visualization', 'Vue.js, Kafka, Redis', '2023-11-20'),
(4, 3, 'Secure File Transfer', 'End-to-end encrypted file sharing', 'Go, WebRTC, AES-256', '2024-02-10'),
(5, 4, 'Network Intrusion Detection', 'ML-based anomaly detection', 'Python, Scikit-learn, Suricata', '2024-03-01'),
(6, 5, 'Collaborative Code Editor', 'Real-time collaborative editing', 'TypeScript, WebSocket, CRDT', '2024-01-20');

INSERT OR IGNORE INTO drives (id, student_id, company, role, package_lpa, drive_date, status) VALUES
(1, 1, 'Google', 'Software Engineer', 45.0, '2024-01-15', 'offered'),
(2, 1, 'Microsoft', 'SDE', 42.0, '2024-01-20', 'interviewing'),
(3, 2, 'Amazon', 'Data Engineer', 38.0, '2024-02-01', 'offered'),
(4, 3, 'Meta', 'Software Engineer', 48.0, '2024-02-10', 'rejected'),
(5, 4, 'Palo Alto Networks', 'Security Engineer', 35.0, '2024-03-01', 'interviewing'),
(6, 5, 'GitHub', 'Full Stack Developer', 40.0, '2024-03-15', 'applied');
"""

# Keywords that indicate write/modify operations (blocked)
BLOCKED_KEYWORDS = [
    r'\bINSERT\b',
    r'\bUPDATE\b',
    r'\bDELETE\b',
    r'\bDROP\b',
    r'\bALTER\b',
    r'\bCREATE\b',
    r'\bTRUNCATE\b',
    r'\bREPLACE\b',
    r'\bPRAGMA\b',
    r'\bATTACH\b',
    r'\bDETACH\b',
    r'\bVACUUM\b',
    r'\bREINDEX\b',
]


def get_connection() -> sqlite3.Connection:
    """Get a connection to the SQLite database, initializing if needed."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database() -> None:
    """Initialize the database with schema and sample data if empty."""
    conn = get_connection()
    cursor = conn.cursor()
    
    # Check if tables exist
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='students'")
    if not cursor.fetchone():
        # Run schema
        cursor.executescript(SCHEMA_SQL)
        # Insert sample data
        cursor.executescript(SAMPLE_DATA)
        conn.commit()
    conn.close()


def is_readonly_query(sql: str) -> bool:
    """
    Check if a SQL query is read-only (SELECT only).
    Blocks INSERT, UPDATE, DELETE, DROP, ALTER, PRAGMA, etc.
    """
    # Normalize: remove comments, extra whitespace, make uppercase for matching
    normalized = re.sub(r'--.*$', '', sql, flags=re.MULTILINE)  # Remove -- comments
    normalized = re.sub(r'/\*.*?\*/', '', normalized, flags=re.DOTALL)  # Remove /* */ comments
    normalized = normalized.strip().upper()
    
    # Must start with SELECT (or WITH for CTEs that ultimately select)
    if not (normalized.startswith('SELECT') or normalized.startswith('WITH')):
        return False
    
    # Check for blocked keywords
    for pattern in BLOCKED_KEYWORDS:
        if re.search(pattern, normalized):
            return False
    
    return True


def list_tables() -> dict[str, Any]:
    """List all tables in the database."""
    init_database()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = [row['name'] for row in cursor.fetchall()]
    conn.close()
    return {"tables": tables}


def describe_table(table_name: str) -> dict[str, Any]:
    """Return column names and types for a given table."""
    init_database()
    conn = get_connection()
    cursor = conn.cursor()
    
    # Validate table exists
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table_name,))
    if not cursor.fetchone():
        conn.close()
        return {"error": f"Table '{table_name}' not found"}
    
    cursor.execute(f"PRAGMA table_info({table_name})")
    columns = [
        {"name": row['name'], "type": row['type'], "not_null": bool(row['notnull']), "primary_key": bool(row['pk'])}
        for row in cursor.fetchall()
    ]
    conn.close()
    return {"table": table_name, "columns": columns}


def run_readonly_query(sql: str) -> dict[str, Any]:
    """
    Execute a read-only SELECT query.
    Strictly blocks INSERT, UPDATE, DELETE, DROP, ALTER, PRAGMA, etc.
    Returns structured rows with column names.
    """
    init_database()
    
    if not is_readonly_query(sql):
        return {
            "error": "Query rejected: Only read-only SELECT queries are allowed. "
                     "INSERT, UPDATE, DELETE, DROP, ALTER, PRAGMA, and other write operations are blocked."
        }
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(sql)
        rows = cursor.fetchall()
        columns = [description[0] for description in cursor.description] if cursor.description else []
        
        result = {
            "columns": columns,
            "rows": [dict(row) for row in rows],
            "row_count": len(rows)
        }
    except sqlite3.Error as e:
        result = {"error": f"SQL error: {str(e)}"}
    finally:
        conn.close()
    
    return result


def register_db_tools(mcp) -> None:
    """Register database tools with the FastMCP server."""
    
    @mcp.tool()
    def list_tables_tool() -> dict[str, Any]:
        """List all tables in the sample SQLite database."""
        return list_tables()
    
    @mcp.tool()
    def describe_table_tool(table_name: str) -> dict[str, Any]:
        """Describe a table's columns and types."""
        return describe_table(table_name)
    
    @mcp.tool()
    def run_readonly_query_tool(sql: str) -> dict[str, Any]:
        """Execute a read-only SELECT query on the sample database."""
        return run_readonly_query(sql)