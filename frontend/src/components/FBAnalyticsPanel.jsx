import { useState, useEffect } from 'react';
import {
    TrendingUp,
    TrendingDown,
    DollarSign,
    Users,
    Utensils,
    Target,
    Star,
    AlertTriangle,
    Truck,
    Clock
} from 'lucide-react';
import { api, formatCurrency } from '../lib/auth';
import { useAuth } from '../lib/auth';

export default function FBAnalyticsPanel() {
    const { businessProfile } = useAuth();
    const [analytics, setAnalytics] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);

    const isRestaurant = businessProfile?.business_type === 'restaurant';

    useEffect(() => {
        loadAnalytics();
    }, []);

    const loadAnalytics = async () => {
        try {
            setLoading(true);
            const params = new URLSearchParams();
            if (isRestaurant) {
                params.append('include_menu_engineering', 'true');
                params.append('include_shift_analysis', 'true');
            }

            const response = await api.get(`/dashboard/fb-analytics?${params}`);
            setAnalytics(response.data);
            setError(null);
        } catch (err) {
            console.log('F&B analytics not available');
            setError('ไม่สามารถโหลดข้อมูลวิเคราะห์ได้');
        } finally {
            setLoading(false);
        }
    };

    if (loading) {
        return (
            <div className="card" style={{ textAlign: 'center', padding: '40px' }}>
                <div style={{ color: 'var(--text-muted)' }}>กำลังโหลดข้อมูลวิเคราะห์...</div>
            </div>
        );
    }

    if (error || !analytics) {
        return null; // Don't show if no F&B data
    }

    const getStatusColor = (status) => {
        switch (status) {
            case 'good': return '#10b981';
            case 'warning': return '#f59e0b';
            case 'critical': return '#ef4444';
            default: return 'var(--text-secondary)';
        }
    };

    const getStatusIcon = (status) => {
        return status === 'good' ? TrendingUp : status === 'critical' ? TrendingDown : AlertTriangle;
    };

    return (
        <div style={{ marginBottom: '24px' }}>
            {/* F&B Header */}
            <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: '12px',
                marginBottom: '16px'
            }}>
                <Utensils size={24} color="var(--primary)" />
                <h2 style={{ margin: 0 }}>
                    F&B Analytics
                </h2>
                <span style={{
                    fontSize: '0.75rem',
                    background: 'var(--bg-gradient-subtle)',
                    padding: '4px 12px',
                    borderRadius: '20px',
                    color: 'var(--text-secondary)'
                }}>
                    {isRestaurant ? '🍽️ Restaurant' : '☕ Cafe'}
                </span>
            </div>

            {/* Main F&B KPIs */}
            <div className="kpi-grid">
                {/* Food Cost % */}
                <div className="kpi-card">
                    <div className="kpi-icon" style={{
                        background: `linear-gradient(135deg, ${getStatusColor(analytics.food_cost.status)} 0%, ${getStatusColor(analytics.food_cost.status)}aa 100%)`
                    }}>
                        <DollarSign size={24} color="white" />
                    </div>
                    <div className="kpi-content">
                        <h4>Food Cost %</h4>
                        <div className="kpi-value" style={{ color: getStatusColor(analytics.food_cost.status) }}>
                            {analytics.food_cost.food_cost_percent}%
                        </div>
                        <div className="kpi-change" style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                            COGS: {formatCurrency(analytics.food_cost.cogs)}
                        </div>
                    </div>
                </div>

                {/* Gross Margin */}
                <div className="kpi-card">
                    <div className="kpi-icon" style={{
                        background: `linear-gradient(135deg, ${getStatusColor(analytics.gross_margin.status)} 0%, ${getStatusColor(analytics.gross_margin.status)}aa 100%)`
                    }}>
                        <TrendingUp size={24} color="white" />
                    </div>
                    <div className="kpi-content">
                        <h4>Gross Margin %</h4>
                        <div className="kpi-value" style={{ color: getStatusColor(analytics.gross_margin.status) }}>
                            {analytics.gross_margin.gross_margin_percent}%
                        </div>
                        <div className="kpi-change" style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                            กำไรขั้นต้น: {formatCurrency(analytics.gross_margin.gross_profit)}
                        </div>
                    </div>
                </div>

                {/* Labor % */}
                <div className="kpi-card">
                    <div className="kpi-icon" style={{
                        background: `linear-gradient(135deg, ${getStatusColor(analytics.labor.status)} 0%, ${getStatusColor(analytics.labor.status)}aa 100%)`
                    }}>
                        <Users size={24} color="white" />
                    </div>
                    <div className="kpi-content">
                        <h4>Labor Cost %</h4>
                        <div className="kpi-value" style={{ color: getStatusColor(analytics.labor.status) }}>
                            {analytics.labor.labor_percent}%
                        </div>
                        <div className="kpi-change" style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>
                            ค่าแรง: {formatCurrency(analytics.labor.labor_cost)}
                        </div>
                    </div>
                </div>

                {/* Break-even */}
                <div className="kpi-card">
                    <div className="kpi-icon" style={{
                        background: analytics.break_even.above_break_even
                            ? 'linear-gradient(135deg, #10b981 0%, #059669 100%)'
                            : 'linear-gradient(135deg, #ef4444 0%, #dc2626 100%)'
                    }}>
                        <Target size={24} color="white" />
                    </div>
                    <div className="kpi-content">
                        <h4>Break-even</h4>
                        <div className="kpi-value" style={{
                            fontSize: '1.25rem',
                            color: analytics.break_even.above_break_even ? '#10b981' : '#ef4444'
                        }}>
                            {formatCurrency(analytics.break_even.break_even_revenue)}
                        </div>
                        <div className="kpi-change" style={{
                            color: analytics.break_even.above_break_even ? '#10b981' : '#ef4444',
                            fontSize: '0.75rem'
                        }}>
                            {analytics.break_even.above_break_even
                                ? `✓ เกินจุดคุ้มทุน ${analytics.break_even.buffer_percent}%`
                                : '✗ ยังไม่ถึงจุดคุ้มทุน'}
                        </div>
                    </div>
                </div>
            </div>

            {/* Prime Cost (COGS + Labor) */}
            <div className="card" style={{ marginTop: '16px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                        <h4 style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '0.875rem' }}>
                            Prime Cost (Food + Labor)
                        </h4>
                        <div style={{
                            fontSize: '1.5rem',
                            fontWeight: '700',
                            color: analytics.cost_ratios.prime_cost_percent <= 60 ? '#10b981' :
                                analytics.cost_ratios.prime_cost_percent <= 70 ? '#f59e0b' : '#ef4444'
                        }}>
                            {analytics.cost_ratios.prime_cost_percent}%
                        </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>เป้าหมาย: ≤60%</div>
                        <div style={{
                            marginTop: '8px',
                            width: '200px',
                            height: '8px',
                            background: '#e5e7eb',
                            borderRadius: '4px',
                            overflow: 'hidden'
                        }}>
                            <div style={{
                                width: `${Math.min(analytics.cost_ratios.prime_cost_percent, 100)}%`,
                                height: '100%',
                                background: analytics.cost_ratios.prime_cost_percent <= 60
                                    ? 'linear-gradient(90deg, #10b981, #34d399)'
                                    : analytics.cost_ratios.prime_cost_percent <= 70
                                        ? 'linear-gradient(90deg, #f59e0b, #fbbf24)'
                                        : 'linear-gradient(90deg, #ef4444, #f87171)',
                                borderRadius: '4px',
                                transition: 'width 0.3s ease'
                            }} />
                        </div>
                    </div>
                </div>
            </div>

            {/* Menu Engineering (Restaurant only) */}
            {isRestaurant && analytics.menu_engineering && analytics.menu_engineering.length > 0 && (
                <div className="card" style={{ marginTop: '16px' }}>
                    <div className="chart-header">
                        <h3 className="chart-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <Star size={18} />
                            Menu Engineering
                        </h3>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px' }}>
                        {['star', 'plowhorse', 'puzzle', 'dog'].map(classification => {
                            const items = analytics.menu_engineering.filter(m => m.classification === classification);
                            const config = {
                                star: { label: 'Star ⭐', bg: '#dcfce7', color: '#16a34a', desc: 'High profit, High sales' },
                                plowhorse: { label: 'Plowhorse 🐴', bg: '#dbeafe', color: '#2563eb', desc: 'Low profit, High sales' },
                                puzzle: { label: 'Puzzle 🧩', bg: '#fef3c7', color: '#d97706', desc: 'High profit, Low sales' },
                                dog: { label: 'Dog 🐕', bg: '#fee2e2', color: '#dc2626', desc: 'Low profit, Low sales' }
                            }[classification];

                            return (
                                <div key={classification} style={{
                                    background: config.bg,
                                    borderRadius: '12px',
                                    padding: '16px'
                                }}>
                                    <div style={{
                                        fontSize: '0.875rem',
                                        fontWeight: '600',
                                        color: config.color,
                                        marginBottom: '4px'
                                    }}>
                                        {config.label}
                                    </div>
                                    <div style={{ fontSize: '0.7rem', color: config.color, opacity: 0.7, marginBottom: '8px' }}>
                                        {config.desc}
                                    </div>
                                    <div style={{ fontSize: '1.5rem', fontWeight: '700', color: config.color }}>
                                        {items.length}
                                    </div>
                                    <div style={{ fontSize: '0.7rem', color: config.color, marginTop: '4px' }}>
                                        {items.slice(0, 2).map(i => i.name).join(', ')}
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            )}

            {/* Shift Analysis (Restaurant only) */}
            {isRestaurant && analytics.shift_analysis && (
                <div className="card" style={{ marginTop: '16px' }}>
                    <div className="chart-header">
                        <h3 className="chart-title" style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                            <Clock size={18} />
                            ยอดขายตามกะ
                        </h3>
                    </div>

                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '16px' }}>
                        {Object.entries(analytics.shift_analysis.shifts).map(([num, data]) => (
                            <div key={num} style={{
                                padding: '16px',
                                background: parseInt(num) === analytics.shift_analysis.best_shift
                                    ? 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)'
                                    : 'var(--bg-card-hover)',
                                borderRadius: '12px',
                                color: parseInt(num) === analytics.shift_analysis.best_shift ? 'white' : 'inherit'
                            }}>
                                <div style={{ fontSize: '0.875rem', fontWeight: '600', marginBottom: '8px' }}>
                                    กะ{data.name} {parseInt(num) === analytics.shift_analysis.best_shift && '👑'}
                                </div>
                                <div style={{ fontSize: '1.25rem', fontWeight: '700' }}>
                                    {formatCurrency(data.revenue)}
                                </div>
                                <div style={{ fontSize: '0.75rem', opacity: 0.7 }}>
                                    {data.percent}% | {data.quantity} รายการ
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            )}
        </div>
    );
}
