"""
Tests for Data Validation Tools
"""

import pytest
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.data_tools import validate_json_schema


class TestDataTools:
    """Test cases for data validation tools."""
    
    def test_validate_json_schema_happy_path(self):
        """Test valid JSON with all required fields."""
        json_text = '{"name": "Alice", "email": "alice@example.com", "age": 25}'
        required = ["name", "email"]
        result = validate_json_schema(json_text, required)
        
        assert result["valid"] is True
        assert "data" in result
        assert result["data"]["name"] == "Alice"
        assert result["data"]["email"] == "alice@example.com"
        assert "summary" in result
        assert result["summary"]["field_count"] == 3
        assert set(result["summary"]["fields"]) == {"name", "email", "age"}
    
    def test_validate_json_schema_missing_required_field(self):
        """Test JSON missing a required field."""
        json_text = '{"name": "Alice"}'
        required = ["name", "email"]
        result = validate_json_schema(json_text, required)
        
        assert result["valid"] is False
        assert "error" in result
        assert "email" in result["error"]
        assert "missing_fields" in result
        assert "email" in result["missing_fields"]
        assert "provided_fields" in result
        assert "name" in result["provided_fields"]
    
    def test_validate_json_schema_multiple_missing_fields(self):
        """Test JSON missing multiple required fields."""
        json_text = '{"name": "Alice"}'
        required = ["name", "email", "age", "address"]
        result = validate_json_schema(json_text, required)
        
        assert result["valid"] is False
        assert len(result["missing_fields"]) == 3
        assert set(result["missing_fields"]) == {"email", "age", "address"}
    
    def test_validate_json_schema_invalid_json(self):
        """Test invalid JSON syntax."""
        json_text = '{"name": "Alice", "email":}'  # Missing value
        required = ["name"]
        result = validate_json_schema(json_text, required)
        
        assert result["valid"] is False
        assert "error" in result
        assert "Invalid JSON" in result["error"]
        assert "error_position" in result
        assert "error_line" in result
        assert "error_column" in result
    
    def test_validate_json_schema_not_an_object(self):
        """Test JSON that is not an object (array, string, number)."""
        # Array
        result = validate_json_schema('[1, 2, 3]', ["name"])
        assert result["valid"] is False
        assert "must be an object" in result["error"]
        
        # String
        result = validate_json_schema('"just a string"', ["name"])
        assert result["valid"] is False
        
        # Number
        result = validate_json_schema('42', ["name"])
        assert result["valid"] is False
        
        # Null
        result = validate_json_schema('null', ["name"])
        assert result["valid"] is False
    
    def test_validate_json_schema_empty_required_fields(self):
        """Test with empty required fields list."""
        json_text = '{"name": "Alice"}'
        required = []
        result = validate_json_schema(json_text, required)
        
        assert result["valid"] is True
        assert result["data"]["name"] == "Alice"
    
    def test_validate_json_schema_empty_json_object(self):
        """Test empty JSON object with required fields."""
        json_text = '{}'
        required = ["name"]
        result = validate_json_schema(json_text, required)
        
        assert result["valid"] is False
        assert "name" in result["missing_fields"]
    
    def test_validate_json_schema_extra_fields_allowed(self):
        """Test that extra fields beyond required are allowed."""
        json_text = '{"name": "Alice", "email": "alice@example.com", "extra": "field", "another": 123}'
        required = ["name", "email"]
        result = validate_json_schema(json_text, required)
        
        assert result["valid"] is True
        assert result["summary"]["field_count"] == 4
    
    def test_validate_json_schema_nested_objects(self):
        """Test JSON with nested objects."""
        json_text = '{"user": {"name": "Alice", "address": {"city": "NYC"}}, "active": true}'
        required = ["user", "active"]
        result = validate_json_schema(json_text, required)
        
        assert result["valid"] is True
        assert result["data"]["user"]["name"] == "Alice"
        assert result["data"]["active"] is True
    
    def test_validate_json_schema_unicode(self):
        """Test JSON with unicode characters."""
        json_text = '{"name": "Alice", "city": "東京", "emoji": "😀"}'
        required = ["name", "city"]
        result = validate_json_schema(json_text, required)
        
        assert result["valid"] is True
        assert result["data"]["city"] == "東京"
        assert result["data"]["emoji"] == "😀"
    
    def test_validate_json_schema_boolean_and_null_values(self):
        """Test JSON with boolean and null values."""
        json_text = '{"name": "Alice", "active": true, "deleted": false, "middle_name": null}'
        required = ["name", "active", "deleted", "middle_name"]
        result = validate_json_schema(json_text, required)
        
        assert result["valid"] is True
        assert result["data"]["active"] is True
        assert result["data"]["deleted"] is False
        assert result["data"]["middle_name"] is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])