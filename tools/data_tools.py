"""
Data Validation Tools for MCP Dev Toolkit

Provides JSON schema validation with required field checking.
"""

import json
from typing import Any


def validate_json_schema(json_text: str, required_fields: list[str]) -> dict[str, Any]:
    """
    Parse JSON text, check required fields, and return validation result.
    
    Args:
        json_text: JSON string to validate
        required_fields: List of required field names
    
    Returns:
        Dict with validation result, parsed data (if valid), or error details
    """
    # Parse JSON
    try:
        parsed = json.loads(json_text)
    except json.JSONDecodeError as e:
        return {
            "valid": False,
            "error": f"Invalid JSON: {str(e)}",
            "error_position": e.pos,
            "error_line": e.lineno,
            "error_column": e.colno
        }
    
    # Ensure parsed is a dict/object
    if not isinstance(parsed, dict):
        return {
            "valid": False,
            "error": "JSON must be an object (dict), not array, string, number, or null"
        }
    
    # Check required fields
    missing_fields = []
    for field in required_fields:
        if field not in parsed:
            missing_fields.append(field)
    
    if missing_fields:
        return {
            "valid": False,
            "error": f"Missing required fields: {', '.join(missing_fields)}",
            "missing_fields": missing_fields,
            "provided_fields": list(parsed.keys())
        }
    
    # All valid - return summary
    return {
        "valid": True,
        "data": parsed,
        "summary": {
            "field_count": len(parsed),
            "fields": list(parsed.keys()),
            "required_fields_present": required_fields
        }
    }


def register_data_tools(mcp) -> None:
    """Register data validation tools with the FastMCP server."""
    
    @mcp.tool()
    def validate_json_schema_tool(json_text: str, required_fields: list[str]) -> dict[str, Any]:
        """
        Validate JSON against required fields.
        
        Args:
            json_text: JSON string to validate
            required_fields: List of required field names (e.g., ["name", "email", "age"])
        
        Returns:
            Validation result with parsed data or clear error messages
        """
        return validate_json_schema(json_text, required_fields)