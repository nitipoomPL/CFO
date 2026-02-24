import { useState, useRef, useEffect } from 'react';
import { MessageCircle, X, Send, Bot, User, Sparkles, RefreshCw } from 'lucide-react';
import { api } from '../lib/auth';

// OpenRouter API configuration
const OPENROUTER_API_KEY = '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';
const MODEL = 'google/gemini-2.0-flash-001';

export default function AIChat() {
    const [isOpen, setIsOpen] = useState(false);

    // Default welcome message
    const defaultMessages = [
        {
            role: 'assistant',
            content: 'สวัสดีครับ! ผมเป็น ManageMate Assistant 🐶 พร้อมช่วยวิเคราะห์ข้อมูลทางการเงินของคุณ\n\nลองถามได้เลย เช่น:\n• "ถ้ากำไรเพิ่ม 5% จะเป็นยังไง?"\n• "ควรลดต้นทุนส่วนไหนเพื่อเพิ่มกำไร 15%?"\n• "สรุปสถานะการเงินตอนนี้"',
        },
    ];

    // Load messages from localStorage or use default
    const [messages, setMessages] = useState(() => {
        try {
            const saved = localStorage.getItem('ai_chat_messages');
            return saved ? JSON.parse(saved) : defaultMessages;
        } catch {
            return defaultMessages;
        }
    });
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const [financialData, setFinancialData] = useState(null);
    const [dataLoading, setDataLoading] = useState(false);
    const messagesEndRef = useRef(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    // Save messages to localStorage whenever they change
    useEffect(() => {
        localStorage.setItem('ai_chat_messages', JSON.stringify(messages));
        scrollToBottom();
    }, [messages]);

    // Fetch financial data from API when chat opens (always refresh)
    useEffect(() => {
        if (isOpen) {
            fetchFinancialData();
        }
    }, [isOpen]);

    const fetchFinancialData = async () => {
        setDataLoading(true);
        try {
            // Use backend KPI for accurate totals (same fix as Dashboard)
            const kpiRes = await api.get('/dashboard/kpi?start_date=2000-01-01&end_date=2099-12-31');
            const kpiData = kpiRes.data;

            // Fetch ALL transactions for AI context (not just 100)
            const transactionsRes = await api.get('/transactions?page_size=9999');
            const transactions = transactionsRes.data.items || [];

            // Calculate category breakdown from all transactions
            const categoryTotals = {};
            transactions.filter(t => t.type === 'expense').forEach(t => {
                const catName = t.category_name || 'Other';
                categoryTotals[catName] = (categoryTotals[catName] || 0) + parseFloat(t.amount);
            });

            const categoryData = Object.entries(categoryTotals).map(([name, value]) => ({
                name,
                value: Math.round(value),
            }));

            // Build product breakdown for AI
            const productTotals = {};
            transactions.forEach(t => {
                if (t.product_name) {
                    const key = t.product_name;
                    if (!productTotals[key]) productTotals[key] = { qty: 0, total: 0, type: t.type };
                    productTotals[key].qty += 1;
                    productTotals[key].total += parseFloat(t.amount);
                }
            });

            setFinancialData({
                kpi: {
                    total_income: parseFloat(kpiData.total_income) || 0,
                    total_expense: parseFloat(kpiData.total_expense) || 0,
                    total_profit: parseFloat(kpiData.total_profit) || 0,
                    transaction_count: kpiData.transaction_count || 0,
                },
                transactions,
                categoryData,
                productTotals,
            });
        } catch (err) {
            console.error('Failed to fetch financial data:', err);
            setFinancialData({ error: 'ไม่สามารถดึงข้อมูลได้ กรุณา login หรือตรวจสอบว่า backend รันอยู่' });
        } finally {
            setDataLoading(false);
        }
    };

    // Build context from financial data
    const buildContext = () => {
        if (!financialData) return 'กำลังโหลดข้อมูล...';
        if (financialData.error) return financialData.error;

        const { kpi, transactions, categoryData, productTotals } = financialData;

        if (kpi.transaction_count === 0) {
            return 'ยังไม่มีข้อมูลทางการเงินในระบบ ผู้ใช้ควร import ข้อมูลก่อน';
        }

        let context = `## ข้อมูลทางการเงินปัจจุบัน (ข้อมูลทั้งหมด)\n`;

        context += `\n### สรุป KPI\n`;
        context += `- รายได้รวม: ฿${kpi.total_income?.toLocaleString() || 0}\n`;
        context += `- รายจ่ายรวม: ฿${kpi.total_expense?.toLocaleString() || 0}\n`;
        context += `- กำไรสุทธิ: ฿${kpi.total_profit?.toLocaleString() || 0}\n`;
        context += `- จำนวนธุรกรรมทั้งหมด: ${kpi.transaction_count || 0} รายการ\n`;

        if (kpi.total_income > 0) {
            const profitMargin = ((kpi.total_profit / kpi.total_income) * 100).toFixed(1);
            context += `- อัตรากำไรสุทธิ: ${profitMargin}%\n`;
        }

        if (categoryData && categoryData.length > 0) {
            context += `\n### การแบ่งประเภทค่าใช้จ่าย (เรียงจากมากไปน้อย)\n`;
            const totalExpense = categoryData.reduce((sum, cat) => sum + cat.value, 0);
            const sortedCategories = [...categoryData].sort((a, b) => b.value - a.value);
            sortedCategories.forEach((cat, index) => {
                const percent = totalExpense > 0 ? ((cat.value / totalExpense) * 100).toFixed(1) : 0;
                const rank = index === 0 ? '🥇 ' : index === 1 ? '🥈 ' : index === 2 ? '🥉 ' : '';
                context += `- ${rank}${cat.name}: ฿${cat.value?.toLocaleString()} (${percent}%)\n`;
            });
        }

        // Product breakdown
        if (productTotals && Object.keys(productTotals).length > 0) {
            context += `\n### สินค้า/เมนู ทั้งหมด (${Object.keys(productTotals).length} รายการ)\n`;
            const sorted = Object.entries(productTotals).sort((a, b) => b[1].total - a[1].total);
            sorted.forEach(([name, data]) => {
                context += `- ${name}: ${data.qty} ครั้ง, ยอดรวม ฿${data.total.toLocaleString()} (${data.type})\n`;
            });
        }

        if (transactions && transactions.length > 0) {
            context += `\n### ธุรกรรมล่าสุด (${Math.min(20, transactions.length)} รายการจากทั้งหมด ${transactions.length})\n`;
            transactions.slice(0, 20).forEach(t => {
                context += `- ${t.occurred_at}: ${t.type === 'income' ? '+' : '-'}฿${parseFloat(t.amount).toLocaleString()} - ${t.product_name || t.note || t.category_name || 'ไม่ระบุ'}\n`;
            });
        }

        return context;
    };

    const sendMessage = async () => {
        if (!input.trim() || loading) return;

        const userMessage = input.trim();
        setInput('');
        setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
        setLoading(true);

        try {
            // Always refresh data before answering
            await fetchFinancialData();

            const context = buildContext();

            const systemPrompt = `คุณคือ ManageMate Assistant ผู้เชี่ยวชาญด้านการเงินและการวิเคราะห์ธุรกิจ
      
คุณมีข้อมูลทางการเงินดังนี้:
${context}

หน้าที่ของคุณ:
1. วิเคราะห์ข้อมูลทางการเงินและตอบคำถาม
2. ให้คำแนะนำเรื่องการลดต้นทุน เพิ่มกำไร
3. คำนวณและทำนายผลลัพธ์เมื่อมีการเปลี่ยนแปลงตัวเลข (เช่น ถ้าเพิ่มกำไร 5% จะได้เท่าไหร่)
4. วิเคราะห์ว่าควรลดต้นทุนส่วนไหนเพื่อเพิ่มกำไรตามเป้า
5. ให้คำแนะนำที่เป็นประโยชน์และปฏิบัติได้จริง

ตอบเป็นภาษาไทย กระชับ ชัดเจน ใช้ตัวเลขและข้อมูลที่มีประกอบ
ถ้าผู้ใช้ถามเรื่องที่ต้องคำนวณ ให้แสดงวิธีคิดและผลลัพธ์ชัดเจน`;

            const response = await fetch('https://openrouter.ai/api/v1/chat/completions', {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${OPENROUTER_API_KEY}`,
                    'Content-Type': 'application/json',
                    'HTTP-Referer': window.location.origin,
                    'X-Title': 'ManageMate Dashboard',
                },
                body: JSON.stringify({
                    model: MODEL,
                    messages: [
                        { role: 'system', content: systemPrompt },
                        ...messages.slice(-6).map(m => ({ role: m.role, content: m.content })),
                        { role: 'user', content: userMessage },
                    ],
                    max_tokens: 1000,
                    temperature: 0.7,
                }),
            });

            if (!response.ok) {
                throw new Error(`API Error: ${response.status}`);
            }

            const data = await response.json();
            const assistantMessage = data.choices?.[0]?.message?.content || 'ขออภัย ไม่สามารถประมวลผลได้';

            setMessages(prev => [...prev, { role: 'assistant', content: assistantMessage }]);
        } catch (error) {
            console.error('AI Chat error:', error);
            setMessages(prev => [...prev, {
                role: 'assistant',
                content: `❌ เกิดข้อผิดพลาด: ${error.message}\n\nกรุณาลองใหม่อีกครั้ง`,
            }]);
        } finally {
            setLoading(false);
        }
    };

    const handleKeyPress = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    };

    return (
        <>
            {/* Chat Toggle Button */}
            <button
                onClick={() => setIsOpen(!isOpen)}
                className="ai-chat-toggle"
                style={{
                    position: 'fixed',
                    bottom: '24px',
                    right: '24px',
                    width: '60px',
                    height: '60px',
                    borderRadius: '50%',
                    background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                    border: 'none',
                    color: 'white',
                    cursor: 'pointer',
                    boxShadow: '0 4px 20px rgba(102, 126, 234, 0.4)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    zIndex: 1000,
                    transition: 'all 0.3s ease',
                }}
            >
                {isOpen ? <X size={24} /> : <MessageCircle size={24} />}
            </button>

            {/* Chat Window */}
            {isOpen && (
                <div
                    style={{
                        position: 'fixed',
                        bottom: '100px',
                        right: '24px',
                        width: '400px',
                        maxWidth: 'calc(100vw - 48px)',
                        height: '500px',
                        maxHeight: 'calc(100vh - 150px)',
                        background: 'white',
                        borderRadius: '16px',
                        boxShadow: '0 10px 40px rgba(0,0,0,0.15)',
                        display: 'flex',
                        flexDirection: 'column',
                        zIndex: 999,
                        overflow: 'hidden',
                    }}
                >
                    {/* Header */}
                    <div
                        style={{
                            padding: '16px 20px',
                            background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                            color: 'white',
                            display: 'flex',
                            alignItems: 'center',
                            gap: '12px',
                        }}
                    >
                        <div style={{
                            width: '40px',
                            height: '40px',
                            borderRadius: '50%',
                            background: 'rgba(255,255,255,0.2)',
                            display: 'flex',
                            alignItems: 'center',
                            justifyContent: 'center',
                        }}>
                            <Sparkles size={20} />
                        </div>
                        <div style={{ flex: 1 }}>
                            <div style={{ fontWeight: '600', fontSize: '1rem', fontFamily: "'Nunito', sans-serif" }}><span style={{ color: 'white' }}>Manage</span><span style={{ color: '#a5f3b0' }}>Mate</span></div>
                            <div style={{ fontSize: '0.75rem', opacity: 0.9 }}>
                                {dataLoading ? 'กำลังโหลดข้อมูล...' :
                                    financialData?.kpi?.transaction_count > 0
                                        ? `พร้อมวิเคราะห์ ${financialData.kpi.transaction_count} รายการ`
                                        : 'ยังไม่มีข้อมูล'}
                            </div>
                        </div>
                        <button
                            onClick={fetchFinancialData}
                            disabled={dataLoading}
                            style={{
                                background: 'rgba(255,255,255,0.2)',
                                border: 'none',
                                borderRadius: '8px',
                                padding: '8px',
                                color: 'white',
                                cursor: 'pointer',
                            }}
                            title="รีเฟรชข้อมูล"
                        >
                            <RefreshCw size={16} className={dataLoading ? 'spin' : ''} />
                        </button>
                    </div>

                    {/* Data Status Banner */}
                    {financialData && financialData.kpi?.transaction_count === 0 && (
                        <div style={{
                            padding: '8px 16px',
                            background: '#fef3c7',
                            color: '#92400e',
                            fontSize: '0.75rem',
                            textAlign: 'center',
                        }}>
                            ⚠️ ยังไม่มีข้อมูลในระบบ กรุณา Import ข้อมูลก่อน
                        </div>
                    )}

                    {/* Messages */}
                    <div
                        style={{
                            flex: 1,
                            overflowY: 'auto',
                            padding: '16px',
                            display: 'flex',
                            flexDirection: 'column',
                            gap: '12px',
                            background: '#f8fafc',
                        }}
                    >
                        {messages.map((msg, i) => (
                            <div
                                key={i}
                                style={{
                                    display: 'flex',
                                    gap: '8px',
                                    flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
                                }}
                            >
                                <div
                                    style={{
                                        width: '32px',
                                        height: '32px',
                                        borderRadius: '50%',
                                        background: msg.role === 'user' ? '#10b981' : 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: 'center',
                                        color: 'white',
                                        flexShrink: 0,
                                    }}
                                >
                                    {msg.role === 'user' ? <User size={16} /> : <Bot size={16} />}
                                </div>
                                <div
                                    style={{
                                        maxWidth: '80%',
                                        padding: '12px 16px',
                                        borderRadius: msg.role === 'user' ? '16px 16px 4px 16px' : '16px 16px 16px 4px',
                                        background: msg.role === 'user' ? '#10b981' : 'white',
                                        color: msg.role === 'user' ? 'white' : '#1e293b',
                                        boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
                                        whiteSpace: 'pre-wrap',
                                        fontSize: '0.875rem',
                                        lineHeight: '1.5',
                                    }}
                                >
                                    {msg.content}
                                </div>
                            </div>
                        ))}
                        {loading && (
                            <div style={{ display: 'flex', gap: '8px' }}>
                                <div
                                    style={{
                                        width: '32px',
                                        height: '32px',
                                        borderRadius: '50%',
                                        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                                        display: 'flex',
                                        alignItems: 'center',
                                        justifyContent: 'center',
                                        color: 'white',
                                    }}
                                >
                                    <Bot size={16} />
                                </div>
                                <div
                                    style={{
                                        padding: '12px 16px',
                                        borderRadius: '16px 16px 16px 4px',
                                        background: 'white',
                                        boxShadow: '0 1px 3px rgba(0,0,0,0.1)',
                                    }}
                                >
                                    <div style={{ display: 'flex', gap: '4px' }}>
                                        <span className="typing-dot" style={{ animationDelay: '0s' }}>●</span>
                                        <span className="typing-dot" style={{ animationDelay: '0.2s' }}>●</span>
                                        <span className="typing-dot" style={{ animationDelay: '0.4s' }}>●</span>
                                    </div>
                                </div>
                            </div>
                        )}
                        <div ref={messagesEndRef} />
                    </div>

                    {/* Input */}
                    <div
                        style={{
                            padding: '12px 16px',
                            borderTop: '1px solid #e2e8f0',
                            background: 'white',
                            display: 'flex',
                            gap: '8px',
                        }}
                    >
                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            onKeyPress={handleKeyPress}
                            placeholder="พิมพ์คำถามของคุณ..."
                            disabled={loading}
                            style={{
                                flex: 1,
                                padding: '12px 16px',
                                borderRadius: '24px',
                                border: '1px solid #e2e8f0',
                                outline: 'none',
                                fontSize: '0.875rem',
                                transition: 'border-color 0.2s',
                            }}
                            onFocus={(e) => e.target.style.borderColor = '#667eea'}
                            onBlur={(e) => e.target.style.borderColor = '#e2e8f0'}
                        />
                        <button
                            onClick={sendMessage}
                            disabled={loading || !input.trim()}
                            style={{
                                width: '44px',
                                height: '44px',
                                borderRadius: '50%',
                                background: loading || !input.trim() ? '#e2e8f0' : 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                                border: 'none',
                                color: 'white',
                                cursor: loading || !input.trim() ? 'not-allowed' : 'pointer',
                                display: 'flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                            }}
                        >
                            <Send size={18} />
                        </button>
                    </div>
                </div>
            )}

            {/* Typing animation styles */}
            <style>{`
        .typing-dot {
          color: #667eea;
          animation: typing 1s infinite;
        }
        @keyframes typing {
          0%, 100% { opacity: 0.3; }
          50% { opacity: 1; }
        }
        .ai-chat-toggle:hover {
          transform: scale(1.1);
        }
        .spin {
          animation: spin 1s linear infinite;
        }
        @keyframes spin {
          to { transform: rotate(360deg); }
        }
      `}</style>
        </>
    );
}
