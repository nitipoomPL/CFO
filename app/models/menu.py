"""
AI CFO - Menu Model (F&B Extension)
"""
from sqlalchemy import Column, String, Numeric, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin, TenantMixin, generate_uuid


class Menu(Base, TimestampMixin, TenantMixin):
    """
    Menu item model for F&B businesses.
    Tracks menu items with pricing and cost data.
    """
    __tablename__ = "menus"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    
    # Menu item details
    name = Column(String(255), nullable=False)
    category = Column(String(100), nullable=True)  # e.g., "Coffee", "Food", "Dessert"
    description = Column(String(500), nullable=True)
    
    # Pricing
    selling_price = Column(Numeric(precision=10, scale=2), nullable=False)
    cost_per_unit = Column(Numeric(precision=10, scale=2), nullable=False, default=0)
    
    # Status
    is_active = Column(Boolean, default=True, nullable=False)
    
    # Relationships
    company = relationship("Company", back_populates="menus")
    sales = relationship("MenuSale", back_populates="menu", cascade="all, delete-orphan")
    
    @property
    def margin(self):
        """Calculate profit margin per unit."""
        return float(self.selling_price) - float(self.cost_per_unit)
    
    @property
    def margin_percent(self):
        """Calculate profit margin percentage."""
        if float(self.selling_price) == 0:
            return 0
        return (self.margin / float(self.selling_price)) * 100
    
    def __repr__(self):
        return f"<Menu {self.name} ฿{self.selling_price}>"
