"""
AI CFO - Menu Sale Model (F&B Extension)
"""
from sqlalchemy import Column, Integer, Numeric, Date, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base, TimestampMixin, TenantMixin, generate_uuid


class MenuSale(Base, TimestampMixin, TenantMixin):
    """
    Menu sales tracking model.
    Records daily sales for each menu item.
    """
    __tablename__ = "menu_sales"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=generate_uuid)
    
    # Reference to menu item
    menu_id = Column(
        UUID(as_uuid=True),
        ForeignKey("menus.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    
    # Sales data
    quantity = Column(Integer, nullable=False, default=0)
    date = Column(Date, nullable=False, index=True)
    revenue = Column(Numeric(precision=12, scale=2), nullable=False, default=0)
    
    # Optional: shift tracking for restaurants
    shift = Column(Integer, nullable=True)  # 1=morning, 2=afternoon, 3=evening
    
    # Optional: channel tracking
    channel = Column(String(50), nullable=True)  # dine-in, takeaway, delivery
    
    # Relationships
    company = relationship("Company", back_populates="menu_sales")
    menu = relationship("Menu", back_populates="sales")
    
    @property
    def unit_revenue(self):
        """Calculate revenue per unit."""
        if self.quantity == 0:
            return 0
        return float(self.revenue) / self.quantity
    
    def __repr__(self):
        return f"<MenuSale {self.quantity}x on {self.date}>"
