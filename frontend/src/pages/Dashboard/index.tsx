import { useState, useEffect } from 'react';
import { Card, Col, Row, Statistic, Progress, Space, Tag, Typography, Spin } from 'antd';
import {
  HeartOutlined,
  ExperimentOutlined,
  DashboardOutlined,
  SafetyCertificateOutlined,
} from '@ant-design/icons';
import { healthCheck } from '../../services/api';

export default function Dashboard() {
  const [servicesStatus, setServicesStatus] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    healthCheck().then((res) => {
      setServicesStatus(res.data.services || {});
    }).catch(() => {
      // 离线模式
      setServicesStatus({});
    }).finally(() => setLoading(false));
  }, []);

  const servicesList = Object.entries(servicesStatus);
  const healthyCount = servicesList.filter(([, v]) => v === 'healthy').length;

  const mockHealthData = {
    blood_pressure: '128/82',
    heart_rate: 72,
    blood_sugar: 5.8,
    bmi: 23.5,
  };

  return (
    <div>
      <Typography.Title level={3}>健康仪表盘</Typography.Title>

      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="血压"
              value={mockHealthData.blood_pressure}
              prefix={<HeartOutlined />}
              suffix="mmHg"
            />
            <Progress percent={85} size="small" status="active" />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="心率"
              value={mockHealthData.heart_rate}
              prefix={<HeartOutlined />}
              suffix="bpm"
            />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="空腹血糖"
              value={mockHealthData.blood_sugar}
              prefix={<ExperimentOutlined />}
              suffix="mmol/L"
            />
            <Progress percent={75} size="small" status="normal" />
          </Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card>
            <Statistic
              title="BMI"
              value={mockHealthData.bmi}
              prefix={<DashboardOutlined />}
              suffix="kg/m²"
            />
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={12}>
          <Card title="系统服务状态">
            {loading ? (
              <Spin />
            ) : (
              <Space direction="vertical" style={{ width: '100%' }}>
                <Statistic
                  title="服务健康率"
                  value={healthyCount}
                  suffix={`/ ${servicesList.length}`}
                  prefix={<SafetyCertificateOutlined />}
                />
                <div>
                  {servicesList.map(([name, status]) => (
                    <Tag
                      key={name}
                      color={status === 'healthy' ? 'green' : status === 'degraded' ? 'orange' : 'red'}
                      style={{ marginBottom: 8 }}
                    >
                      {name}: {status}
                    </Tag>
                  ))}
                </div>
              </Space>
            )}
          </Card>
        </Col>
        <Col xs={24} lg={12}>
          <Card title="智能体状态">
            <Space direction="vertical" style={{ width: '100%' }}>
              {['用药助手智能体', '数据采集智能体', '健康干预智能体', '疗效评估智能体'].map((agent) => (
                <div key={agent} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span>{agent}</span>
                  <Tag color="green">运行中</Tag>
                </div>
              ))}
            </Space>
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col span={24}>
          <Card title="疗效飞轮状态">
            <Row gutter={16}>
              <Col span={6}>
                <Statistic title="累计干预次数" value={128} />
              </Col>
              <Col span={6}>
                <Statistic title="平均疗效评分" value={76.5} suffix="分" />
              </Col>
              <Col span={6}>
                <Statistic title="患者依从率" value={82} suffix="%" />
              </Col>
              <Col span={6}>
                <Statistic title="风险预警次数" value={3} valueStyle={{ color: '#cf1322' }} />
              </Col>
            </Row>
          </Card>
        </Col>
      </Row>
    </div>
  );
}
