"""
AI CFO - Custom Fields Tests

Tests for custom fields CRUD and tenant isolation.
"""
import pytest
from uuid import uuid4
from decimal import Decimal
from datetime import datetime, timezone

from app.models import Company, User, UserRole, TransactionCustomField, FieldType
from app.utils.security import get_password_hash, create_access_token


class TestCustomFieldsCRUD:
    """Test custom fields CRUD operations."""
    
    @pytest.fixture
    def company_a(self, db_session):
        """Create Company A."""
        company = Company(
            id=uuid4(),
            name="Company A",
            slug="company-a-cf",
        )
        db_session.add(company)
        db_session.commit()
        db_session.refresh(company)
        return company
    
    @pytest.fixture
    def company_b(self, db_session):
        """Create Company B."""
        company = Company(
            id=uuid4(),
            name="Company B",
            slug="company-b-cf",
        )
        db_session.add(company)
        db_session.commit()
        db_session.refresh(company)
        return company
    
    @pytest.fixture
    def user_a(self, db_session, company_a):
        """Create user for Company A."""
        user = User(
            id=uuid4(),
            email="user_a_cf@company-a.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.ADMIN,
            company_id=company_a.id,
            is_active=True,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user
    
    @pytest.fixture
    def user_b(self, db_session, company_b):
        """Create user for Company B."""
        user = User(
            id=uuid4(),
            email="user_b_cf@company-b.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.ADMIN,
            company_id=company_b.id,
            is_active=True,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user
    
    @pytest.fixture
    def field_a(self, db_session, company_a):
        """Create custom field for Company A."""
        field = TransactionCustomField(
            id=uuid4(),
            company_id=company_a.id,
            key="branch",
            label="Branch Name",
            field_type=FieldType.TEXT,
            is_required=False,
            show_in_form=True,
            show_in_table=True,
        )
        db_session.add(field)
        db_session.commit()
        db_session.refresh(field)
        return field
    
    def test_create_custom_field(self, client, user_a, company_a):
        """Test creating a custom field."""
        token = create_access_token(
            user_id=user_a.id,
            company_id=user_a.company_id,
            role=user_a.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.post(
            "/api/v1/custom-fields/transactions",
            json={
                "key": "order_id",
                "label": "Order ID",
                "field_type": "text",
                "is_required": False,
                "show_in_form": True,
                "show_in_table": False,
            },
            headers=headers,
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["key"] == "order_id"
        assert data["label"] == "Order ID"
        assert data["company_id"] == str(company_a.id)
    
    def test_list_custom_fields(self, client, user_a, field_a):
        """Test listing custom fields."""
        token = create_access_token(
            user_id=user_a.id,
            company_id=user_a.company_id,
            role=user_a.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.get(
            "/api/v1/custom-fields/transactions",
            headers=headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["items"][0]["key"] == "branch"
    
    def test_duplicate_key_rejected(self, client, user_a, field_a):
        """Test that duplicate keys are rejected."""
        token = create_access_token(
            user_id=user_a.id,
            company_id=user_a.company_id,
            role=user_a.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.post(
            "/api/v1/custom-fields/transactions",
            json={
                "key": "branch",  # Same as field_a
                "label": "Branch 2",
                "field_type": "text",
            },
            headers=headers,
        )
        
        assert response.status_code == 409
    
    def test_invalid_key_format_rejected(self, client, user_a):
        """Test that invalid key format is rejected."""
        token = create_access_token(
            user_id=user_a.id,
            company_id=user_a.company_id,
            role=user_a.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.post(
            "/api/v1/custom-fields/transactions",
            json={
                "key": "Invalid Key",  # Has space and uppercase
                "label": "Invalid",
                "field_type": "text",
            },
            headers=headers,
        )
        
        assert response.status_code == 422  # Pydantic validation
    
    def test_select_requires_options(self, client, user_a):
        """Test that select type requires options."""
        token = create_access_token(
            user_id=user_a.id,
            company_id=user_a.company_id,
            role=user_a.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.post(
            "/api/v1/custom-fields/transactions",
            json={
                "key": "status",
                "label": "Status",
                "field_type": "select",
                # Missing options
            },
            headers=headers,
        )
        
        assert response.status_code == 400


class TestCustomFieldTenantIsolation:
    """Test that custom fields respect tenant isolation."""
    
    @pytest.fixture
    def company_a(self, db_session):
        """Create Company A."""
        company = Company(
            id=uuid4(),
            name="Company A Isolation",
            slug="company-a-iso",
        )
        db_session.add(company)
        db_session.commit()
        db_session.refresh(company)
        return company
    
    @pytest.fixture
    def company_b(self, db_session):
        """Create Company B."""
        company = Company(
            id=uuid4(),
            name="Company B Isolation",
            slug="company-b-iso",
        )
        db_session.add(company)
        db_session.commit()
        db_session.refresh(company)
        return company
    
    @pytest.fixture
    def user_a(self, db_session, company_a):
        """Create user for Company A."""
        user = User(
            id=uuid4(),
            email="user_a_iso@company-a.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.ADMIN,
            company_id=company_a.id,
            is_active=True,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user
    
    @pytest.fixture
    def user_b(self, db_session, company_b):
        """Create user for Company B."""
        user = User(
            id=uuid4(),
            email="user_b_iso@company-b.com",
            password_hash=get_password_hash("password123"),
            role=UserRole.ADMIN,
            company_id=company_b.id,
            is_active=True,
        )
        db_session.add(user)
        db_session.commit()
        db_session.refresh(user)
        return user
    
    @pytest.fixture
    def field_a(self, db_session, company_a):
        """Create custom field for Company A only."""
        field = TransactionCustomField(
            id=uuid4(),
            company_id=company_a.id,
            key="branch_a",
            label="Branch A",
            field_type=FieldType.TEXT,
        )
        db_session.add(field)
        db_session.commit()
        db_session.refresh(field)
        return field
    
    def test_user_a_cannot_see_company_b_fields(
        self,
        client,
        user_a,
        user_b,
        field_a,
        company_b,
        db_session,
    ):
        """User A should only see Company A's custom fields."""
        # Create a field for company B
        field_b = TransactionCustomField(
            id=uuid4(),
            company_id=company_b.id,
            key="branch_b",
            label="Branch B",
            field_type=FieldType.TEXT,
        )
        db_session.add(field_b)
        db_session.commit()
        
        # User A requests
        token = create_access_token(
            user_id=user_a.id,
            company_id=user_a.company_id,
            role=user_a.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.get(
            "/api/v1/custom-fields/transactions",
            headers=headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # User A should only see field_a
        assert data["total"] == 1
        keys = [item["key"] for item in data["items"]]
        assert "branch_a" in keys
        assert "branch_b" not in keys
    
    def test_user_b_cannot_update_company_a_field(
        self,
        client,
        user_b,
        field_a,
    ):
        """User B cannot update Company A's custom field."""
        token = create_access_token(
            user_id=user_b.id,
            company_id=user_b.company_id,
            role=user_b.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.put(
            f"/api/v1/custom-fields/transactions/{field_a.id}",
            json={"label": "Hacked Label"},
            headers=headers,
        )
        
        # Should return 404 due to tenant isolation
        assert response.status_code == 404
    
    def test_user_b_cannot_delete_company_a_field(
        self,
        client,
        user_b,
        field_a,
    ):
        """User B cannot delete Company A's custom field."""
        token = create_access_token(
            user_id=user_b.id,
            company_id=user_b.company_id,
            role=user_b.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.delete(
            f"/api/v1/custom-fields/transactions/{field_a.id}",
            headers=headers,
        )
        
        # Should return 404 due to tenant isolation
        assert response.status_code == 404
