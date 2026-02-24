"""
AI CFO - Tenant Isolation Tests

CRITICAL: These tests verify that tenant data isolation is enforced.
"""
import pytest
from uuid import uuid4
from decimal import Decimal
from datetime import datetime, timezone

from app.models import Company, User, UserRole, Transaction, TransactionType, TransactionSource
from app.utils.security import get_password_hash, create_access_token


class TestTenantIsolation:
    """Test that tenant isolation is enforced."""
    
    @pytest.fixture
    def company_a(self, db_session):
        """Create Company A."""
        company = Company(
            id=uuid4(),
            name="Company A",
            slug="company-a",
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
            slug="company-b",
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
            email="user_a@company-a.com",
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
            email="user_b@company-b.com",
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
    def transaction_a(self, db_session, company_a, user_a):
        """Create transaction for Company A."""
        tx = Transaction(
            id=uuid4(),
            company_id=company_a.id,
            occurred_at=datetime.now(timezone.utc),
            type=TransactionType.INCOME,
            amount=Decimal("1000.00"),
            source=TransactionSource.MANUAL,
            dedup_hash="hash_a_123",
            created_by=user_a.id,
        )
        db_session.add(tx)
        db_session.commit()
        db_session.refresh(tx)
        return tx
    
    @pytest.fixture
    def transaction_b(self, db_session, company_b, user_b):
        """Create transaction for Company B."""
        tx = Transaction(
            id=uuid4(),
            company_id=company_b.id,
            occurred_at=datetime.now(timezone.utc),
            type=TransactionType.EXPENSE,
            amount=Decimal("500.00"),
            source=TransactionSource.MANUAL,
            dedup_hash="hash_b_456",
            created_by=user_b.id,
        )
        db_session.add(tx)
        db_session.commit()
        db_session.refresh(tx)
        return tx
    
    def test_user_a_cannot_see_company_b_transactions(
        self,
        client,
        user_a,
        transaction_a,
        transaction_b,
    ):
        """User A should only see Company A transactions."""
        token = create_access_token(
            user_id=user_a.id,
            company_id=user_a.company_id,
            role=user_a.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.get("/api/v1/transactions", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        # Should only see transaction_a, not transaction_b
        assert data["total"] == 1
        assert data["items"][0]["id"] == str(transaction_a.id)
    
    def test_user_a_cannot_access_company_b_transaction_by_id(
        self,
        client,
        user_a,
        transaction_b,
    ):
        """User A cannot access Company B transaction directly."""
        token = create_access_token(
            user_id=user_a.id,
            company_id=user_a.company_id,
            role=user_a.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.get(
            f"/api/v1/transactions/{transaction_b.id}",
            headers=headers
        )
        assert response.status_code == 404
    
    def test_user_b_cannot_see_company_a_transactions(
        self,
        client,
        user_b,
        transaction_a,
        transaction_b,
    ):
        """User B should only see Company B transactions."""
        token = create_access_token(
            user_id=user_b.id,
            company_id=user_b.company_id,
            role=user_b.role.value,
        )
        headers = {"Authorization": f"Bearer {token}"}
        
        response = client.get("/api/v1/transactions", headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        # Should only see transaction_b, not transaction_a
        assert data["total"] == 1
        assert data["items"][0]["id"] == str(transaction_b.id)
