import { NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../lib/auth';
import {
    LayoutDashboard,
    Receipt,
    Upload,
    Bell,
    Settings,
    LogOut,
    TrendingUp,
    Coffee,
    UtensilsCrossed,
} from 'lucide-react';

export default function Sidebar() {
    const { user, logout, businessProfile } = useAuth();
    const navigate = useNavigate();

    const handleLogout = () => {
        logout();
        navigate('/login');
    };

    // Check if F&B business (has menu module)
    const hasMenuModule = businessProfile?.modules?.menu ?? false;
    const businessType = businessProfile?.business_type;

    const navItems = [
        { to: '/', icon: LayoutDashboard, label: 'Dashboard', labelTh: 'แดชบอร์ด' },
        { to: '/transactions', icon: Receipt, label: 'Transactions', labelTh: 'รายการ' },
        { to: '/import', icon: Upload, label: 'Import Data', labelTh: 'นำเข้าข้อมูล' },
        ...(hasMenuModule ? [{
            to: '/menu',
            icon: businessType === 'restaurant' ? UtensilsCrossed : Coffee,
            label: 'Menu',
            labelTh: 'เมนูสินค้า'
        }] : []),
        { to: '/alerts', icon: Bell, label: 'Alerts', labelTh: 'การแจ้งเตือน' },
        { to: '/reports', icon: TrendingUp, label: 'Reports', labelTh: 'รายงาน' },
        { to: '/settings', icon: Settings, label: 'Settings', labelTh: 'ตั้งค่า' },
    ];

    return (
        <aside className="sidebar">
            <div className="sidebar-header">
                <div className="sidebar-logo" style={{ fontSize: '1.5rem', background: 'linear-gradient(135deg, #e8f0fe 0%, #d4e5ff 100%)' }}>🐕</div>
                <div>
                    <span className="sidebar-title"><span style={{ color: '#2d5fa0' }}>Manage</span><span style={{ color: '#4caf50' }}>Mate</span></span>
                    {businessType && (
                        <div style={{
                            fontSize: '0.65rem',
                            color: 'var(--text-muted)',
                            textTransform: 'capitalize',
                            marginTop: '2px'
                        }}>
                            {businessType === 'cafe' ? '☕ Cafe' : '🍽️ Restaurant'}
                        </div>
                    )}
                </div>
            </div>

            <nav className="sidebar-nav">
                {navItems.map((item) => (
                    <NavLink
                        key={item.to}
                        to={item.to}
                        className={({ isActive }) =>
                            `nav-item ${isActive ? 'active' : ''}`
                        }
                    >
                        <item.icon size={20} />
                        <span>{item.labelTh}</span>
                    </NavLink>
                ))}
            </nav>

            <div style={{ padding: '16px 12px', borderTop: '1px solid rgba(255,255,255,0.1)' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px', padding: '12px 16px' }}>
                    <div style={{
                        width: '36px',
                        height: '36px',
                        borderRadius: '50%',
                        background: 'var(--primary)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        color: 'white',
                        fontWeight: '600',
                    }}>
                        {user?.full_name?.charAt(0) || user?.email?.charAt(0) || 'U'}
                    </div>
                    <div style={{ flex: 1 }}>
                        <div style={{ fontSize: '0.875rem', fontWeight: '500' }}>
                            {user?.full_name || 'User'}
                        </div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                            {user?.role}
                        </div>
                    </div>
                </div>
                <button
                    onClick={handleLogout}
                    className="nav-item"
                    style={{ width: '100%', background: 'none', border: 'none', cursor: 'pointer', marginTop: '8px' }}
                >
                    <LogOut size={20} />
                    <span>ออกจากระบบ</span>
                </button>
            </div>
        </aside>
    );
}

