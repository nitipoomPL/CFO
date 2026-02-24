import { useEffect, useState } from 'react';
import { Plus, Search, Download, Trash2, Edit, X, Eye, CheckSquare } from 'lucide-react';
import { api, formatCurrency, formatDate } from '../lib/auth';

// Add Transaction Modal with Custom Fields Support
function AddTransactionModal({ onClose, onSuccess, categories }) {
    const [formData, setFormData] = useState({
        type: 'income',
        amount: '',
        occurred_at: new Date().toISOString().split('T')[0],
        category_id: '',
        note: '',
        product_name: '',
        channel: '',
        custom_data: {},
    });
    const [customFields, setCustomFields] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    // Fetch custom fields on mount
    useEffect(() => {
        const fetchCustomFields = async () => {
            try {
                const res = await api.get('/custom-fields/transactions');
                setCustomFields(res.data.items || []);
            } catch (err) {
                console.error('Failed to load custom fields:', err);
            }
        };
        fetchCustomFields();
    }, []);

    const handleCustomFieldChange = (key, value) => {
        setFormData(prev => ({
            ...prev,
            custom_data: {
                ...prev.custom_data,
                [key]: value,
            }
        }));
    };

    const renderCustomField = (field) => {
        const value = formData.custom_data[field.key] || '';
        const labelStyle = { display: 'block', marginBottom: '6px', fontWeight: '500' };

        switch (field.field_type) {
            case 'select':
                return (
                    <div key={field.key}>
                        <label style={labelStyle}>
                            {field.label}{field.is_required && ' *'}
                        </label>
                        <select
                            className="input"
                            value={value}
                            onChange={(e) => handleCustomFieldChange(field.key, e.target.value)}
                            required={field.is_required}
                        >
                            <option value="">-- Select --</option>
                            {(field.options || []).map(opt => (
                                <option key={opt} value={opt}>{opt}</option>
                            ))}
                        </select>
                    </div>
                );
            case 'boolean':
                return (
                    <div key={field.key} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <input
                            type="checkbox"
                            id={`custom_${field.key}`}
                            checked={value === true || value === 'true'}
                            onChange={(e) => handleCustomFieldChange(field.key, e.target.checked)}
                        />
                        <label htmlFor={`custom_${field.key}`} style={{ fontWeight: '500' }}>
                            {field.label}
                        </label>
                    </div>
                );
            case 'number':
                return (
                    <div key={field.key}>
                        <label style={labelStyle}>
                            {field.label}{field.is_required && ' *'}
                        </label>
                        <input
                            type="number"
                            className="input"
                            value={value}
                            onChange={(e) => handleCustomFieldChange(field.key, e.target.value)}
                            step="any"
                            required={field.is_required}
                        />
                    </div>
                );
            case 'date':
                return (
                    <div key={field.key}>
                        <label style={labelStyle}>
                            {field.label}{field.is_required && ' *'}
                        </label>
                        <input
                            type="date"
                            className="input"
                            value={value}
                            onChange={(e) => handleCustomFieldChange(field.key, e.target.value)}
                            required={field.is_required}
                        />
                    </div>
                );
            default: // text
                return (
                    <div key={field.key}>
                        <label style={labelStyle}>
                            {field.label}{field.is_required && ' *'}
                        </label>
                        <input
                            type="text"
                            className="input"
                            value={value}
                            onChange={(e) => handleCustomFieldChange(field.key, e.target.value)}
                            required={field.is_required}
                        />
                    </div>
                );
        }
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setLoading(true);

        try {
            // Clean custom_data - remove empty values
            const cleanedCustomData = {};
            for (const [key, value] of Object.entries(formData.custom_data)) {
                if (value !== '' && value !== null && value !== undefined) {
                    cleanedCustomData[key] = value;
                }
            }

            const payload = {
                type: formData.type,
                amount: parseFloat(formData.amount),
                occurred_at: formData.occurred_at + 'T00:00:00',
                category_id: formData.category_id || null,
                note: formData.note || null,
                product_name: formData.product_name || null,
                channel: formData.channel || null,
                custom_data: Object.keys(cleanedCustomData).length > 0 ? cleanedCustomData : null,
            };

            await api.post('/transactions', payload);
            onSuccess();
            onClose();
        } catch (err) {
            setError(err.response?.data?.detail || err.message || 'Failed to create transaction');
        } finally {
            setLoading(false);
        }
    };

    // Get fields to show in form
    const formFields = customFields.filter(f => f.show_in_form);

    return (
        <div
            style={{
                position: 'fixed',
                inset: 0,
                background: 'rgba(0,0,0,0.5)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                zIndex: 1000,
            }}
            onClick={onClose}
        >
            <div
                style={{
                    background: 'white',
                    borderRadius: 'var(--border-radius-lg)',
                    padding: '32px',
                    width: '100%',
                    maxWidth: '500px',
                    boxShadow: 'var(--shadow-xl)',
                    maxHeight: '90vh',
                    overflowY: 'auto',
                }}
                onClick={(e) => e.stopPropagation()}
            >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                    <h2>Add Transaction</h2>
                    <button onClick={onClose} style={{ background: 'none', border: 'none', cursor: 'pointer', padding: '8px' }}>
                        <X size={20} />
                    </button>
                </div>

                {error && (
                    <div style={{ background: '#fee2e2', color: '#dc2626', padding: '12px', borderRadius: '8px', marginBottom: '16px' }}>
                        {error}
                    </div>
                )}

                <form onSubmit={handleSubmit}>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                        {/* Type */}
                        <div>
                            <label style={{ display: 'block', marginBottom: '6px', fontWeight: '500' }}>Type *</label>
                            <div style={{ display: 'flex', gap: '8px' }}>
                                <button
                                    type="button"
                                    className={`btn ${formData.type === 'income' ? 'btn-primary' : 'btn-secondary'}`}
                                    onClick={() => setFormData({ ...formData, type: 'income' })}
                                    style={{ flex: 1 }}
                                >
                                    Income
                                </button>
                                <button
                                    type="button"
                                    className={`btn ${formData.type === 'expense' ? 'btn-primary' : 'btn-secondary'}`}
                                    onClick={() => setFormData({ ...formData, type: 'expense' })}
                                    style={{ flex: 1 }}
                                >
                                    Expense
                                </button>
                            </div>
                        </div>

                        {/* Amount */}
                        <div>
                            <label style={{ display: 'block', marginBottom: '6px', fontWeight: '500' }}>Amount (฿) *</label>
                            <input
                                type="number"
                                className="input"
                                value={formData.amount}
                                onChange={(e) => setFormData({ ...formData, amount: e.target.value })}
                                placeholder="0.00"
                                step="0.01"
                                min="0"
                                required
                            />
                        </div>

                        {/* Date */}
                        <div>
                            <label style={{ display: 'block', marginBottom: '6px', fontWeight: '500' }}>Date *</label>
                            <input
                                type="date"
                                className="input"
                                value={formData.occurred_at}
                                onChange={(e) => setFormData({ ...formData, occurred_at: e.target.value })}
                                required
                            />
                        </div>

                        {/* Category */}
                        <div>
                            <label style={{ display: 'block', marginBottom: '6px', fontWeight: '500' }}>Category</label>
                            <select
                                className="input"
                                value={formData.category_id}
                                onChange={(e) => setFormData({ ...formData, category_id: e.target.value })}
                            >
                                <option value="">-- Select Category --</option>
                                {categories
                                    .filter((c) => c.type === formData.type)
                                    .map((c) => (
                                        <option key={c.id} value={c.id}>
                                            {c.name}
                                        </option>
                                    ))}
                            </select>
                        </div>

                        {/* Product Name (for income) */}
                        {formData.type === 'income' && (
                            <div>
                                <label style={{ display: 'block', marginBottom: '6px', fontWeight: '500' }}>
                                    Product Name
                                    <span style={{ fontWeight: 'normal', color: 'var(--text-muted)', marginLeft: '8px' }}>
                                        (for Top Products analysis)
                                    </span>
                                </label>
                                <input
                                    type="text"
                                    className="input"
                                    value={formData.product_name}
                                    onChange={(e) => setFormData({ ...formData, product_name: e.target.value })}
                                    placeholder="e.g. Coffee Latte, Cappuccino"
                                />
                            </div>
                        )}

                        {/* Description */}
                        <div>
                            <label style={{ display: 'block', marginBottom: '6px', fontWeight: '500' }}>Description</label>
                            <input
                                type="text"
                                className="input"
                                value={formData.note}
                                onChange={(e) => setFormData({ ...formData, note: e.target.value })}
                                placeholder="Transaction description"
                            />
                        </div>

                        {/* Channel */}
                        <div>
                            <label style={{ display: 'block', marginBottom: '6px', fontWeight: '500' }}>Channel</label>
                            <input
                                type="text"
                                className="input"
                                value={formData.channel}
                                onChange={(e) => setFormData({ ...formData, channel: e.target.value })}
                                placeholder="e.g. Cash, Bank Transfer, GrabFood"
                            />
                        </div>

                        {/* Custom Fields Section */}
                        {formFields.length > 0 && (
                            <>
                                <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: '16px', marginTop: '8px' }}>
                                    <h4 style={{ margin: 0, color: 'var(--text-muted)', fontSize: '14px', marginBottom: '12px' }}>
                                        Custom Fields
                                    </h4>
                                </div>
                                {formFields.map(renderCustomField)}
                            </>
                        )}
                    </div>

                    <div style={{ display: 'flex', gap: '12px', marginTop: '24px' }}>
                        <button type="button" className="btn btn-secondary" style={{ flex: 1 }} onClick={onClose}>
                            Cancel
                        </button>
                        <button type="submit" className="btn btn-primary" style={{ flex: 1 }} disabled={loading}>
                            {loading ? 'Saving...' : 'Add Transaction'}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
}

