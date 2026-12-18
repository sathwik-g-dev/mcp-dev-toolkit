# MCP Dev Toolkit

A clean, interview-ready **Model Context Protocol (MCP)** server built with the official Python `mcp` SDK (`FastMCP`). This project demonstrates how to build a modular MCP server with database, document, and data validation tools.

---

## What is MCP?

**Model Context Protocol (MCP)** is an open standard that enables AI assistants (like Claude) to securely connect to external tools, data sources, and systems. Think of it as a "USB-C for AI" — a universal interface for connecting LLMs to the tools they need.

### How This Server Works

This MCP server exposes **3 categories of tools** that an AI assistant can call:

| Category | Tools | Description |
|----------|-------|-------------|
| **Database** | `list_tables`, `describe_table`, `run_readonly_query` | Query a local SQLite database (auto-seeded with sample student/project/drive data). Only `SELECT` queries allowed — write operations are strictly blocked. |
| **Documents** | `search_docs`, `read_doc` | Search and read `.md`/`.txt` files in a `docs/` folder with path-traversal protection. |
| **Data Validation** | `validate_json_schema` | Parse JSON, validate required fields, return clear errors or parsed summary. |

---

## Project Structure

```
mcp-dev-toolkit/
├── server.py              # FastMCP server entrypoint
├── requirements.txt       # Dependencies (mcp, pytest)
├── README.md              # This file
├── data/
│   └── sample.db          # SQLite database (auto-created on first run)
├── docs/                  # Document folder for doc_tools
│   ├── readme.md
│   └── ...
├── tools/
│   ├── __init__.py
│   ├── db_tools.py        # SQLite tools (read-only enforcement)
│   ├── doc_tools.py       # Document tools (path-traversal protection)
│   └── data_tools.py      # JSON validation tool
└── tests/
    ├── test_db_tools.py   # Database tool tests
    ├── test_doc_tools.py  # Document tool tests
    └── test_data_tools.py # Data validation tests
```

---

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run Tests

```bash
pytest -v
```

All tests should pass, covering:
- ✅ `run_readonly_query` allows `SELECT` and blocks `DROP`/`DELETE`/`INSERT`/`UPDATE`/`ALTER`/`PRAGMA`/`CREATE`
- ✅ `read_doc` rejects path traversal (`../`, absolute paths)
- ✅ `search_docs` happy path + error cases
- ✅ `validate_json_schema` happy path + error cases

### 3. Run the Server

```bash
python server.py
```

The server runs on **stdio** (standard input/output) — this is how MCP clients communicate with it.

---

## Connecting to MCP Clients

### Claude Desktop

Add to your `claude_desktop_config.json`:

**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`  
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "mcp-dev-toolkit": {
      "command": "python",
      "args": ["C:/full/path/to/mcp-dev-toolkit/server.py"],
      "cwd": "C:/full/path/to/mcp-dev-toolkit"
    }
  }
}
```

> **Tip:** Use the absolute path to `server.py` and set `cwd` to the project root so the `data/` and `docs/` folders are found correctly.

Restart Claude Desktop after editing the config.

### Cursor

In Cursor settings (JSON), add:

```json
{
  "mcp": {
    "servers": {
      "mcp-dev-toolkit": {
        "command": "python",
        "args": ["${workspaceFolder}/server.py"],
        "cwd": "${workspaceFolder}"
      }
    }
  }
}
```

### Antigravity / Other MCP Clients

Any MCP-compatible client can connect using the stdio transport:

```json
{
  "mcpServers": {
    "mcp-dev-toolkit": {
      "command": "python",
      "args": ["/absolute/path/to/server.py"],
      "cwd": "/absolute/path/to/project"
    }
  }
}
```

---

## Tool Reference

### Database Tools

#### `list_tables()`
Returns all tables in the sample database.

**Example result:**
```json
{ "tables": ["drives", "projects", "students"] }
```

#### `describe_table(table_name)`
Returns column names, types, and constraints for a table.

