import { useRef, useState, useEffect } from 'react';
import { Upload, FileSpreadsheet, Check, AlertCircle, Download, Eye, History, RotateCcw, Trash2, Zap, Lock, ChevronDown, ChevronUp } from 'lucide-react';
import { api, formatDate } from '../lib/auth';

/* ────────────────────────────── History Tab ────────────────────────────── */

function HistoryTab() {
    const [history, setHistory] = useState([]);
    const [loading, setLoading] = useState(false);
    const [rollingBack, setRollingBack] = useState(null);

    useEffect(() => { loadHistory(); }, []);

    const loadHistory = async () => {
        try {
            setLoading(true);
            const res = await api.get('/ingest/history');
            setHistory(res.data.items || []);
        } catch (err) {
            console.error(err);
        } finally {
            setLoading(false);
        }
    };

    const handleRollback = async (importId) => {
        if (!confirm('Are you sure you want to delete all transactions from this file? This cannot be undone.')) return;
        try {
            setRollingBack(importId);
            await api.delete(`/ingest/${importId}/rollback`);
            await loadHistory();
            alert('Import rolled back successfully.');
        } catch (err) {
            alert('Failed to rollback: ' + (err.response?.data?.detail || err.message));
        } finally {
            setRollingBack(null);
        }
    };

    return (
        <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                <h3>Import History</h3>
                <button className="btn btn-secondary" onClick={loadHistory} disabled={loading}>
                    <RotateCcw size={16} className={loading ? 'spin' : ''} /> Refresh
                </button>
            </div>
            <div className="table-container">
                <table className="table">
                    <thead>
                        <tr>
                            <th>Date</th>
                            <th>Filename</th>
                            <th>Status</th>
                            <th style={{ textAlign: 'right' }}>Rows</th>
                            <th style={{ textAlign: 'right' }}>Success</th>
                            <th style={{ textAlign: 'right' }}>Errors</th>
                            <th style={{ textAlign: 'center' }}>Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {history.length === 0 ? (
                            <tr>
                                <td colSpan={7} style={{ textAlign: 'center', padding: '32px', color: 'var(--text-muted)' }}>
                                    No import history found.
                                </td>
                            </tr>
                        ) : (
                            history.map((h) => (
                                <tr key={h.id} style={{ opacity: h.status === 'rolled_back' ? 0.6 : 1 }}>
                                    <td>{formatDate(h.created_at)}</td>
                                    <td style={{ fontWeight: '500' }}>{h.filename}</td>
                                    <td>
                                        <span className={`badge badge-${h.status === 'completed' ? 'income' : h.status === 'failed' ? 'expense' : h.status === 'rolled_back' ? 'neutral' : 'warning'}`}>
                                            {h.status === 'rolled_back' ? 'Rolled Back' : h.status}
                                        </span>
                                    </td>
                                    <td style={{ textAlign: 'right' }}>{h.total_rows}</td>
                                    <td style={{ textAlign: 'right', color: '#10b981' }}>{h.success_rows}</td>
                                    <td style={{ textAlign: 'right', color: '#ef4444' }}>{h.error_rows}</td>
                                    <td style={{ textAlign: 'center' }}>
                                        {h.status !== 'rolled_back' && h.success_rows > 0 && (
                                            <button
                                                className="btn btn-danger"
                                                style={{ padding: '4px 8px', fontSize: '0.75rem' }}
                                                onClick={() => handleRollback(h.id)}
                                                disabled={rollingBack === h.id}
                                            >
                                                {rollingBack === h.id ? '...' : 'Undo'}
                                            </button>
                                        )}
                                    </td>
                                </tr>
                            ))
                        )}
                    </tbody>
                </table>
            </div>
            <style>{`
                .badge-neutral { background: #f3f4f6; color: #6b7280; }
                .btn-danger { background: #fee2e2; color: #dc2626; border: none; }
                .btn-danger:hover { background: #fecaca; }
            `}</style>
        </div>
    );
}