// Transaction Detail Modal
function TransactionModal({ transaction, onClose }) {
    if (!transaction) return null;

    return (
        <div
            style={{
                position: 'fixed',
                inset: 0,
                background: 'rgba(0,0,0,0.5)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                zIndex: 1000,
            }}
            onClick={onClose}
        >
            <div
                style={{
                    background: 'white',
                    borderRadius: 'var(--border-radius-lg)',
                    padding: '32px',
                    width: '100%',
                    maxWidth: '500px',
                    boxShadow: 'var(--shadow-xl)',
                }}
                onClick={(e) => e.stopPropagation()}
            >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                    <h2>Transaction Details</h2>
                    <button
                        onClick={onClose}
                        style={{
                            background: 'none',
                            border: 'none',
                            cursor: 'pointer',
                            padding: '8px',
                            borderRadius: '8px',
                        }}
                    >
                        <X size={20} />
                    </button>
                </div>

                <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '12px', background: 'var(--bg-primary)', borderRadius: '8px' }}>
                        <span style={{ color: 'var(--text-secondary)' }}>Date</span>
                        <span style={{ fontWeight: '500' }}>{formatDate(transaction.occurred_at)}</span>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '12px', background: 'var(--bg-primary)', borderRadius: '8px' }}>
                        <span style={{ color: 'var(--text-secondary)' }}>Type</span>
                        <span className={`badge ${transaction.type === 'income' ? 'badge-income' : 'badge-expense'}`}>
                            {transaction.type}
                        </span>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '12px', background: 'var(--bg-primary)', borderRadius: '8px' }}>
                        <span style={{ color: 'var(--text-secondary)' }}>Amount</span>
                        <span style={{ fontWeight: '700', fontSize: '1.25rem', color: transaction.type === 'income' ? '#10b981' : '#ef4444' }}>
                            {transaction.type === 'income' ? '+' : '-'}{formatCurrency(transaction.amount)}
                        </span>
                    </div>

                    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '12px', background: 'var(--bg-primary)', borderRadius: '8px' }}>
                        <span style={{ color: 'var(--text-secondary)' }}>Category</span>
                        <span style={{ fontWeight: '500' }}>{transaction.category_name || 'Uncategorized'}</span>
                    </div>

                    {transaction.product_name && (
                        <div style={{ display: 'flex', justifyContent: 'space-between', padding: '12px', background: 'var(--bg-primary)', borderRadius: '8px' }}>
                            <span style={{ color: 'var(--text-secondary)' }}>Product</span>
                            <span style={{ fontWeight: '500' }}>{transaction.product_name}</span>
                        </div>
                    )}

                    {transaction.note && (
                        <div style={{ padding: '12px', background: 'var(--bg-primary)', borderRadius: '8px' }}>
                            <div style={{ color: 'var(--text-secondary)', marginBottom: '4px' }}>Description</div>
                            <div style={{ fontWeight: '500' }}>{transaction.note}</div>
                        </div>
                    )}

                    {transaction.channel && (
                        <div style={{ display: 'flex', justifyContent: 'space-between', padding: '12px', background: 'var(--bg-primary)', borderRadius: '8px' }}>
                            <span style={{ color: 'var(--text-secondary)' }}>Channel</span>
                            <span style={{ fontWeight: '500' }}>{transaction.channel}</span>
                        </div>
                    )}
                </div>

                <div style={{ display: 'flex', gap: '12px', marginTop: '24px' }}>
                    <button className="btn btn-secondary" style={{ flex: 1 }} onClick={onClose}>
                        Close
                    </button>
                </div>
            </div>
        </div>
    );
}

