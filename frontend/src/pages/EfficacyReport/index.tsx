import { useState } from 'react';
import { Card, Button, Typography, Row, Col, Statistic, Table, Tag, Progress, Space, message, Descriptions } from 'antd';
import {
  BarChartOutlined,
  RiseOutlined,
  FallOutlined,
  MinusOutlined,
  AlertOutlined,
} from '@ant-design/icons';
import { getEfficacyReport } from '../../services/api';
import type { EfficacyReport, IndicatorChange } from '../../types';

export default function EfficacyReportPage() {
  const [report, setReport] = useState<EfficacyReport | null>(null);
  const [loading, setLoading] = useState(false);

  const handleEvaluate = async () => {
    setLoading(true);
    try {
      const res = await getEfficacyReport(
        'patient_demo',
        { blood_pressure: 155, blood_sugar: 7.5, heart_rate: 82, bmi: 26.5, risk_score: 0.6 },
        { blood_pressure: 132, blood_sugar: 6.1, heart_rate: 74, bmi: 25.8, risk_score: 0.35 },
        [
          { type: 'medication_reminder', description: '氨氯地平每日一次' },
          { type: 'diet_advice', description: '低盐低脂饮食' },
          { type: 'exercise_plan', description: '每周150分钟有氧运动' },
        ]
      );
      setReport(res.data.report || res.data);
      message.success('疗效评估完成');
    } catch {
      message.error('评估失败，请检查服务连接');
    } finally {
      setLoading(false);
    }
  };

  const riskColors: Record<string, string> = { low: 'green', medium: 'orange', high: 'red' };
  const trendIcons: Record<string, React.ReactNode> = {
    improving: <RiseOutlined style={{ color: '#52c41a' }} />,
    declining: <FallOutlined style={{ color: '#ff4d4f' }} />,
    stable: <MinusOutlined style={{ color: '#1677ff' }} />,
  };

  const indicatorColumns = [
    { title: '指标', dataIndex: 'name', key: 'name' },
    {
      title: '干预前',
      dataIndex: ['change', 'before'],
      key: 'before',
      render: (v: number) => v?.toFixed(1) || '-',
    },
    {
      title: '干预后',
      dataIndex: ['change', 'after'],
      key: 'after',
      render: (v: number) => v?.toFixed(1) || '-',
    },
    {
      title: '变化',
      dataIndex: ['change', 'change_percent'],
      key: 'change',
      render: (v: number) => (
        <Tag color={v < 0 ? 'green' : v > 0 ? 'red' : 'default'}>
          {v > 0 ? '+' : ''}{v}%
        </Tag>
      ),
    },
    {
      title: '趋势',
      dataIndex: ['change', 'direction'],
      key: 'direction',
      render: (d: string) => (
        <Tag color={d === 'improved' ? 'green' : d === 'worsened' ? 'red' : 'default'}>
          {d === 'improved' ? '改善' : d === 'worsened' ? '恶化' : '持平'}
        </Tag>
      ),
    },
  ];

  const attributionColumns = [
    { title: '干预措施', dataIndex: 'type', key: 'type', render: (t: string) => <Tag>{t}</Tag> },
    {
      title: '有效性',
      dataIndex: 'effectiveness',
      key: 'effectiveness',
      render: (e: number) => <Progress percent={Math.round(e * 100)} size="small" />,
    },
  ];

  return (
    <div>
      <Typography.Title level={3}>
        <BarChartOutlined /> 疗效报告
      </Typography.Title>
      <Typography.Paragraph type="secondary">可归因、可复制的疗效评估分析</Typography.Paragraph>

      <Button type="primary" size="large" icon={<BarChartOutlined />} onClick={handleEvaluate} loading={loading} block>
        生成疗效评估报告
      </Button>

      {report && (
        <>
          <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
            <Col xs={12} sm={6}>
              <Card>
                <Statistic
                  title="疗效评分"
                  value={report.efficacy_score}
                  suffix="分"
                  valueStyle={{ color: report.efficacy_score >= 70 ? '#52c41a' : report.efficacy_score >= 40 ? '#faad14' : '#ff4d4f' }}
                />
                <Progress percent={report.efficacy_score} size="small" />
              </Card>
            </Col>
            <Col xs={12} sm={6}>
              <Card>
                <Statistic
                  title="风险等级"
                  value={report.risk_level === 'high' ? '高风险' : report.risk_level === 'medium' ? '中风险' : '低风险'}
                  valueStyle={{ color: riskColors[report.risk_level] === 'red' ? '#ff4d4f' : riskColors[report.risk_level] === 'orange' ? '#faad14' : '#52c41a' }}
                />
              </Card>
            </Col>
            <Col xs={12} sm={6}>
              <Card>
                <Statistic title="整体趋势" value={report.trend === 'improving' ? '改善中' : report.trend === 'declining' ? '下降' : '稳定'} />
              </Card>
            </Col>
            <Col xs={12} sm={6}>
              <Card>
                <Statistic title="报告ID" value={report.report_id?.slice(-8) || '-'} />
              </Card>
            </Col>
          </Row>

          <Card title="指标变化详情" style={{ marginTop: 16 }}>
            <Table
              dataSource={Object.entries(report.indicators_change || {}).map(([name, change]) => ({ name, change: change as IndicatorChange, key: name }))}
              columns={indicatorColumns}
              pagination={false}
            />
          </Card>

          <Row gutter={16} style={{ marginTop: 16 }}>
            <Col xs={24} lg={12}>
              <Card title="疗效归因分析">
                {report.attribution?.length ? (
                  <Table
                    dataSource={report.attribution.map((a, i) => ({ ...a, key: i }))}
                    columns={attributionColumns}
                    pagination={false}
                  />
                ) : (
                  <Typography.Text type="secondary">暂无归因数据</Typography.Text>
                )}
              </Card>
            </Col>
            <Col xs={24} lg={12}>
              <Card title="后续建议">
                {report.recommendation ? (
                  <div>
                    <Typography.Paragraph>{report.recommendation}</Typography.Paragraph>
                    {report.risk_level === 'high' && (
                      <Space style={{ marginTop: 8 }}>
                        <AlertOutlined style={{ color: '#ff4d4f', fontSize: 20 }} />
                        <Typography.Text type="danger" strong>
                          检测到高风险指标变化，建议立即就医复查！
                        </Typography.Text>
                      </Space>
                    )}
                  </div>
                ) : (
                  <Typography.Text type="secondary">正在生成建议...</Typography.Text>
                )}
              </Card>
            </Col>
          </Row>
        </>
      )}
    </div>
  );
}