/* ─────────────────────── Field definitions for mapping ─────────────────────── */

const FIELD_DEFINITIONS = {
    // Required
    date: { label: 'Date', schemaKey: 'occurred_at', required: true, group: 'required', icon: '📅' },
    amount: { label: 'Amount', schemaKey: 'amount', required: true, group: 'required', icon: '💰' },
    // Semi-required (optional with default)
    type: { label: 'Type (income/expense)', schemaKey: 'type', required: false, group: 'basic', icon: '🏷️', defaultNote: 'Default: income' },
    // Basic optional
    category: { label: 'Category', schemaKey: 'category', required: false, group: 'basic', icon: '📂' },
    note: { label: 'Note / Description', schemaKey: 'note', required: false, group: 'basic', icon: '📝' },
    channel: { label: 'Channel', schemaKey: 'channel', required: false, group: 'basic', icon: '📡' },
    // POS fields
    product_name: { label: 'Product / Menu', schemaKey: 'product_name', required: false, group: 'pos', icon: '🍽️' },
    qty: { label: 'Quantity', schemaKey: 'qty', required: false, group: 'pos', icon: '🔢' },
    unit_price: { label: 'Unit Price', schemaKey: 'unit_price', required: false, group: 'pos', icon: '💲' },
    discount: { label: 'Discount', schemaKey: 'discount', required: false, group: 'pos', icon: '🏷️' },
    receipt_no: { label: 'Receipt No', schemaKey: 'receipt_no', required: false, group: 'pos', icon: '🧾' },
    external_txn_id: { label: 'Transaction ID', schemaKey: 'external_txn_id', required: false, group: 'pos', icon: '🆔' },
    payment_method: { label: 'Payment Method', schemaKey: 'payment_method', required: false, group: 'pos', icon: '💳' },
    order_type: { label: 'Order Type', schemaKey: 'order_type', required: false, group: 'pos', icon: '📦' },
    cashier: { label: 'Cashier', schemaKey: 'cashier', required: false, group: 'pos', icon: '👤' },
    table_no: { label: 'Table No', schemaKey: 'table_no', required: false, group: 'pos', icon: '🪑' },
    cogs: { label: 'COGS', schemaKey: 'cogs', required: false, group: 'pos', icon: '📊' },
    gross_profit: { label: 'Gross Profit', schemaKey: 'gross_profit', required: false, group: 'pos', icon: '📈' },
};

// Reverse mapping: schema key → field key
const SCHEMA_TO_FIELD = {};
for (const [fieldKey, def] of Object.entries(FIELD_DEFINITIONS)) {
    SCHEMA_TO_FIELD[def.schemaKey] = fieldKey;
}


/* ─────────────────────────── Main Import Page ─────────────────────────── */

