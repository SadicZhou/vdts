import { useState, useRef, useEffect } from 'react';
import { Card, Input, Button, Space, Typography, Tag, Divider, message, Collapse } from 'antd';
import { SendOutlined, RobotOutlined, UserOutlined, ToolOutlined, SearchOutlined } from '@ant-design/icons';
import { chat } from '../../services/api';
import type { ChatMessage, ChatResponse } from '../../types';

export default function MedicationAssistant() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: '0',
      role: 'assistant',
      content: '您好！我是 VDTS 用药助手智能体。您可以向我咨询用药问题、药物相互作用、禁忌症等。请在描述问题时包含您的症状和正在服用的药物。',
      timestamp: new Date().toISOString(),
    },
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSend = async () => {
    if (!input.trim()) return;
    const userMsg: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await chat(input, 'patient_demo');
      const data: ChatResponse = res.data;
      const assistantMsg: ChatMessage = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: data.agent_response?.final_response || '抱歉，处理请求时遇到问题。',
        timestamp: new Date().toISOString(),
        toolResults: data.agent_response?.tool_results || [],
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch {
      message.error('服务连接失败，请检查后端服务是否启动');
      setMessages((prev) => [
        ...prev,
        { id: (Date.now() + 1).toString(), role: 'assistant', content: '[系统提示] 无法连接到智能体服务，请确保后端服务已启动。', timestamp: new Date().toISOString() },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <Typography.Title level={3}>
        <RobotOutlined /> 用药助手智能体
      </Typography.Title>
      <Typography.Paragraph type="secondary">
        基于感知→决策→执行→学习闭环的智能用药管理
      </Typography.Paragraph>

      <Card
        style={{ height: 'calc(100vh - 280px)' }}
        bodyStyle={{ height: '100%', display: 'flex', flexDirection: 'column', padding: 0 }}
      >
        <div style={{ flex: 1, overflow: 'auto', padding: 16 }}>
          {messages.map((msg) => (
            <div key={msg.id} style={{ marginBottom: 16 }}>
              <Space align="start">
                {msg.role === 'user' ? (
                  <UserOutlined style={{ fontSize: 18, color: '#1677ff', marginTop: 4 }} />
                ) : (
                  <RobotOutlined style={{ fontSize: 18, color: '#52c41a', marginTop: 4 }} />
                )}
                <div>
                  <Typography.Text strong>
                    {msg.role === 'user' ? '您' : '用药助手'}
                  </Typography.Text>
                  <div style={{
                    background: msg.role === 'user' ? '#e6f4ff' : '#f6ffed',
                    padding: '10px 14px',
                    borderRadius: 8,
                    maxWidth: 600,
                    marginTop: 4,
                    whiteSpace: 'pre-wrap',
                  }}>
                    {msg.content}
                  </div>

                  {msg.toolResults && msg.toolResults.length > 0 && (
                    <Collapse
                      size="small"
                      style={{ marginTop: 8, maxWidth: 600 }}
                      items={[{
                        key: 'tools',
                        label: <span><ToolOutlined /> 工具调用 ({msg.toolResults.length})</span>,
                        children: (
                          <div>
                            {msg.toolResults.map((t, i) => (
                              <div key={i} style={{ marginBottom: 8 }}>
                                <Tag color="blue">{t.tool}</Tag>
                                <pre style={{ fontSize: 12, background: '#f5f5f5', padding: 8, borderRadius: 4, overflow: 'auto' }}>
                                  {JSON.stringify(t.result, null, 2)}
                                </pre>
                              </div>
                            ))}
                          </div>
                        ),
                      }]}
                    />
                  )}
                </div>
              </Space>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        <Divider style={{ margin: 0 }} />
        <div style={{ padding: '12px 16px', display: 'flex', gap: 8 }}>
          <Input.TextArea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onPressEnter={(e) => { if (!e.shiftKey) { e.preventDefault(); handleSend(); } }}
            placeholder="描述您的症状和用药情况，例如：&#10;'我头痛，每天吃阿司匹林，有胃溃疡病史...'"
            autoSize={{ minRows: 1, maxRows: 4 }}
            disabled={loading}
          />
          <Button type="primary" icon={<SendOutlined />} onClick={handleSend} loading={loading} style={{ alignSelf: 'flex-end' }}>
            发送
          </Button>
        </div>
      </Card>

      <div style={{ marginTop: 12 }}>
        <Typography.Text type="secondary">
          示例问题：
        </Typography.Text>
        <Space wrap style={{ marginLeft: 8 }}>
          {['阿司匹林和布洛芬能一起吃吗？', '二甲双胍有什么副作用？', '高血压饮食需要注意什么？', '他汀类药物需要监测什么？'].map(q => (
            <Tag key={q} style={{ cursor: 'pointer' }} color="processing" onClick={() => setInput(q)}>
              <SearchOutlined /> {q}
            </Tag>
          ))}
        </Space>
      </div>
    </div>
  );
}
