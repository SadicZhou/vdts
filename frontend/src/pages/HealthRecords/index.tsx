import { useState } from 'react';
import { Card, Form, Input, Select, Button, Table, Tag, Typography, Row, Col, Statistic, message, Space } from 'antd';
import { UploadOutlined, CheckCircleOutlined, WarningOutlined } from '@ant-design/icons';
import { uploadHealthData } from '../../services/api';
import type { HealthRecord } from '../../types';

const { TextArea } = Input;

const SAMPLE_HEALTH_DATA = {
  structured: '身高:170cm, 体重:68kg, BMI:23.5, 血压:128/82, 心率:72',
  lab: '空腹血糖:5.8 mmol/L, 总胆固醇:4.5 mmol/L, 甘油三酯:1.2 mmol/L, ALT:25 U/L, 肌酐:78 μmol/L',
  symptoms: '最近一周偶尔头晕，早上起床时比较明显，无胸痛，睡眠质量一般，每天睡6小时左右',
};

export default function HealthRecords() {
  const [form] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [records, setRecords] = useState<HealthRecord[]>([]);

  const handleSubmit = async (values: { patient_id: string; data: string; data_type: string }) => {
    setLoading(true);
    try {
      const res = await uploadHealthData(values.patient_id, values.data, values.data_type);
      const record = res.data.record || res.data;
      setRecords((prev) => [record, ...prev]);
      message.success(`数据采集完成！质量评分: ${(record.quality_score * 100).toFixed(0)}%`);
    } catch {
      message.error('数据上传失败');
    } finally {
      setLoading(false);
    }
  };

  const columns = [
    { title: '类型', dataIndex: 'data_type', key: 'data_type', render: (t: string) => <Tag>{t}</Tag> },
    {
      title: '关键指标',
      dataIndex: 'structured_data',
      key: 'indicators',
      render: (d: Record<string, unknown>) => {
        if (!d) return '-';
        const vitals = d.vital_signs || d;
        return (
          <Space wrap>
            {Object.entries(vitals).map(([k, v]) => (
              <Tag key={k} color="blue">{k}: {String(v)}</Tag>
            ))}
          </Space>
        );
      },
    },
    {
      title: '质量',
      dataIndex: 'quality_score',
      key: 'quality',
      render: (s: number) => (
        <Tag color={s >= 0.7 ? 'green' : s >= 0.4 ? 'orange' : 'red'} icon={s >= 0.7 ? <CheckCircleOutlined /> : <WarningOutlined />}>
          {(s * 100).toFixed(0)}%
        </Tag>
      ),
    },
    {
      title: '缺失字段',
      dataIndex: 'missing_fields',
      key: 'missing',
      render: (f: string[]) => f?.length ? f.map((m) => <Tag key={m} color="red">{m}</Tag>) : <Tag color="green">完整</Tag>,
    },
  ];

  return (
    <div>
      <Typography.Title level={3}>健康档案</Typography.Title>
      <Typography.Paragraph type="secondary">多模态健康数据采集 - 支持文本、结构化数据、化验单</Typography.Paragraph>

      <Row gutter={[16, 16]}>
        <Col xs={24} lg={12}>
          <Card title="数据录入">
            <Form form={form} layout="vertical" onFinish={handleSubmit}>
              <Form.Item name="patient_id" label="患者ID" initialValue="patient_demo">
                <Input />
              </Form.Item>
              <Form.Item name="data_type" label="数据类型" initialValue="text">
                <Select options={[
                  { label: '自由文本（症状描述）', value: 'text' },
                  { label: '结构化数据（体征指标）', value: 'structured' },
                  { label: '化验单', value: 'lab_report' },
                ]} />
              </Form.Item>
              <Form.Item name="data" label="健康数据" rules={[{ required: true, message: '请输入健康数据' }]}>
                <TextArea rows={6} placeholder="输入健康数据，例如：血压 128/82，心率 72，空腹血糖 5.8" />
              </Form.Item>
              <Form.Item>
                <Button type="primary" htmlType="submit" icon={<UploadOutlined />} loading={loading} block>
                  提交数据
                </Button>
              </Form.Item>
            </Form>

            <Typography.Text type="secondary">快速填充示例数据：</Typography.Text>
            <Space direction="vertical" style={{ width: '100%', marginTop: 8 }}>
              {Object.entries(SAMPLE_HEALTH_DATA).map(([key, value]) => (
                <Button
                  key={key}
                  size="small"
                  onClick={() => {
                    const dataType = key === 'lab' ? 'lab_report' : key === 'structured' ? 'structured' : 'text';
                    form.setFieldsValue({ data: value, data_type: dataType });
                  }}
                >
                  {key === 'structured' ? '📊 结构化体征' : key === 'lab' ? '🧪 化验单' : '📝 症状描述'}
                </Button>
              ))}
            </Space>
          </Card>
        </Col>

        <Col xs={24} lg={12}>
          <Card title="数据采集统计">
            <Row gutter={16}>
              <Col span={8}><Statistic title="总采集次数" value={records.length} /></Col>
              <Col span={8}><Statistic title="平均质量" value={records.length ? `${(records.reduce((a, r) => a + r.quality_score, 0) / records.length * 100).toFixed(0)}%` : '-'} /></Col>
              <Col span={8}><Statistic title="完整率" value={records.length ? `${(records.filter(r => !r.missing_fields?.length).length / records.length * 100).toFixed(0)}%` : '-'} /></Col>
            </Row>
          </Card>
        </Col>
      </Row>

      <Card title="采集记录" style={{ marginTop: 16 }}>
        <Table
          dataSource={records.map((r, i) => ({ ...r, key: i }))}
          columns={columns}
          pagination={{ pageSize: 10 }}
          locale={{ emptyText: '暂无数据，请在左侧录入健康数据' }}
        />
      </Card>
    </div>
  );
}