export default function TransactionsPage() {
    const [transactions, setTransactions] = useState([]);
    const [categories, setCategories] = useState([]);
    const [loading, setLoading] = useState(false);
    const [filter, setFilter] = useState('all');
    const [search, setSearch] = useState('');
    const [selectedTransaction, setSelectedTransaction] = useState(null);
    const [showAddModal, setShowAddModal] = useState(false);
    const [page, setPage] = useState(1);
    const [pageSize, setPageSize] = useState(50);
    const [total, setTotal] = useState(0);
    const [selectedIds, setSelectedIds] = useState(new Set());
    const [bulkDeleting, setBulkDeleting] = useState(false);

    useEffect(() => {
        loadTransactions();
        loadCategories();
    }, [page, pageSize]);

    const loadTransactions = async () => {
        try {
            setLoading(true);
            const res = await api.get(`/transactions?page=${page}&page_size=${pageSize}`);
            setTransactions(res.data.items || []);
            setTotal(res.data.total || 0);
        } catch (err) {
            console.error('Failed to load transactions:', err);
            setTransactions([]);
        } finally {
            setLoading(false);
        }
    };

    const loadCategories = async () => {
        try {
            const res = await api.get('/categories');
            // API returns {items: [...], total: ...}
            setCategories(res.data.items || []);
        } catch (err) {
            console.error('Failed to load categories:', err);
            setCategories([]);
        }
    };

    const filteredTransactions = transactions.filter((t) => {
        if (filter !== 'all' && t.type !== filter) return false;
        if (search && !t.note?.toLowerCase().includes(search.toLowerCase())) return false;
        return true;
    });

    const deleteTransaction = async (id) => {
        if (!confirm('คุณแน่ใจหรือไม่ว่าต้องการลบรายการนี้?')) return;

        try {
            await api.delete(`/transactions/${id}`);
            setSelectedIds(prev => { const next = new Set(prev); next.delete(id); return next; });
            loadTransactions();
        } catch (err) {
            alert('ไม่สามารถลบได้: ' + (err.response?.data?.detail || err.message));
        }
    };

    const toggleSelect = (id) => {
        setSelectedIds(prev => {
            const next = new Set(prev);
            if (next.has(id)) next.delete(id);
            else next.add(id);
            return next;
        });
    };

    const toggleSelectAll = () => {
        if (selectedIds.size === filteredTransactions.length) {
            setSelectedIds(new Set());
        } else {
            setSelectedIds(new Set(filteredTransactions.map(t => t.id)));
        }
    };

    const bulkDelete = async () => {
        if (selectedIds.size === 0) return;
        if (!confirm(`คุณแน่ใจหรือไม่ว่าต้องการลบ ${selectedIds.size} รายการ?`)) return;

        setBulkDeleting(true);
        try {
            const res = await api.post('/transactions/bulk-delete', {
                ids: Array.from(selectedIds),
            });
            alert(`ลบสำเร็จ ${res.data.deleted} รายการ`);
            setSelectedIds(new Set());
            loadTransactions();
        } catch (err) {
            alert('ไม่สามารถลบได้: ' + (err.response?.data?.detail || err.message));
        } finally {
            setBulkDeleting(false);
        }
    };

    return (
        <div>
            <div className="page-header">
                <h1>Transactions</h1>
                <div className="header-actions">
                    {selectedIds.size > 0 && (
                        <button
                            className="btn"
                            onClick={bulkDelete}
                            disabled={bulkDeleting}
                            style={{
                                background: '#ef4444',
                                color: 'white',
                                display: 'flex',
                                alignItems: 'center',
                                gap: '6px',
                            }}
                        >
                            <Trash2 size={18} />
                            {bulkDeleting ? 'กำลังลบ...' : `ลบ ${selectedIds.size} รายการ`}
                        </button>
                    )}
                    <button className="btn btn-secondary">
                        <Download size={18} /> Export
                    </button>
                    <button className="btn btn-primary" onClick={() => setShowAddModal(true)}>
                        <Plus size={18} /> Add Transaction
                    </button>
                </div>
            </div>

            {/* Filters */}
            <div className="card" style={{ marginBottom: '24px' }}>
                <div style={{ display: 'flex', gap: '16px', alignItems: 'center', flexWrap: 'wrap' }}>
                    <div style={{ flex: 1, minWidth: '200px' }}>
                        <div style={{ position: 'relative' }}>
                            <Search size={18} style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                            <input
                                type="text"
                                className="input"
                                placeholder="Search transactions..."
                                value={search}
                                onChange={(e) => setSearch(e.target.value)}
                                style={{ paddingLeft: '40px' }}
                            />
                        </div>
                    </div>
                    <div style={{ display: 'flex', gap: '8px' }}>
                        {['all', 'income', 'expense'].map((f) => (
                            <button
                                key={f}
                                className={`btn ${filter === f ? 'btn-primary' : 'btn-secondary'}`}
                                onClick={() => setFilter(f)}
                                style={{ textTransform: 'capitalize' }}
                            >
                                {f === 'all' ? 'All' : f}
                            </button>
                        ))}
                    </div>
                </div>
            </div>

            {/* Table */}
            <div className="table-container">
                <table className="table">
                    <thead>
                        <tr>
                            <th style={{ width: '40px', textAlign: 'center' }}>
                                <input
                                    type="checkbox"
                                    checked={filteredTransactions.length > 0 && selectedIds.size === filteredTransactions.length}
                                    onChange={toggleSelectAll}
                                    style={{ cursor: 'pointer', width: '16px', height: '16px' }}
                                    title="เลือกทั้งหมด"
                                />
                            </th>
                            <th>Date</th>
                            <th>Description</th>
                            <th>Product</th>
                            <th>Category</th>
                            <th>Type</th>
                            <th style={{ textAlign: 'right' }}>Amount</th>
                            <th style={{ textAlign: 'center' }}>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {filteredTransactions.length === 0 ? (
                            <tr>
                                <td colSpan={8} style={{ textAlign: 'center', padding: '48px', color: 'var(--text-muted)' }}>
                                    {loading ? 'Loading...' : 'No transactions found. Click "Add Transaction" to create one.'}
                                </td>
                            </tr>
                        ) : (
                            filteredTransactions.map((t) => (
                                <tr key={t.id} style={{ cursor: 'pointer', background: selectedIds.has(t.id) ? 'rgba(99, 102, 241, 0.08)' : undefined }} onClick={() => setSelectedTransaction(t)}>
                                    <td style={{ textAlign: 'center' }} onClick={(e) => e.stopPropagation()}>
                                        <input
                                            type="checkbox"
                                            checked={selectedIds.has(t.id)}
                                            onChange={() => toggleSelect(t.id)}
                                            style={{ cursor: 'pointer', width: '16px', height: '16px' }}
                                        />
                                    </td>
                                    <td>{formatDate(t.occurred_at)}</td>
                                    <td style={{ fontWeight: '500' }}>{t.note || '-'}</td>
                                    <td>{t.product_name || '-'}</td>
                                    <td>
                                        <span style={{
                                            padding: '4px 10px',
                                            background: 'var(--bg-primary)',
                                            borderRadius: '6px',
                                            fontSize: '0.75rem',
                                        }}>
                                            {t.category_name || 'Uncategorized'}
                                        </span>
                                    </td>
                                    <td>
                                        <span className={`badge ${t.type === 'income' ? 'badge-income' : 'badge-expense'}`}>
                                            {t.type}
                                        </span>
                                    </td>
                                    <td style={{
                                        textAlign: 'right',
                                        fontWeight: '600',
                                        color: t.type === 'income' ? '#10b981' : '#ef4444',
                                    }}>
                                        {t.type === 'income' ? '+' : '-'}{formatCurrency(t.amount)}
                                    </td>
                                    <td style={{ textAlign: 'center' }} onClick={(e) => e.stopPropagation()}>
                                        <button
                                            onClick={() => setSelectedTransaction(t)}
                                            style={{
                                                background: 'none',
                                                border: 'none',
                                                cursor: 'pointer',
                                                padding: '4px',
                                                color: 'var(--primary)',
                                            }}
                                            title="View details"
                                        >
                                            <Eye size={16} />
                                        </button>
                                        <button style={{
                                            background: 'none',
                                            border: 'none',
                                            cursor: 'pointer',
                                            padding: '4px',
                                            color: 'var(--text-secondary)',
                                        }}>
                                            <Edit size={16} />
                                        </button>
                                        <button
                                            onClick={(e) => { e.stopPropagation(); deleteTransaction(t.id); }}
                                            style={{
                                                background: 'none',
                                                border: 'none',
                                                cursor: 'pointer',
                                                padding: '4px',
                                                color: 'var(--danger)',
                                            }}>
                                            <Trash2 size={16} />
                                        </button>
                                    </td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </div>

            {/* Pagination */}
            <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginTop: '16px',
                padding: '16px',
                background: 'var(--bg-card)',
                borderRadius: 'var(--border-radius)',
            }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                    <span style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>
                        Showing {total > 0 ? ((page - 1) * pageSize) + 1 : 0} - {Math.min(page * pageSize, total)} of {total}
                    </span>
                </div>
                <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                        className="btn btn-secondary"
                        onClick={() => setPage(p => Math.max(1, p - 1))}
                        disabled={page <= 1}
                        style={{ padding: '8px 16px' }}
                    >
                        Previous
                    </button>
                    <span style={{ display: 'flex', alignItems: 'center', padding: '0 12px', fontWeight: '500' }}>
                        Page {page} of {Math.ceil(total / pageSize) || 1}
                    </span>
                    <button
                        className="btn btn-secondary"
                        onClick={() => setPage(p => p + 1)}
                        disabled={page >= Math.ceil(total / pageSize)}
                        style={{ padding: '8px 16px' }}
                    >
                        Next
                    </button>
                </div>
            </div>

            {/* Summary */}
            <div style={{
                display: 'flex',
                justifyContent: 'flex-end',
                gap: '24px',
                marginTop: '16px',
                padding: '16px',
                background: 'var(--bg-card)',
                borderRadius: 'var(--border-radius)',
            }}>
                <div>
                    <span style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>Total Income: </span>
                    <span style={{ color: '#10b981', fontWeight: '600' }}>
                        {formatCurrency(filteredTransactions.filter(t => t.type === 'income').reduce((sum, t) => sum + parseFloat(t.amount), 0))}
                    </span>
                </div>
                <div>
                    <span style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>Total Expense: </span>
                    <span style={{ color: '#ef4444', fontWeight: '600' }}>
                        {formatCurrency(filteredTransactions.filter(t => t.type === 'expense').reduce((sum, t) => sum + parseFloat(t.amount), 0))}
                    </span>
                </div>
            </div>

            {/* Transaction Detail Modal */}
            <TransactionModal
                transaction={selectedTransaction}
                onClose={() => setSelectedTransaction(null)}
            />

            {/* Add Transaction Modal */}
            {showAddModal && (
                <AddTransactionModal
                    onClose={() => setShowAddModal(false)}
                    onSuccess={loadTransactions}
                    categories={categories}
                />
            )}
        </div>
    );
}