**Example:**
```json
{
  "table": "students",
  "columns": [
    { "name": "id", "type": "INTEGER", "not_null": true, "primary_key": true },
    { "name": "name", "type": "TEXT", "not_null": true, "primary_key": false },
    { "name": "email", "type": "TEXT", "not_null": true, "primary_key": false },
    { "name": "major", "type": "TEXT", "not_null": false, "primary_key": false },
    { "name": "gpa", "type": "REAL", "not_null": false, "primary_key": false },
    { "name": "enrolled_date", "type": "DATE", "not_null": false, "primary_key": false }
  ]
}
```

#### `run_readonly_query(sql)`
Executes a **read-only** `SELECT` query. Blocks any write operation.

**Allowed:**
```sql
SELECT * FROM students WHERE major = 'Computer Science'
SELECT s.name, p.title FROM students s JOIN projects p ON s.id = p.student_id
WITH cte AS (SELECT * FROM students WHERE gpa > 3.5) SELECT * FROM cte
```

**Blocked (returns error):**
```sql
INSERT INTO students (name, email) VALUES ('X', 'x@x.com')
UPDATE students SET name = 'Hacked'
DELETE FROM students WHERE id = 1
DROP TABLE students
ALTER TABLE students ADD COLUMN x INT
PRAGMA table_info(students)
CREATE TABLE x (id INT)
```

---

### Document Tools

#### `search_docs(keyword)`
Searches all `.md`, `.txt`, `.markdown` files in `docs/` (recursively) for a keyword. Returns filenames with matching line snippets.

**Example:**
```json
{
  "keyword": "functionality",
  "total_files_matched": 1,
  "results": [
    {
      "filename": "readme.md",
      "matches": [
        { "line_number": 8, "snippet": "- Feature 1: Search functionality\n- Feature 2: Read functionality" }
      ]
    }
  ]
}
```

#### `read_doc(filename)`
Reads a file from `docs/` with **strict path-traversal protection**.

- Blocks `../` traversal
- Blocks absolute paths outside `docs/`
- Only allows `.md`, `.txt`, `.markdown` extensions

**Example:**
```json
{
  "filename": "readme.md",
  "content": "# Project Readme\n\nThis is a sample project...",
  "size_bytes": 542
}
```

---

### Data Validation Tools

#### `validate_json_schema(json_text, required_fields)`
Parses JSON, validates required fields, returns structured result.

**Valid example:**
```json
{
  "valid": true,
  "data": { "name": "Alice", "email": "alice@example.com", "age": 25 },
  "summary": {
    "field_count": 3,
    "fields": ["name", "email", "age"],
    "required_fields_present": ["name", "email"]
  }
}
```

**Invalid example (missing field):**
```json
{
  "valid": false,
  "error": "Missing required fields: email",
  "missing_fields": ["email"],
  "provided_fields": ["name"]
}
```

**Invalid example (bad JSON):**
```json
{
  "valid": false,
  "error": "Invalid JSON: Expecting value: line 1 column 25 (char 24)",
  "error_position": 24,
  "error_line": 1,
  "error_column": 25
}
```

---

## Sample Data

The SQLite database (`data/sample.db`) is auto-seeded on first run with:

- **5 students** (Alice, Bob, Carol, David, Eva)
- **6 projects** (E-Commerce, ML Classifier, Analytics Dashboard, Secure Transfer, Intrusion Detection, Collaborative Editor)
- **6 drives** (Google, Microsoft, Amazon, Meta, Palo Alto Networks, GitHub)

---

## Interview Talking Points

This project is designed to be **simple to explain** in a technical interview:

1. **Architecture**: Single `server.py` entrypoint → registers tools from 3 modular `tools/*.py` files
2. **Security**: 
   - SQL injection prevention via parameterized queries (not used here since we only allow SELECT, but the pattern is there)
   - Read-only query enforcement via keyword blocking + regex
   - Path traversal protection via `Path.resolve()` + `is_relative_to()`
3. **Testing**: Comprehensive `pytest` suite covering happy paths, error cases, and security boundaries
4. **MCP Protocol**: Uses official `FastMCP` SDK — tools are just Python functions decorated with `@mcp.tool()`
5. **Extensibility**: Adding a new tool = create a function in `tools/`, add a `register_*_tools` function, import in `server.py`

---

## License

MIT — Feel free to use this as a template for your own MCP servers.