export default function ImportPage() {
    const [activeTab, setActiveTab] = useState('new');

    // New Import State
    const [file, setFile] = useState(null);
    const [fileId, setFileId] = useState(null);
    const [columns, setColumns] = useState([]);
    const [previewData, setPreviewData] = useState([]);
    const [mapping, setMapping] = useState({});
    const [isPosTemplate, setIsPosTemplate] = useState(false);
    const [step, setStep] = useState(1);
    const [uploading, setUploading] = useState(false);
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);
    const [showAdvanced, setShowAdvanced] = useState(false);
    const fileRef = useRef();

    /* ─── File upload handler ─── */
    const handleFileChange = async (e) => {
        const selectedFile = e.target.files[0];
        if (!selectedFile) return;

        setFile(selectedFile);
        setUploading(true);
        setError(null);

        try {
            // Upload to server — server handles all parsing (CSV & Excel)
            const formData = new FormData();
            formData.append('file', selectedFile);

            const token = localStorage.getItem('token');
            const res = await fetch('http://localhost:8000/api/v1/ingest/csv/upload', {
                method: 'POST',
                headers: token ? { 'Authorization': `Bearer ${token}` } : {},
                body: formData,
            });

            if (!res.ok) {
                const errorData = await res.json().catch(() => ({}));
                throw new Error(errorData.detail || `Server error: ${res.status}`);
            }

            const data = await res.json();
            setFileId(data.file_id);
            setColumns(data.columns || []);
            setPreviewData(data.preview_data || []);
            setIsPosTemplate(data.is_pos_template || false);

            // Build mapping from server's suggested_mapping
            const serverMapping = data.suggested_mapping || {};
            const autoMapping = {};

            // Convert server mapping (schema_key: source_col) → (field_key: source_col)
            for (const [schemaKey, sourceCol] of Object.entries(serverMapping)) {
                const fieldKey = SCHEMA_TO_FIELD[schemaKey];
                if (fieldKey) {
                    autoMapping[fieldKey] = sourceCol;
                }
            }

            setMapping(autoMapping);

            // Auto-show advanced if POS fields are detected
            if (data.is_pos_template) {
                setShowAdvanced(true);
            }

            setStep(2);
        } catch (err) {
            const errorMsg = err.message.includes('fetch')
                ? 'Cannot connect to backend. Please ensure API is running at http://localhost:8000'
                : `Upload failed: ${err.message}`;
            setError(errorMsg);
        } finally {
            setUploading(false);
        }
    };

    /* ─── Mapping change ─── */
    const handleMappingChange = (field, column) => {
        setMapping({ ...mapping, [field]: column || null });
    };

    /* ─── Import execution ─── */
    const handleImport = async () => {
        setUploading(true);
        setError(null);

        try {
            // Build column_mapping for API using schema keys
            const columnMapping = {};
            for (const [fieldKey, def] of Object.entries(FIELD_DEFINITIONS)) {
                const value = mapping[fieldKey];
                if (value) {
                    columnMapping[def.schemaKey] = value;
                } else if (def.required) {
                    columnMapping[def.schemaKey] = '';
                } else {
                    columnMapping[def.schemaKey] = null;
                }
            }

            if (fileId) {
                const res = await api.post('/ingest/csv/import', {
                    file_id: fileId,
                    column_mapping: columnMapping,
                });

                const msg = res.data.message;
                const match = msg?.match(/Imported (\d+) transactions\. (\d+) errors, (\d+) duplicates/);

                setResult({
                    success: true,
                    imported: match ? parseInt(match[1]) : (res.data.import_id ? 1 : 0),
                    skipped: match ? parseInt(match[3]) : 0,
                    errors: match ? parseInt(match[2]) : 0,
                    message: msg,
                    newProducts: msg?.match(/(\d+) new products/) ? parseInt(msg.match(/(\d+) new products/)[1]) : 0,
                });
            } else {
                setError('No file uploaded.');
                return;
            }
            setStep(3);
        } catch (err) {
            setResult({ success: false, error: err.response?.data?.detail || err.message });
            setStep(3);
        } finally {
            setUploading(false);
        }
    };

    /* ─── Template download ─── */
    const downloadTemplate = async (format) => {
        try {
            const res = await api.get(`/ingest/template?format=${format}`, { responseType: 'blob' });
            const url = window.URL.createObjectURL(new Blob([res.data]));
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `template.${format}`);
            document.body.appendChild(link);
            link.click();
            link.remove();
        } catch (err) {
            alert('Template download is available when connected to backend');
        }
    };

    /* ─── Reset ─── */
    const resetForm = () => {
        setStep(1);
        setFile(null);
        setFileId(null);
        setColumns([]);
        setPreviewData([]);
        setMapping({});
        setIsPosTemplate(false);
        setResult(null);
        setError(null);
        setShowAdvanced(false);
    };

    /* ─── Helper: get fields to display ─── */
    const getVisibleFields = () => {
        const required = Object.entries(FIELD_DEFINITIONS).filter(([_, d]) => d.required);
        const basic = Object.entries(FIELD_DEFINITIONS).filter(([_, d]) => d.group === 'basic');
        const pos = Object.entries(FIELD_DEFINITIONS).filter(([_, d]) => d.group === 'pos');

        // Always show required + basic
        // Show POS fields that are auto-mapped OR when showAdvanced is true
        const visiblePos = showAdvanced
            ? pos
            : pos.filter(([key]) => mapping[key]);

        return { required, basic, visiblePos };
    };

    const canImport = mapping.date && mapping.amount;
    const { required: reqFields, basic: basicFields, visiblePos: posFields } = getVisibleFields();
    const mappedCount = Object.values(mapping).filter(Boolean).length;
    const unmappedCols = columns.filter(c => !Object.values(mapping).includes(c));

    /* ─── Render ─── */
    return (
        <div>
            <div className="page-header">
                <h1>Import Data</h1>
                <div className="header-actions">
                    <button className="btn btn-secondary" onClick={() => downloadTemplate('csv')}>
                        <Download size={18} /> CSV Template
                    </button>
                    <button className="btn btn-secondary" onClick={() => downloadTemplate('xlsx')}>
                        <Download size={18} /> Excel Template
                    </button>
                </div>
            </div>

            {/* Tabs */}
            <div style={{ display: 'flex', gap: '8px', marginBottom: '24px', borderBottom: '1px solid var(--border-color)' }}>
                <button
                    onClick={() => setActiveTab('new')}
                    style={{
                        padding: '12px 24px', background: 'none', border: 'none',
                        borderBottom: activeTab === 'new' ? '2px solid var(--primary)' : '2px solid transparent',
                        color: activeTab === 'new' ? 'var(--primary)' : 'var(--text-secondary)',
                        fontWeight: '600', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '8px',
                    }}
                >
                    <Upload size={18} /> New Import
                </button>
                <button
                    onClick={() => setActiveTab('history')}
                    style={{
                        padding: '12px 24px', background: 'none', border: 'none',
                        borderBottom: activeTab === 'history' ? '2px solid var(--primary)' : '2px solid transparent',
                        color: activeTab === 'history' ? 'var(--primary)' : 'var(--text-secondary)',
                        fontWeight: '600', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '8px',
                    }}
                >
                    <History size={18} /> History
                </button>
            </div>

            {activeTab === 'history' ? (
                <HistoryTab />
            ) : (
                <>
                    {/* Steps */}
                    <div className="card" style={{ marginBottom: '24px' }}>
                        <div style={{ display: 'flex', justifyContent: 'center', gap: '48px' }}>
                            {[
                                { num: 1, label: 'Upload File' },
                                { num: 2, label: 'Map Columns' },
                                { num: 3, label: 'Complete' },
                            ].map((s) => (
                                <div key={s.num} style={{ display: 'flex', alignItems: 'center', gap: '12px', opacity: step >= s.num ? 1 : 0.4 }}>
                                    <div style={{
                                        width: '32px', height: '32px', borderRadius: '50%',
                                        background: step > s.num ? 'var(--secondary)' : step === s.num ? 'var(--primary)' : 'var(--border-color)',
                                        color: 'white', display: 'flex', alignItems: 'center', justifyContent: 'center',
                                        fontWeight: '600', fontSize: '0.875rem',
                                    }}>
                                        {step > s.num ? <Check size={16} /> : s.num}
                                    </div>
                                    <span style={{ fontWeight: step === s.num ? '600' : '400' }}>{s.label}</span>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Error Message */}
                    {error && (
                        <div style={{
                            background: '#fee2e2', color: '#dc2626', padding: '12px 16px',
                            borderRadius: '10px', marginBottom: '16px', display: 'flex', alignItems: 'center', gap: '8px',
                        }}>
                            <AlertCircle size={18} />{error}
                        </div>
                    )}

                    {/* Step 1: Upload */}
                    {step === 1 && (
                        <div className="card">
                            <div
                                onClick={() => fileRef.current?.click()}
                                style={{
                                    border: '2px dashed var(--border-color)', borderRadius: 'var(--border-radius)',
                                    padding: '64px', textAlign: 'center', cursor: 'pointer', transition: 'all 0.2s',
                                }}
                                onMouseOver={(e) => (e.currentTarget.style.borderColor = 'var(--primary)')}
                                onMouseOut={(e) => (e.currentTarget.style.borderColor = 'var(--border-color)')}
                            >
                                <input type="file" ref={fileRef} onChange={handleFileChange} accept=".csv,.xlsx,.xls" style={{ display: 'none' }} />
                                {uploading ? (
                                    <div style={{ color: 'var(--primary)' }}>
                                        <div className="spin-loader" style={{
                                            width: '32px', height: '32px', border: '3px solid var(--border-color)',
                                            borderTopColor: 'var(--primary)', borderRadius: '50%', margin: '0 auto 16px',
                                        }} />
                                        <p>Uploading & analyzing file...</p>
                                    </div>
                                ) : (
                                    <>
                                        <FileSpreadsheet size={48} style={{ color: 'var(--primary)', marginBottom: '16px' }} />
                                        <h3>Drop your file here or click to browse</h3>
                                        <p style={{ color: 'var(--text-secondary)', marginTop: '8px' }}>
                                            Supports CSV and Excel files (.csv, .xlsx, .xls)
                                        </p>
                                        <p style={{ color: 'var(--text-muted)', marginTop: '4px', fontSize: '0.8rem' }}>
                                            POS exports, bank statements, and custom formats — auto-detected
                                        </p>
                                    </>
                                )}
                            </div>
                        </div>
                    )}

                    {/* Step 2: Mapping */}
                    {step === 2 && (
                        <div className="card">
                            {/* Header */}
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '20px' }}>
                                <div>
                                    <h3>Map Columns</h3>
                                    <p style={{ color: 'var(--text-secondary)', marginTop: '4px', fontSize: '0.875rem' }}>
                                        File: {file?.name} • {columns.length} columns detected • {mappedCount} mapped
                                    </p>
                                </div>
                                {isPosTemplate && (
                                    <div style={{
                                        display: 'flex', alignItems: 'center', gap: '6px',
                                        background: 'linear-gradient(135deg, #dbeafe, #ede9fe)',
                                        padding: '6px 14px', borderRadius: '20px', fontSize: '0.8rem',
                                        fontWeight: '600', color: '#4f46e5',
                                    }}>
                                        <Zap size={14} /> POS Template Detected — Auto-mapped!
                                    </div>
                                )}
                            </div>

                            {/* Required fields */}
                            <div style={{ marginBottom: '20px' }}>
                                <div style={{ fontSize: '0.8rem', fontWeight: '600', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '10px' }}>
                                    🔒 Required
                                </div>
                                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                                    {reqFields.map(([key, def]) => (
                                        <FieldMapper key={key} fieldKey={key} def={def} mapping={mapping} columns={columns} onChange={handleMappingChange} />
                                    ))}
                                </div>
                            </div>

                            {/* Basic optional fields */}
                            <div style={{ marginBottom: '20px' }}>
                                <div style={{ fontSize: '0.8rem', fontWeight: '600', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '10px' }}>
                                    Optional
                                </div>
                                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                                    {basicFields.map(([key, def]) => (
                                        <FieldMapper key={key} fieldKey={key} def={def} mapping={mapping} columns={columns} onChange={handleMappingChange} />
                                    ))}
                                </div>
                            </div>

                            {/* POS / Advanced fields */}
                            <div style={{ marginBottom: '20px' }}>
                                <button
                                    onClick={() => setShowAdvanced(!showAdvanced)}
                                    style={{
                                        display: 'flex', alignItems: 'center', gap: '8px',
                                        background: 'none', border: 'none', cursor: 'pointer',
                                        fontSize: '0.8rem', fontWeight: '600', color: 'var(--primary)',
                                        padding: '4px 0', marginBottom: '10px',
                                    }}
                                >
                                    {showAdvanced ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                                    POS / Advanced Fields ({posFields.length} fields{!showAdvanced && posFields.length > 0 ? `, ${posFields.filter(([k]) => mapping[k]).length} mapped` : ''})
                                </button>

                                {(showAdvanced || posFields.length > 0) && (
                                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                                        {(showAdvanced
                                            ? Object.entries(FIELD_DEFINITIONS).filter(([_, d]) => d.group === 'pos')
                                            : posFields
                                        ).map(([key, def]) => (
                                            <FieldMapper key={key} fieldKey={key} def={def} mapping={mapping} columns={columns} onChange={handleMappingChange} />
                                        ))}
                                    </div>
                                )}
                            </div>

                            {/* Unmapped columns info */}
                            {unmappedCols.length > 0 && (
                                <div style={{
                                    background: 'var(--bg-primary)', padding: '12px 16px', borderRadius: '8px',
                                    marginBottom: '20px', fontSize: '0.8rem', color: 'var(--text-muted)',
                                }}>
                                    <strong>Unmapped columns:</strong> {unmappedCols.join(', ')}
                                    <span style={{ opacity: 0.7 }}> — these will be skipped during import</span>
                                </div>
                            )}

                            {/* Data Preview */}
                            {previewData.length > 0 && (
                                <div style={{ marginBottom: '24px' }}>
                                    <h4 style={{ marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '8px' }}>
                                        <Eye size={18} /> Data Preview (first {previewData.length} rows)
                                    </h4>
                                    <div style={{ overflowX: 'auto', maxHeight: '300px' }}>
                                        <table className="table" style={{ fontSize: '0.75rem' }}>
                                            <thead>
                                                <tr>
                                                    {columns.map((col, i) => {
                                                        const isMapped = Object.values(mapping).includes(col);
                                                        return (
                                                            <th key={i} style={{
                                                                whiteSpace: 'nowrap',
                                                                background: isMapped ? 'rgba(99, 102, 241, 0.1)' : undefined,
                                                                color: isMapped ? 'var(--primary)' : undefined,
                                                                position: 'sticky', top: 0,
                                                            }}>
                                                                {isMapped && '✓ '}{col}
                                                            </th>
                                                        );
                                                    })}
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {previewData.map((row, i) => (
                                                    <tr key={i}>
                                                        {columns.map((col, j) => (
                                                            <td key={j} style={{
                                                                whiteSpace: 'nowrap', maxWidth: '200px',
                                                                overflow: 'hidden', textOverflow: 'ellipsis',
                                                            }}>
                                                                {row[col] ?? ''}
                                                            </td>
                                                        ))}
                                                    </tr>
                                                ))}
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                            )}

                            {/* Actions */}
                            <div style={{ display: 'flex', gap: '12px', justifyContent: 'flex-end' }}>
                                <button className="btn btn-secondary" onClick={resetForm}>Back</button>
                                <button
                                    className="btn btn-primary"
                                    onClick={handleImport}
                                    disabled={uploading || !canImport}
                                    style={{ minWidth: '160px' }}
                                >
                                    {uploading ? 'Importing...' : `Import Data`}
                                </button>
                            </div>

                            {!canImport && (
                                <p style={{ textAlign: 'right', color: 'var(--danger)', fontSize: '0.8rem', marginTop: '8px' }}>
                                    Please map at least Date and Amount columns
                                </p>
                            )}
                        </div>
                    )}

                    {/* Step 3: Result */}
                    {step === 3 && result && (
                        <div className="card" style={{ textAlign: 'center' }}>
                            {result.success ? (
                                <>
                                    <div style={{
                                        width: '64px', height: '64px', borderRadius: '50%', background: '#dcfce7',
                                        display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 24px',
                                    }}>
                                        <Check size={32} style={{ color: '#16a34a' }} />
                                    </div>
                                    <h2>Import Complete!</h2>
                                    <p style={{ color: 'var(--text-secondary)', marginTop: '8px' }}>
                                        {result.message}
                                    </p>
                                    <div style={{
                                        display: 'flex', justifyContent: 'center', gap: '32px', marginTop: '24px',
                                        padding: '24px', background: 'var(--bg-primary)', borderRadius: 'var(--border-radius)',
                                    }}>
                                        <div>
                                            <div style={{ fontSize: '2rem', fontWeight: '700', color: 'var(--secondary)' }}>{result.imported}</div>
                                            <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Imported</div>
                                        </div>
                                        <div>
                                            <div style={{ fontSize: '2rem', fontWeight: '700', color: 'var(--warning)' }}>{result.skipped}</div>
                                            <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Duplicates</div>
                                        </div>
                                        <div>
                                            <div style={{ fontSize: '2rem', fontWeight: '700', color: 'var(--danger)' }}>{result.errors}</div>
                                            <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>Errors</div>
                                        </div>
                                    </div>
                                    {result.newProducts > 0 && (
                                        <p style={{ color: 'var(--primary)', marginTop: '12px', fontSize: '0.875rem' }}>
                                            🆕 {result.newProducts} new products detected
                                        </p>
                                    )}
                                    <button className="btn btn-primary" style={{ marginTop: '24px' }} onClick={resetForm}>
                                        Import Another File
                                    </button>
                                </>
                            ) : (
                                <>
                                    <AlertCircle size={48} style={{ color: 'var(--danger)', margin: '0 auto', display: 'block' }} />
                                    <h3 style={{ marginTop: '16px' }}>Import Failed</h3>
                                    <p style={{ color: 'var(--text-secondary)' }}>{result.error}</p>
                                    <button className="btn btn-secondary" style={{ marginTop: '24px' }} onClick={resetForm}>Try Again</button>
                                </>
                            )}
                        </div>
                    )}
                </>
            )}
            <style>{`
                .spin-loader { animation: spin 1s linear infinite; }
                @keyframes spin { to { transform: rotate(360deg); } }
            `}</style>
        </div>
    );
}


