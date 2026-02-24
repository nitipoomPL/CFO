"""
AI CFO - CSV Import Tests
"""
import pytest
from io import BytesIO
from uuid import uuid4


class TestCSVImport:
    """Test CSV import functionality."""
    
    def test_upload_csv(self, client, auth_headers):
        """Test CSV file upload."""
        csv_content = b"""occurred_at,type,amount,category,channel,note
2024-01-15,income,1000.00,Sales,Bank Transfer,Test income
2024-01-16,expense,500.50,Office,Credit Card,Test expense"""
        
        files = {
            "file": ("test.csv", BytesIO(csv_content), "text/csv")
        }
        
        response = client.post(
            "/api/v1/ingest/csv/upload",
            files=files,
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "file_id" in data
        assert data["filename"] == "test.csv"
        assert "columns" in data
        assert "occurred_at" in data["columns"]
    
    def test_upload_invalid_file_type(self, client, auth_headers):
        """Test upload with invalid file type."""
        txt_content = b"This is not a CSV file"
        
        files = {
            "file": ("test.txt", BytesIO(txt_content), "text/plain")
        }
        
        response = client.post(
            "/api/v1/ingest/csv/upload",
            files=files,
            headers=auth_headers,
        )
        
        assert response.status_code == 400
    
    def test_download_template_csv(self, client):
        """Test downloading CSV template."""
        response = client.get("/api/v1/ingest/template?format=csv")
        
        assert response.status_code == 200
        assert "text/csv" in response.headers["content-type"]
        assert "attachment" in response.headers["content-disposition"]
    
    def test_download_template_xlsx(self, client):
        """Test downloading Excel template."""
        response = client.get("/api/v1/ingest/template?format=xlsx")
        
        assert response.status_code == 200
        assert "spreadsheet" in response.headers["content-type"]


class TestImportValidation:
    """Test import validation logic."""
    
    def test_validate_correct_mapping(self, client, auth_headers):
        """Test validation with correct column mapping."""
        # First upload
        csv_content = b"""date,tx_type,value,cat,ch,description
2024-01-15,income,1000.00,Sales,Bank,Test"""
        
        files = {"file": ("test.csv", BytesIO(csv_content), "text/csv")}
        upload_response = client.post(
            "/api/v1/ingest/csv/upload",
            files=files,
            headers=auth_headers,
        )
        file_id = upload_response.json()["file_id"]
        
        # Then validate (type is optional in new schema)
        response = client.post(
            "/api/v1/ingest/csv/validate",
            json={
                "file_id": file_id,
                "column_mapping": {
                    "occurred_at": "date",
                    "type": "tx_type",
                    "amount": "value",
                    "category": "cat",
                    "channel": "ch",
                    "note": "description",
                }
            },
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total_rows"] == 1
        assert data["valid_rows"] == 1
        assert data["error_rows"] == 0
