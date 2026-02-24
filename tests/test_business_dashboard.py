"""
Tests for Business Setup and Dashboard Analytics.
Verifies the fixes for:
1. Business setup flow (AttributeError)
2. Dashboard/FB Analytics (data access/dependencies)
"""
import pytest
from app.models.company import BusinessType

class TestBusinessSetup:
    """Test business type setup flow."""
    
    def test_get_business_profile_new(self, client, auth_headers, test_company):
        """Test getting profile for new company (needs setup)."""
        # Ensure company has no business type initially
        test_company.business_type = None
        
        response = client.get("/api/v1/business/profile", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["company_id"] == str(test_company.id)
        assert data["needs_setup"] is True
        assert data["business_type"] is None
        
    def test_setup_business_type(self, client, auth_headers, test_company):
        """Test setting up business type as CAFE."""
        response = client.post(
            "/api/v1/business/setup",
            headers=auth_headers,
            json={"business_type": "cafe"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["business_type"] == "cafe"
        assert data["needs_setup"] is False
        assert data["modules"]["menu"] is True  # Cafe has menu module
        
    def test_setup_business_type_restaurant(self, client, auth_headers):
        """Test setting up business type as RESTAURANT."""
        response = client.post(
            "/api/v1/business/setup",
            headers=auth_headers,
            json={"business_type": "restaurant"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["business_type"] == "restaurant"
        assert data["modules"]["menu_engineering"] is True  # Restaurant has menu engineering

class TestDashboardAnalytics:
    """Test dashboard and analytics endpoints."""
    
    @pytest.fixture
    def setup_company_data(self, db_session, test_company):
        """Setup basic transactions for analytics."""
        from app.models import Transaction, TransactionType, ExpenseType
        from datetime import date
        from uuid import uuid4
        
        # Add income with product_name
        t1 = Transaction(
            company_id=test_company.id,
            occurred_at=date.today(),
            type=TransactionType.INCOME,
            amount=1000.0,
            product_name="Coffee Latte",
            dedup_hash=uuid4().hex
        )
        db_session.add(t1)
        
        t2 = Transaction(
            company_id=test_company.id,
            occurred_at=date.today(),
            type=TransactionType.INCOME,
            amount=500.0,
            product_name="Cappuccino",
            dedup_hash=uuid4().hex
        )
        db_session.add(t2)
        
        # Add COGS expense
        t3 = Transaction(
            company_id=test_company.id,
            occurred_at=date.today(),
            type=TransactionType.EXPENSE,
            amount=300.0,
            expense_type=ExpenseType.COGS,
            dedup_hash=uuid4().hex
        )
        db_session.add(t3)
        db_session.commit()
    
    def test_get_top_products(self, client, auth_headers, setup_company_data):
        """Test top products endpoint."""
        response = client.get(
            "/api/v1/dashboard/top-products",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Should have data since we added products
        assert data["has_data"] is True
        assert len(data["items"]) == 2
        
        # Coffee Latte should be first (higher revenue)
        assert data["items"][0]["product_name"] == "coffee latte"
        assert data["items"][0]["total_revenue"] == 1000.0
        
    def test_get_expense_breakdown(self, client, auth_headers, setup_company_data):
        """Test expense breakdown endpoint."""
        response = client.get(
            "/api/v1/dashboard/expense-breakdown",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Should have COGS expense
        assert data["total"] == 300.0
        assert len(data["items"]) >= 1
        
    def test_top_products_no_data(self, client, auth_headers):
        """Test top products returns empty when no product data."""
        response = client.get(
            "/api/v1/dashboard/top-products",
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        
        # Should have no data
        assert data["has_data"] is False
        assert len(data["items"]) == 0

