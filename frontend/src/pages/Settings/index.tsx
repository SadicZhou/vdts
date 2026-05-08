import { useState, useEffect } from 'react';
import { Card, Form, Input, Button, Typography, message, Spin, Space, Tag } from 'antd';
import { SettingOutlined, KeyOutlined, LinkOutlined, RobotOutlined, SaveOutlined } from '@ant-design/icons';
import { getLLMSettings, updateLLMSettings, healthCheck } from '../../services/api';

export default function Settings() {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [hasKey, setHasKey] = useState(false);

  useEffect(() => {
    getLLMSettings()
      .then((res) => {
        const data = res.data;
        setHasKey(data.has_api_key);
        form.setFieldsValue({
          api_key: data.has_api_key ? '••••••••••••••••' : '',
          base_url: data.base_url,
          model: data.model,
          embedding_model: data.embedding_model,
        });
      })
      .catch(() => message.error('无法加载 LLM 配置'))
      .finally(() => setLoading(false));
  }, [form]);

  const handleSave = async (values: { api_key: string; base_url: string; model: string; embedding_model: string }) => {
    setSaving(true);
    try {
      const payload: Record<string, string> = {
        base_url: values.base_url,
        model: values.model,
        embedding_model: values.embedding_model,
      };
      // 仅当用户修改了 API Key 时才发送
      if (values.api_key && values.api_key !== '••••••••••••••••') {
        payload.api_key = values.api_key;
      }

      const res = await updateLLMSettings(payload);
      if (res.data.status === 'ok') {
        setHasKey(true);
        form.setFieldsValue({ api_key: '••••••••••••••••' });
        message.success('LLM 配置已保存并生效');
      } else {
        message.error('保存失败：' + (res.data.message || '未知错误'));
      }
    } catch {
      message.error('保存失败，请检查后端服务');
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <div style={{ textAlign: 'center', paddingTop: 100 }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <div>
      <Typography.Title level={3}>
        <SettingOutlined /> LLM 模型配置
      </Typography.Title>
      <Typography.Paragraph type="secondary">
        配置大模型 API 连接参数，支持 OpenAI 兼容接口（OpenAI、Azure、本地模型等）
      </Typography.Paragraph>

      <Card style={{ maxWidth: 640 }}>
        <Form
          form={form}
          layout="vertical"
          onFinish={handleSave}
          initialValues={{
            api_key: '',
            base_url: 'https://api.openai.com/v1',
            model: 'gpt-4o-mini',
            embedding_model: 'text-embedding-3-small',
          }}
        >
          <Form.Item
            name="api_key"
            label={<span><KeyOutlined /> API Key</span>}
            extra={hasKey ? '已配置 API Key，如需更换请输入新的 Key' : '请输入 API Key'}
          >
            <Input.Password
              placeholder="sk-your-api-key"
              visibilityToggle
            />
          </Form.Item>

          <Form.Item
            name="base_url"
            label={<span><LinkOutlined /> Base URL</span>}
            extra="API 端点地址，使用第三方服务或本地模型时修改此项"
            rules={[{ required: true, message: '请输入 Base URL' }]}
          >
            <Input placeholder="https://api.openai.com/v1" />
          </Form.Item>

          <Form.Item
            name="model"
            label={<span><RobotOutlined /> 对话模型</span>}
            extra="用于智能体对话和推理的模型名称"
            rules={[{ required: true, message: '请输入模型名称' }]}
          >
            <Input placeholder="gpt-4o-mini" />
          </Form.Item>

          <Form.Item
            name="embedding_model"
            label={<span><RobotOutlined /> Embedding 模型</span>}
            extra="用于 RAG 知识库向量化的模型"
            rules={[{ required: true, message: '请输入 Embedding 模型名称' }]}
          >
            <Input placeholder="text-embedding-3-small" />
          </Form.Item>

          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit" icon={<SaveOutlined />} loading={saving}>
                保存配置
              </Button>
              <Tag color={hasKey ? 'green' : 'red'}>
                {hasKey ? 'API Key 已配置' : 'API Key 未配置'}
              </Tag>
            </Space>
          </Form.Item>
        </Form>
      </Card>

      <Card title="配置说明" style={{ maxWidth: 640, marginTop: 16 }}>
        <Typography.Paragraph>
          <strong>OpenAI 官方：</strong>Base URL 为 <code>https://api.openai.com/v1</code>，模型如 gpt-4o、gpt-4o-mini
        </Typography.Paragraph>
        <Typography.Paragraph>
          <strong>Azure OpenAI：</strong>Base URL 格式为 <code>https://YOUR_RESOURCE.openai.azure.com/openai/deployments/YOUR_DEPLOYMENT</code>
        </Typography.Paragraph>
        <Typography.Paragraph>
          <strong>本地模型（Ollama / vLLM 等）：</strong>Base URL 为 <code>http://localhost:11434/v1</code> 或对应地址，模型名为本地模型名称
        </Typography.Paragraph>
        <Typography.Paragraph type="secondary">
          配置保存后会自动写入 .env 文件并重置 LLM 客户端缓存。为确保所有智能体服务使用新配置，建议保存后重启各服务。
        </Typography.Paragraph>
      </Card>
    </div>
  );
}