/* ───────────────────────── Field Mapper Component ───────────────────────── */

function FieldMapper({ fieldKey, def, mapping, columns, onChange }) {
    const value = mapping[fieldKey] || '';
    const isMapped = !!value;

    return (
        <div style={{
            display: 'flex', alignItems: 'center', gap: '10px',
            padding: '8px 12px', borderRadius: '8px',
            background: isMapped ? 'rgba(16, 185, 129, 0.05)' : 'transparent',
            border: `1px solid ${isMapped ? 'rgba(16, 185, 129, 0.2)' : 'transparent'}`,
            transition: 'all 0.2s',
        }}>
            <span style={{ fontSize: '1rem', width: '24px', textAlign: 'center' }}>{def.icon}</span>
            <label style={{
                width: '120px', fontWeight: '500', fontSize: '0.85rem',
                display: 'flex', alignItems: 'center', gap: '4px', flexShrink: 0,
            }}>
                {def.label}
                {def.required && <Lock size={12} style={{ color: 'var(--danger)', opacity: 0.7 }} />}
            </label>
            <select
                className="input"
                value={value}
                onChange={(e) => onChange(fieldKey, e.target.value)}
                style={{
                    flex: 1, fontSize: '0.85rem',
                    borderColor: def.required && !isMapped ? 'var(--danger)' : undefined,
                }}
            >
                <option value="">{def.defaultNote ? `-- ${def.defaultNote} --` : '-- Skip --'}</option>
                {columns.map((col) => (
                    <option key={col} value={col}>{col}</option>
                ))}
            </select>
            {isMapped && <Check size={16} style={{ color: 'var(--secondary)', flexShrink: 0 }} />}
        </div>
    );
}
