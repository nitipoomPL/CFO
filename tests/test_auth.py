"""
AI CFO - Authentication Tests
"""
import pytest


class TestHealthEndpoints:
    """Test health check endpoints."""
    
    def test_health_check(self, client):
        """Test basic health check."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data


class TestAuthEndpoints:
    """Test authentication endpoints."""
    
    def test_login_success(self, client, test_user):
        """Test successful login."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123",
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_invalid_password(self, client, test_user):
        """Test login with invalid password."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "test@example.com",
                "password": "wrongpassword",
            }
        )
        assert response.status_code == 401
    
    def test_login_nonexistent_user(self, client):
        """Test login with nonexistent user."""
        response = client.post(
            "/api/v1/auth/login",
            json={
                "email": "nonexistent@example.com",
                "password": "password123",
            }
        )
        assert response.status_code == 401
    
    def test_get_current_user(self, client, test_user, auth_headers):
        """Test getting current user info."""
        response = client.get("/api/v1/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user.email
        assert data["role"] == test_user.role.value
    
    def test_get_current_user_unauthorized(self, client):
        """Test accessing protected endpoint without auth."""
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 403  # No Authorization header


class TestPasswordReset:
    """Test password reset flow."""
    
    def test_forgot_password(self, client, test_user):
        """Test forgot password request."""
        response = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": test_user.email}
        )
        assert response.status_code == 200
    
    def test_forgot_password_nonexistent_email(self, client):
        """Test forgot password with nonexistent email (should still return 200)."""
        response = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "nonexistent@example.com"}
        )
        # Should return success to prevent email enumeration
        assert response.status_code == 200
