import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Coffee, UtensilsCrossed, ArrowRight, Building2 } from 'lucide-react';
import { api } from '../lib/auth';

export default function BusinessSetupPage() {
    const navigate = useNavigate();
    const [selectedType, setSelectedType] = useState(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');

    const businessTypes = [
        {
            id: 'cafe',
            icon: Coffee,
            title: 'คาเฟ่',
            subtitle: 'Cafe',
            description: 'ร้านกาแฟ เบเกอรี่ ร้านเครื่องดื่ม',
            features: [
                'Menu Management',
                'Food Cost %',
                'Margin Analytics',
                'Price Simulation',
                'Break-even Analysis'
            ],
            color: '#8B4513',
            gradient: 'linear-gradient(135deg, #8B4513 0%, #D2691E 100%)'
        },
        {
            id: 'restaurant',
            icon: UtensilsCrossed,
            title: 'ร้านอาหาร',
            subtitle: 'Restaurant',
            description: 'ร้านอาหารทั่วไป ฟู้ดเดลิเวอรี่',
            features: [
                'All Cafe Features',
                'Menu Engineering',
                'Shift Analytics',
                'Delivery Analysis',
                'Promo Analytics'
            ],
            color: '#DC2626',
            gradient: 'linear-gradient(135deg, #DC2626 0%, #F97316 100%)'
        }
    ];

    const handleSubmit = async () => {
        if (!selectedType) return;

        setLoading(true);
        setError('');

        try {
            await api.post('/business/setup', {
                business_type: selectedType
            });

            // Reload to get new business context
            window.location.href = '/';
        } catch (err) {
            setError(err.response?.data?.detail || 'Failed to setup business');
            setLoading(false);
        }
    };

    return (
        <div style={{
            minHeight: '100vh',
            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '24px',
        }}>
            <div style={{
                background: 'white',
                borderRadius: '24px',
                padding: '48px',
                maxWidth: '800px',
                width: '100%',
                boxShadow: '0 25px 50px -12px rgba(0, 0, 0, 0.25)',
            }}>
                {/* Header */}
                <div style={{ textAlign: 'center', marginBottom: '40px' }}>
                    <div style={{
                        width: '72px',
                        height: '72px',
                        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                        borderRadius: '18px',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        margin: '0 auto 20px',
                    }}>
                        <Building2 size={36} color="white" />
                    </div>
                    <h1 style={{ fontSize: '1.75rem', fontWeight: '700', marginBottom: '8px' }}>
                        เลือกประเภทธุรกิจ
                    </h1>
                    <p style={{ color: '#64748b', fontSize: '0.95rem' }}>
                        เลือกประเภทธุรกิจเพื่อปลดล็อคฟีเจอร์ที่เหมาะสม
                    </p>
                </div>

                {/* Business Type Cards */}
                <div style={{
                    display: 'grid',
                    gridTemplateColumns: 'repeat(2, 1fr)',
                    gap: '24px',
                    marginBottom: '32px',
                }}>
                    {businessTypes.map((type) => {
                        const Icon = type.icon;
                        const isSelected = selectedType === type.id;

                        return (
                            <button
                                key={type.id}
                                onClick={() => setSelectedType(type.id)}
                                style={{
                                    background: isSelected ? type.gradient : '#f8fafc',
                                    border: isSelected ? 'none' : '2px solid #e2e8f0',
                                    borderRadius: '16px',
                                    padding: '28px',
                                    cursor: 'pointer',
                                    textAlign: 'left',
                                    transition: 'all 0.3s ease',
                                    transform: isSelected ? 'scale(1.02)' : 'scale(1)',
                                    boxShadow: isSelected ? '0 10px 25px rgba(0,0,0,0.15)' : 'none',
                                }}
                            >
                                <div style={{
                                    width: '56px',
                                    height: '56px',
                                    background: isSelected ? 'rgba(255,255,255,0.2)' : type.gradient,
                                    borderRadius: '14px',
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'center',
                                    marginBottom: '16px',
                                }}>
                                    <Icon size={28} color={isSelected ? 'white' : 'white'} />
                                </div>

                                <h3 style={{
                                    fontSize: '1.25rem',
                                    fontWeight: '700',
                                    marginBottom: '4px',
                                    color: isSelected ? 'white' : '#1e293b',
                                }}>
                                    {type.title}
                                </h3>
                                <p style={{
                                    fontSize: '0.75rem',
                                    fontWeight: '600',
                                    marginBottom: '12px',
                                    color: isSelected ? 'rgba(255,255,255,0.8)' : '#64748b',
                                    textTransform: 'uppercase',
                                    letterSpacing: '0.05em',
                                }}>
                                    {type.subtitle}
                                </p>
                                <p style={{
                                    fontSize: '0.875rem',
                                    color: isSelected ? 'rgba(255,255,255,0.9)' : '#64748b',
                                    marginBottom: '16px',
                                }}>
                                    {type.description}
                                </p>

                                <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                                    {type.features.map((feature, idx) => (
                                        <div key={idx} style={{
                                            fontSize: '0.75rem',
                                            color: isSelected ? 'rgba(255,255,255,0.9)' : '#475569',
                                            display: 'flex',
                                            alignItems: 'center',
                                            gap: '6px',
                                        }}>
                                            <span style={{ color: isSelected ? '#22c55e' : '#10b981' }}>✓</span>
                                            {feature}
                                        </div>
                                    ))}
                                </div>
                            </button>
                        );
                    })}
                </div>

                {/* Error Message */}
                {error && (
                    <div style={{
                        background: '#fef2f2',
                        color: '#dc2626',
                        padding: '12px 16px',
                        borderRadius: '10px',
                        marginBottom: '20px',
                        fontSize: '0.875rem',
                    }}>
                        {error}
                    </div>
                )}

                {/* Submit Button */}
                <button
                    onClick={handleSubmit}
                    disabled={!selectedType || loading}
                    style={{
                        width: '100%',
                        padding: '16px 24px',
                        background: selectedType ? 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)' : '#e2e8f0',
                        color: selectedType ? 'white' : '#94a3b8',
                        border: 'none',
                        borderRadius: '12px',
                        fontSize: '1rem',
                        fontWeight: '600',
                        cursor: selectedType ? 'pointer' : 'not-allowed',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        gap: '8px',
                        transition: 'all 0.3s ease',
                        boxShadow: selectedType ? '0 4px 14px rgba(99, 102, 241, 0.4)' : 'none',
                    }}
                >
                    {loading ? 'กำลังตั้งค่า...' : 'เริ่มต้นใช้งาน'}
                    {!loading && <ArrowRight size={20} />}
                </button>
            </div>
        </div>
    );
}
