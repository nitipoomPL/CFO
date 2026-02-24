import { useState, useEffect } from 'react';
import { Plus, Edit2, Trash2, TrendingUp, TrendingDown, Package, DollarSign, AlertCircle, Coffee, Search, Filter } from 'lucide-react';
import { api, formatCurrency } from '../lib/auth';

export default function MenuPage() {
    const [menus, setMenus] = useState([]);
    const [analytics, setAnalytics] = useState(null);
    const [loading, setLoading] = useState(true);
    const [showModal, setShowModal] = useState(false);
    const [editingMenu, setEditingMenu] = useState(null);
    const [searchTerm, setSearchTerm] = useState('');
    const [categoryFilter, setCategoryFilter] = useState('');
    const [error, setError] = useState('');

    // Form state
    const [formData, setFormData] = useState({
        name: '',
        category: '',
        description: '',
        selling_price: '',
        cost_per_unit: '',
        is_active: true
    });

    useEffect(() => {
        loadData();
    }, []);

    const loadData = async () => {
        try {
            const [menusRes, analyticsRes] = await Promise.all([
                api.get('/menus?active_only=false'),
                api.get('/menus/analytics/summary')
            ]);
            setMenus(menusRes.data);
            setAnalytics(analyticsRes.data);
        } catch (err) {
            setError('Failed to load menu data');
        } finally {
            setLoading(false);
        }
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');

        try {
            const payload = {
                name: formData.name,
                category: formData.category || null,
                description: formData.description || null,
                selling_price: parseFloat(formData.selling_price),
                cost_per_unit: parseFloat(formData.cost_per_unit) || 0,
                is_active: formData.is_active
            };

            if (editingMenu) {
                await api.patch(`/menus/${editingMenu.id}`, payload);
            } else {
                await api.post('/menus', payload);
            }

            await loadData();
            closeModal();
        } catch (err) {
            setError(err.response?.data?.detail || 'Failed to save menu');
        }
    };

    const handleDelete = async (menu) => {
        if (!confirm(`ต้องการลบ "${menu.name}" หรือไม่?`)) return;

        try {
            await api.delete(`/menus/${menu.id}`);
            await loadData();
        } catch (err) {
            setError('Failed to delete menu');
        }
    };

    const openModal = (menu = null) => {
        if (menu) {
            setEditingMenu(menu);
            setFormData({
                name: menu.name,
                category: menu.category || '',
                description: menu.description || '',
                selling_price: menu.selling_price.toString(),
                cost_per_unit: menu.cost_per_unit.toString(),
                is_active: menu.is_active
            });
        } else {
            setEditingMenu(null);
            setFormData({
                name: '',
                category: '',
                description: '',
                selling_price: '',
                cost_per_unit: '',
                is_active: true
            });
        }
        setShowModal(true);
    };

    const closeModal = () => {
        setShowModal(false);
        setEditingMenu(null);
        setFormData({
            name: '',
            category: '',
            description: '',
            selling_price: '',
            cost_per_unit: '',
            is_active: true
        });
    };

    // Get unique categories
    const categories = [...new Set(menus.map(m => m.category).filter(Boolean))];

    // Filter menus
    const filteredMenus = menus.filter(menu => {
        const matchesSearch = menu.name.toLowerCase().includes(searchTerm.toLowerCase());
        const matchesCategory = !categoryFilter || menu.category === categoryFilter;
        return matchesSearch && matchesCategory;
    });

    if (loading) {
        return (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', minHeight: '200px' }}>
                <div>Loading...</div>
            </div>
        );
    }

    return (
        <div>
            {/* Header */}
            <div className="page-header">
                <div>
                    <h1 style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                        <Coffee size={28} />
                        เมนูสินค้า
                    </h1>
                    <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>
                        จัดการเมนูและติดตาม Margin
                    </p>
                </div>
                <button className="btn btn-primary" onClick={() => openModal()}>
                    <Plus size={18} />
                    เพิ่มเมนู
                </button>
            </div>

            {/* Analytics Cards */}
            {analytics && (
                <div className="kpi-grid" style={{ marginBottom: '24px' }}>
                    <div className="kpi-card">
                        <div className="kpi-icon" style={{ background: 'linear-gradient(135deg, #6366f1 0%, #4f46e5 100%)' }}>
                            <Package size={24} color="white" />
                        </div>
                        <div className="kpi-content">
                            <h4>รายการเมนู</h4>
                            <div className="kpi-value">{analytics.total_items}</div>
                            <div className="kpi-change positive">
                                {analytics.active_items} รายการใช้งาน
                            </div>
                        </div>
                    </div>

                    <div className="kpi-card">
                        <div className="kpi-icon" style={{ background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)' }}>
                            <TrendingUp size={24} color="white" />
                        </div>
                        <div className="kpi-content">
                            <h4>Margin เฉลี่ย</h4>
                            <div className="kpi-value">{analytics.avg_margin_percent}%</div>
                            <div className="kpi-change positive">
                                กำไรจากราคาขาย
                            </div>
                        </div>
                    </div>

                    <div className="kpi-card">
                        <div className="kpi-icon" style={{ background: 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)' }}>
                            <TrendingUp size={24} color="white" />
                        </div>
                        <div className="kpi-content">
                            <h4>Top Margin</h4>
                            <div className="kpi-value" style={{ fontSize: '1rem' }}>
                                {analytics.top_margin_items[0]?.name || '-'}
                            </div>
                            <div className="kpi-change positive">
                                {analytics.top_margin_items[0]?.margin_percent}%
                            </div>
                        </div>
                    </div>

                    <div className="kpi-card">
                        <div className="kpi-icon" style={{ background: 'linear-gradient(135deg, #ef4444 0%, #dc2626 100%)' }}>
                            <TrendingDown size={24} color="white" />
                        </div>
                        <div className="kpi-content">
                            <h4>Low Margin</h4>
                            <div className="kpi-value" style={{ fontSize: '1rem' }}>
                                {analytics.low_margin_items[0]?.name || '-'}
                            </div>
                            <div className="kpi-change negative">
                                {analytics.low_margin_items[0]?.margin_percent}%
                            </div>
                        </div>
                    </div>
                </div>
            )}

            {/* Search & Filter */}
            <div style={{ display: 'flex', gap: '12px', marginBottom: '20px' }}>
                <div style={{ flex: 1, position: 'relative' }}>
                    <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                    <input
                        type="text"
                        className="input"
                        placeholder="ค้นหาเมนู..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                        style={{ paddingLeft: '40px' }}
                    />
                </div>
                <select
                    className="input"
                    value={categoryFilter}
                    onChange={(e) => setCategoryFilter(e.target.value)}
                    style={{ width: '200px' }}
                >
                    <option value="">ทุกหมวดหมู่</option>
                    {categories.map(cat => (
                        <option key={cat} value={cat}>{cat}</option>
                    ))}
                </select>
            </div>

            {/* Error */}
            {error && (
                <div style={{
                    background: '#fef2f2',
                    color: '#dc2626',
                    padding: '12px 16px',
                    borderRadius: '10px',
                    marginBottom: '20px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '8px'
                }}>
                    <AlertCircle size={18} />
                    {error}
                </div>
            )}

            {/* Menu Table */}
            <div className="table-container">
                <table className="table">
                    <thead>
                        <tr>
                            <th>เมนู</th>
                            <th>หมวดหมู่</th>
                            <th style={{ textAlign: 'right' }}>ราคาขาย</th>
                            <th style={{ textAlign: 'right' }}>ต้นทุน</th>
                            <th style={{ textAlign: 'right' }}>Margin</th>
                            <th style={{ textAlign: 'center' }}>สถานะ</th>
                            <th style={{ textAlign: 'center' }}>จัดการ</th>
                        </tr>
                    </thead>
                    <tbody>
                        {filteredMenus.length === 0 ? (
                            <tr>
                                <td colSpan={7} style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
                                    ไม่พบรายการเมนู
                                </td>
                            </tr>
                        ) : (
                            filteredMenus.map((menu) => (
                                <tr key={menu.id}>
                                    <td>
                                        <div style={{ fontWeight: '600' }}>{menu.name}</div>
                                        {menu.description && (
                                            <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                                                {menu.description}
                                            </div>
                                        )}
                                    </td>
                                    <td>
                                        {menu.category && (
                                            <span style={{
                                                background: '#e0e7ff',
                                                color: '#4338ca',
                                                padding: '4px 10px',
                                                borderRadius: '12px',
                                                fontSize: '0.75rem',
                                                fontWeight: '500'
                                            }}>
                                                {menu.category}
                                            </span>
                                        )}
                                    </td>
                                    <td style={{ textAlign: 'right', fontWeight: '600' }}>
                                        {formatCurrency(menu.selling_price)}
                                    </td>
                                    <td style={{ textAlign: 'right', color: 'var(--text-secondary)' }}>
                                        {formatCurrency(menu.cost_per_unit)}
                                    </td>
                                    <td style={{ textAlign: 'right' }}>
                                        <span style={{
                                            color: menu.margin_percent >= 30 ? '#16a34a' : menu.margin_percent >= 15 ? '#d97706' : '#dc2626',
                                            fontWeight: '600'
                                        }}>
                                            {menu.margin_percent.toFixed(1)}%
                                        </span>
                                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                                            {formatCurrency(menu.margin)}
                                        </div>
                                    </td>
                                    <td style={{ textAlign: 'center' }}>
                                        <span className={`badge ${menu.is_active ? 'badge-income' : 'badge-expense'}`}>
                                            {menu.is_active ? 'ใช้งาน' : 'ปิดใช้งาน'}
                                        </span>
                                    </td>
                                    <td style={{ textAlign: 'center' }}>
                                        <div style={{ display: 'flex', gap: '8px', justifyContent: 'center' }}>
                                            <button
                                                onClick={() => openModal(menu)}
                                                style={{
                                                    padding: '6px',
                                                    background: 'none',
                                                    border: '1px solid var(--border-color)',
                                                    borderRadius: '6px',
                                                    cursor: 'pointer',
                                                    color: 'var(--text-secondary)'
                                                }}
                                            >
                                                <Edit2 size={16} />
                                            </button>
                                            <button
                                                onClick={() => handleDelete(menu)}
                                                style={{
                                                    padding: '6px',
                                                    background: 'none',
                                                    border: '1px solid #fecaca',
                                                    borderRadius: '6px',
                                                    cursor: 'pointer',
                                                    color: '#dc2626'
                                                }}
                                            >
                                                <Trash2 size={16} />
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </div>

            {/* Modal */}
            {showModal && (
                <div style={{
                    position: 'fixed',
                    inset: 0,
                    background: 'rgba(0,0,0,0.5)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    zIndex: 1000
                }}>
                    <div style={{
                        background: 'white',
                        borderRadius: '16px',
                        padding: '32px',
                        width: '100%',
                        maxWidth: '500px',
                        boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)'
                    }}>
                        <h2 style={{ marginBottom: '24px' }}>
                            {editingMenu ? 'แก้ไขเมนู' : 'เพิ่มเมนูใหม่'}
                        </h2>

                        <form onSubmit={handleSubmit}>
                            <div className="form-group">
                                <label className="form-label">ชื่อเมนู *</label>
                                <input
                                    type="text"
                                    className="input"
                                    value={formData.name}
                                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                                    required
                                />
                            </div>

                            <div className="form-group">
                                <label className="form-label">หมวดหมู่</label>
                                <input
                                    type="text"
                                    className="input"
                                    value={formData.category}
                                    onChange={(e) => setFormData({ ...formData, category: e.target.value })}
                                    placeholder="เช่น Coffee, Food, Dessert"
                                />
                            </div>

                            <div className="form-group">
                                <label className="form-label">รายละเอียด</label>
                                <input
                                    type="text"
                                    className="input"
                                    value={formData.description}
                                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                                />
                            </div>

                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                                <div className="form-group">
                                    <label className="form-label">ราคาขาย (฿) *</label>
                                    <input
                                        type="number"
                                        step="0.01"
                                        className="input"
                                        value={formData.selling_price}
                                        onChange={(e) => setFormData({ ...formData, selling_price: e.target.value })}
                                        required
                                    />
                                </div>

                                <div className="form-group">
                                    <label className="form-label">ต้นทุน (฿)</label>
                                    <input
                                        type="number"
                                        step="0.01"
                                        className="input"
                                        value={formData.cost_per_unit}
                                        onChange={(e) => setFormData({ ...formData, cost_per_unit: e.target.value })}
                                    />
                                </div>
                            </div>

                            {/* Margin Preview */}
                            {formData.selling_price && (
                                <div style={{
                                    background: '#f0fdf4',
                                    border: '1px solid #bbf7d0',
                                    borderRadius: '10px',
                                    padding: '12px 16px',
                                    marginBottom: '16px'
                                }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                        <span style={{ color: '#166534', fontSize: '0.875rem' }}>
                                            Margin Preview
                                        </span>
                                        <span style={{ color: '#16a34a', fontWeight: '700' }}>
                                            {((parseFloat(formData.selling_price) - (parseFloat(formData.cost_per_unit) || 0)) / parseFloat(formData.selling_price) * 100).toFixed(1)}%
                                        </span>
                                    </div>
                                </div>
                            )}

                            <div className="form-group">
                                <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer' }}>
                                    <input
                                        type="checkbox"
                                        checked={formData.is_active}
                                        onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                                    />
                                    เปิดใช้งานเมนูนี้
                                </label>
                            </div>

                            <div style={{ display: 'flex', gap: '12px', marginTop: '24px' }}>
                                <button type="button" className="btn btn-secondary" onClick={closeModal} style={{ flex: 1 }}>
                                    ยกเลิก
                                </button>
                                <button type="submit" className="btn btn-primary" style={{ flex: 1 }}>
                                    {editingMenu ? 'บันทึก' : 'เพิ่มเมนู'}
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}
        </div>
    );
}
