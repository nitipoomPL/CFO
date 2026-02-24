import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
    AreaChart,
    Area,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip,
    Legend,
    ResponsiveContainer,
    PieChart,
    Pie,
    Cell,
    BarChart,
    Bar,
} from 'recharts';
import {
    TrendingUp,
    TrendingDown,
    DollarSign,
    Receipt,
    AlertTriangle,
    ArrowUpRight,
    ArrowDownRight,
    RefreshCw,
    Package,
} from 'lucide-react';
import { api, formatCurrency, formatDate } from '../lib/auth';
import AIChat from '../components/AIChat';

// Colors for charts
const COLORS = ['#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#14b8a6'];

export default function DashboardPage() {
    const navigate = useNavigate();
    const [kpi, setKpi] = useState({
        total_income: 0,
        total_expense: 0,
        total_profit: 0,
        transaction_count: 0,
    });
    const [transactions, setTransactions] = useState([]);
    const [trendData, setTrendData] = useState([]);
    const [categoryData, setCategoryData] = useState([]);
    const [topProducts, setTopProducts] = useState({ items: [], has_data: false });
    const [alerts, setAlerts] = useState([]);
    const [loading, setLoading] = useState(true);
    const [chartPeriod, setChartPeriod] = useState('daily');
    const [allDailyData, setAllDailyData] = useState([]);

    useEffect(() => {
        loadDashboard();
    }, []);

    const loadDashboard = async () => {
        setLoading(true);

        // Load all data in parallel
        await Promise.all([
            loadKPI(),
            loadTransactions(),
            loadTopProducts(),
            loadExpenseBreakdown(),
            loadAlerts(),
        ]);

        setLoading(false);
    };

    const loadKPI = async () => {
        try {
            // Use backend KPI endpoint — calculates from ALL transactions, not just page_size
            const response = await api.get('/dashboard/kpi?start_date=2000-01-01&end_date=2099-12-31');
            const data = response.data;
            setKpi({
                total_income: parseFloat(data.total_income) || 0,
                total_expense: parseFloat(data.total_expense) || 0,
                total_profit: parseFloat(data.total_profit) || 0,
                transaction_count: data.transaction_count || 0,
            });

            // Store all daily data for aggregation
            if (data.daily_breakdown && data.daily_breakdown.length > 0) {
                const withData = data.daily_breakdown.filter(d => d.income > 0 || d.expense > 0);
                setAllDailyData(withData);

                // Default: show last 14 days
                const last14 = withData.slice(-14);
                const trend = last14.map(d => ({
                    date: new Date(d.date).toLocaleDateString('th-TH', { day: 'numeric', month: 'short' }),
                    income: parseFloat(d.income) || 0,
                    expense: parseFloat(d.expense) || 0,
                }));
                setTrendData(trend);
            }
        } catch (err) {
            console.log('KPI API error:', err.message);
        }
    };

    const loadTransactions = async () => {
        try {
            // Only fetch recent transactions for the list display
            const response = await api.get('/transactions?page_size=10');
            const items = response.data.items || [];
            setTransactions(items);
        } catch (err) {
            console.log('Transactions API error:', err.message);
        }
    };


    const loadTopProducts = async () => {
        try {
            const response = await api.get('/dashboard/top-products');
            setTopProducts(response.data);
        } catch (err) {
            console.log('Top products API error:', err.message);
            setTopProducts({ items: [], has_data: false });
        }
    };

    const loadExpenseBreakdown = async () => {
        try {
            const response = await api.get('/dashboard/expense-breakdown');
            const items = response.data.items || [];
            const pieData = items.map((item, i) => ({
                name: item.category.charAt(0).toUpperCase() + item.category.slice(1),
                value: Math.round(item.amount),
                color: COLORS[i % COLORS.length],
            }));
            setCategoryData(pieData);
        } catch (err) {
            console.log('Expense breakdown API error:', err.message);
        }
    };

    const loadAlerts = async () => {
        try {
            const response = await api.get('/alerts?status=active');
            setAlerts(response.data.items || []);
        } catch (err) {
            // No alerts available
        }
    };

    // Get recent 5 transactions for display
    const recentTransactions = transactions.slice(0, 5);

    // Aggregate data based on selected period
    const getChartData = (period) => {
        if (allDailyData.length === 0) return [];

        if (period === 'daily') {
            const last14 = allDailyData.slice(-14);
            return last14.map(d => ({
                date: new Date(d.date).toLocaleDateString('th-TH', { day: 'numeric', month: 'short' }),
                income: parseFloat(d.income) || 0,
                expense: parseFloat(d.expense) || 0,
            }));
        }

        if (period === 'monthly') {
            const monthMap = {};
            allDailyData.forEach(d => {
                const dt = new Date(d.date);
                const key = `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, '0')}`;
                const label = dt.toLocaleDateString('th-TH', { month: 'short', year: '2-digit' });
                if (!monthMap[key]) monthMap[key] = { date: label, income: 0, expense: 0 };
                monthMap[key].income += parseFloat(d.income) || 0;
                monthMap[key].expense += parseFloat(d.expense) || 0;
            });
            return Object.values(monthMap);
        }

        if (period === 'yearly') {
            const yearMap = {};
            allDailyData.forEach(d => {
                const year = new Date(d.date).getFullYear().toString();
                if (!yearMap[year]) yearMap[year] = { date: year, income: 0, expense: 0 };
                yearMap[year].income += parseFloat(d.income) || 0;
                yearMap[year].expense += parseFloat(d.expense) || 0;
            });
            return Object.values(yearMap);
        }

        return [];
    };

    const handlePeriodChange = (period) => {
        setChartPeriod(period);
        setTrendData(getChartData(period));
    };

    const periodLabels = {
        daily: 'รายวัน',
        monthly: 'รายเดือน',
        yearly: 'รายปี',
    };
    return (
        <div>
            <div className="page-header">
                <h1>Dashboard</h1>
                <div className="header-actions">
                    <button className="btn btn-secondary" onClick={loadDashboard} disabled={loading}>
                        <RefreshCw size={18} className={loading ? 'spin' : ''} /> Refresh
                    </button>
                    <button className="btn btn-primary" onClick={() => navigate('/import')}>+ Import Data</button>
                </div>
                <style>{`.spin { animation: spin 1s linear infinite; } @keyframes spin { to { transform: rotate(360deg); } }`}</style>
            </div>

            {/* Loading State */}
            {loading && (
                <div style={{ textAlign: 'center', padding: '24px', color: 'var(--text-secondary)' }}>
                    Loading dashboard data...
                </div>
            )}

            {/* KPI Cards */}
            <div className="kpi-grid">
                <div className="kpi-card">
                    <div className="kpi-icon income">
                        <TrendingUp size={24} />
                    </div>
                    <div className="kpi-content">
                        <h4>Total Income</h4>
                        <div className="kpi-value">{formatCurrency(kpi.total_income)}</div>
                        <div className="kpi-change positive">
                            <ArrowUpRight size={14} /> From all transactions
                        </div>
                    </div>
                </div>

                <div className="kpi-card">
                    <div className="kpi-icon expense">
                        <TrendingDown size={24} />
                    </div>
                    <div className="kpi-content">
                        <h4>Total Expense</h4>
                        <div className="kpi-value">{formatCurrency(kpi.total_expense)}</div>
                        <div className="kpi-change negative">
                            <ArrowDownRight size={14} /> From all transactions
                        </div>
                    </div>
                </div>

                <div className="kpi-card">
                    <div className="kpi-icon profit">
                        <DollarSign size={24} />
                    </div>
                    <div className="kpi-content">
                        <h4>Net Profit</h4>
                        <div className="kpi-value" style={{ color: kpi.total_profit >= 0 ? '#10b981' : '#ef4444' }}>
                            {formatCurrency(kpi.total_profit)}
                        </div>
                        <div className={`kpi-change ${kpi.total_profit >= 0 ? 'positive' : 'negative'}`}>
                            {kpi.total_profit >= 0 ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
                            {kpi.total_profit >= 0 ? 'Profit' : 'Loss'}
                        </div>
                    </div>
                </div>

                <div className="kpi-card">
                    <div className="kpi-icon transactions">
                        <Receipt size={24} />
                    </div>
                    <div className="kpi-content">
                        <h4>Transactions</h4>
                        <div className="kpi-value">{kpi.transaction_count}</div>
                        <div className="kpi-change positive">
                            <ArrowUpRight size={14} /> Total records
                        </div>
                    </div>
                </div>
            </div>

            {/* Charts Row */}
            <div className="charts-grid">
                {/* Revenue Trend */}
                <div className="chart-card">
                    <div className="chart-header">
                        <h3 className="chart-title">
                            {chartPeriod === 'daily' ? 'รายรับ-รายจ่าย รายวัน' : chartPeriod === 'monthly' ? 'รายรับ-รายจ่าย รายเดือน' : 'รายรับ-รายจ่าย รายปี'}
                        </h3>
                        <div style={{ display: 'flex', gap: '4px', background: '#f1f5f9', borderRadius: '10px', padding: '4px' }}>
                            {Object.entries(periodLabels).map(([key, label]) => (
                                <button
                                    key={key}
                                    onClick={() => handlePeriodChange(key)}
                                    style={{
                                        padding: '6px 16px',
                                        borderRadius: '8px',
                                        border: 'none',
                                        fontSize: '0.8rem',
                                        fontWeight: chartPeriod === key ? '600' : '400',
                                        background: chartPeriod === key ? 'white' : 'transparent',
                                        color: chartPeriod === key ? 'var(--primary)' : 'var(--text-secondary)',
                                        cursor: 'pointer',
                                        boxShadow: chartPeriod === key ? '0 1px 3px rgba(0,0,0,0.1)' : 'none',
                                        transition: 'all 0.2s ease',
                                    }}
                                >
                                    {label}
                                </button>
                            ))}
                        </div>
                    </div>
                    {trendData.length > 0 ? (
                        <ResponsiveContainer width="100%" height={300}>
                            <AreaChart data={trendData}>
                                <defs>
                                    <linearGradient id="incomeGradient" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#10b981" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                                    </linearGradient>
                                    <linearGradient id="expenseGradient" x1="0" y1="0" x2="0" y2="1">
                                        <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3} />
                                        <stop offset="95%" stopColor="#ef4444" stopOpacity={0} />
                                    </linearGradient>
                                </defs>
                                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                                <XAxis dataKey="date" stroke="#94a3b8" />
                                <YAxis stroke="#94a3b8" />
                                <Tooltip
                                    contentStyle={{
                                        background: '#fff',
                                        border: 'none',
                                        borderRadius: '8px',
                                        boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1)',
                                    }}
                                    formatter={(value) => formatCurrency(value)}
                                />
                                <Legend />
                                <Area
                                    type="monotone"
                                    dataKey="income"
                                    stroke="#10b981"
                                    fill="url(#incomeGradient)"
                                    strokeWidth={2}
                                    name="Income"
                                />
                                <Area
                                    type="monotone"
                                    dataKey="expense"
                                    stroke="#ef4444"
                                    fill="url(#expenseGradient)"
                                    strokeWidth={2}
                                    name="Expense"
                                />
                            </AreaChart>
                        </ResponsiveContainer>
                    ) : (
                        <div style={{ height: '300px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
                            No trend data available. Import some transactions to see the chart.
                        </div>
                    )}
                </div>

                {/* Expense Breakdown */}
                <div className="chart-card">
                    <div className="chart-header">
                        <h3 className="chart-title">Expense Breakdown</h3>
                    </div>
                    {categoryData.length > 0 ? (
                        <ResponsiveContainer width="100%" height={300}>
                            <PieChart>
                                <Pie
                                    data={categoryData}
                                    cx="50%"
                                    cy="50%"
                                    innerRadius={60}
                                    outerRadius={100}
                                    paddingAngle={5}
                                    dataKey="value"
                                    label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                                >
                                    {categoryData.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={entry.color} />
                                    ))}
                                </Pie>
                                <Tooltip formatter={(value) => formatCurrency(value)} />
                            </PieChart>
                        </ResponsiveContainer>
                    ) : (
                        <div style={{ height: '300px', display: 'flex', alignItems: 'center', justifyContent: 'center', color: 'var(--text-muted)' }}>
                            No expense data available
                        </div>
                    )}
                </div>
            </div>

            {/* Recent Transactions & Alerts */}
            <div className="charts-grid">
                <div className="chart-card">
                    <div className="chart-header">
                        <h3 className="chart-title">Recent Transactions</h3>
                        <button
                            className="btn btn-secondary"
                            style={{ padding: '6px 12px', fontSize: '0.75rem' }}
                            onClick={() => navigate('/transactions')}
                        >
                            View All
                        </button>
                    </div>
                    {recentTransactions.length > 0 ? (
                        <table className="table">
                            <thead>
                                <tr>
                                    <th>Date</th>
                                    <th>Description</th>
                                    <th>Product</th>
                                    <th>Amount</th>
                                </tr>
                            </thead>
                            <tbody>
                                {recentTransactions.map((t, i) => (
                                    <tr key={t.id || i}>
                                        <td>{formatDate(t.occurred_at)}</td>
                                        <td>{t.note || '-'}</td>
                                        <td>{t.product_name || '-'}</td>
                                        <td style={{ color: t.type === 'income' ? '#10b981' : '#ef4444', fontWeight: '600' }}>
                                            {t.type === 'income' ? '+' : '-'}{formatCurrency(t.amount)}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    ) : (
                        <div style={{ padding: '48px', textAlign: 'center', color: 'var(--text-muted)' }}>
                            No transactions yet. <a href="/import" style={{ color: 'var(--primary)' }}>Import some data</a>
                        </div>
                    )}
                </div>

                {/* Alerts */}
                <div className="chart-card">
                    <div className="chart-header">
                        <h3 className="chart-title">Active Alerts</h3>
                        <span className="badge badge-expense">{alerts.length} Active</span>
                    </div>
                    <div className="alert-list">
                        {alerts.length > 0 ? (
                            alerts.map((alert, i) => (
                                <div key={i} className={`alert-item ${alert.severity || 'info'}`}>
                                    <AlertTriangle size={20} style={{ color: alert.severity === 'critical' ? '#ef4444' : '#f97316' }} />
                                    <div>
                                        <div style={{ fontWeight: '500', fontSize: '0.875rem' }}>{alert.title}</div>
                                        <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>{alert.message}</div>
                                    </div>
                                </div>
                            ))
                        ) : (
                            <>
                                {kpi.total_expense > 50000 && (
                                    <div className="alert-item warning">
                                        <AlertTriangle size={20} style={{ color: '#f97316' }} />
                                        <div>
                                            <div style={{ fontWeight: '500', fontSize: '0.875rem' }}>High Expenses</div>
                                            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                                                Total expenses: {formatCurrency(kpi.total_expense)}
                                            </div>
                                        </div>
                                    </div>
                                )}
                                {kpi.total_profit < 0 && (
                                    <div className="alert-item critical">
                                        <AlertTriangle size={20} style={{ color: '#ef4444' }} />
                                        <div>
                                            <div style={{ fontWeight: '500', fontSize: '0.875rem' }}>Negative Profit</div>
                                            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                                                Current loss: {formatCurrency(Math.abs(kpi.total_profit))}
                                            </div>
                                        </div>
                                    </div>
                                )}
                                {kpi.transaction_count === 0 && (
                                    <div className="alert-item info">
                                        <AlertTriangle size={20} style={{ color: '#6366f1' }} />
                                        <div>
                                            <div style={{ fontWeight: '500', fontSize: '0.875rem' }}>No Data</div>
                                            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                                                Import transactions to see your financial data
                                            </div>
                                        </div>
                                    </div>
                                )}
                                {kpi.transaction_count > 0 && kpi.total_profit >= 0 && kpi.total_expense <= 50000 && (
                                    <div className="alert-item" style={{ borderColor: 'var(--secondary)' }}>
                                        <TrendingUp size={20} style={{ color: '#10b981' }} />
                                        <div>
                                            <div style={{ fontWeight: '500', fontSize: '0.875rem' }}>All Good!</div>
                                            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                                                No active alerts at this time
                                            </div>
                                        </div>
                                    </div>
                                )}
                            </>
                        )}
                    </div>
                </div>
            </div>

            {/* Top Products Section - Only shown if has_data is true */}
            {topProducts.has_data && (
                <div className="card" style={{ marginTop: '24px' }}>
                    <div className="chart-header">
                        <h3 className="chart-title">
                            <Package size={20} style={{ marginRight: '8px', verticalAlign: 'middle' }} />
                            Top Products
                        </h3>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                            Sales Performance
                        </span>
                    </div>

                    <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                        {topProducts.items.map((product, index) => (
                            <div key={index} style={{
                                display: 'grid',
                                gridTemplateColumns: '40px 1fr 2fr 80px',
                                alignItems: 'center',
                                gap: '16px',
                                padding: '12px 16px',
                                background: 'var(--bg-card-hover)',
                                borderRadius: '10px',
                                transition: 'all var(--transition-fast)',
                            }}>
                                <span style={{
                                    fontSize: '0.875rem',
                                    fontWeight: '600',
                                    color: 'var(--text-muted)',
                                }}>
                                    {String(index + 1).padStart(2, '0')}
                                </span>
                                <span style={{
                                    fontWeight: '500',
                                    color: 'var(--text-primary)',
                                    textTransform: 'capitalize',
                                }}>
                                    {product.product_name}
                                </span>
                                <div style={{
                                    height: '8px',
                                    background: 'var(--bg-primary)',
                                    borderRadius: '4px',
                                    overflow: 'hidden',
                                }}>
                                    <div style={{
                                        width: `${product.percentage}%`,
                                        height: '100%',
                                        background: COLORS[index % COLORS.length],
                                        borderRadius: '4px',
                                        transition: 'width 0.5s ease',
                                    }} />
                                </div>
                                <span style={{
                                    padding: '4px 12px',
                                    background: `${COLORS[index % COLORS.length]}20`,
                                    color: COLORS[index % COLORS.length],
                                    borderRadius: '20px',
                                    fontSize: '0.75rem',
                                    fontWeight: '600',
                                    textAlign: 'center',
                                }}>
                                    {product.percentage}%
                                </span>
                            </div>
                        ))}
                    </div>
                </div>
            )}

            {/* AI Chat Widget */}
            <AIChat />
        </div>
    );
}
