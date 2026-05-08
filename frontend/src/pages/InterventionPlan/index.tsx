import { useState } from 'react';
import { Card, Button, Table, Tag, Typography, Row, Col, Statistic, Space, message, Timeline } from 'antd';
import {
  ScheduleOutlined,
  ThunderboltOutlined,
  CheckCircleOutlined,
  ClockCircleOutlined,
} from '@ant-design/icons';
import { getInterventionPlan } from '../../services/api';
import type { InterventionPlan, PlanTask } from '../../types';

export default function InterventionPlanPage() {
  const [plan, setPlan] = useState<InterventionPlan | null>(null);
  const [loading, setLoading] = useState(false);

  const handleGenerate = async () => {
    setLoading(true);
    try {
      const res = await getInterventionPlan('patient_demo', {
        health_status: { blood_pressure: '145/95', blood_sugar: 6.8, bmi: 26 },
        medications: ['氨氯地平 5mg 每日一次'],
        risk_factors: ['血压偏高', '血糖偏高', 'BMI超标'],
      });
      setPlan(res.data.execution || res.data);
      message.success('干预计划已生成');
    } catch {
      message.error('生成失败，请检查服务连接');
    } finally {
      setLoading(false);
    }
  };

  const priorityColors: Record<number, string> = { 1: 'red', 2: 'orange', 3: 'blue', 4: 'green', 5: 'default' };
  const typeIcons: Record<string, React.ReactNode> = {
    medication_reminder: <ThunderboltOutlined />,
    health_monitoring: <CheckCircleOutlined />,
    diet_advice: <CheckCircleOutlined />,
    exercise_plan: <CheckCircleOutlined />,
    recheck_reminder: <ClockCircleOutlined />,
  };

  const taskColumns = [
    {
      title: '优先级',
      dataIndex: 'priority',
      key: 'priority',
      render: (_: unknown, _record: PlanTask, index: number) => (
        <Tag color={priorityColors[(plan?.priority || 3) as keyof typeof priorityColors]}>{plan?.priority || 3}</Tag>
      ),
    },
    { title: '任务', dataIndex: ['task', 'description'], key: 'task' },
    { title: '频次', dataIndex: ['task', 'frequency'], key: 'freq', render: (f: string) => <Tag>{f}</Tag> },
    { title: '提醒时间', dataIndex: 'schedule', key: 'schedule' },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      render: (s: string) => (
        <Tag color={s === 'scheduled' ? 'processing' : s === 'completed' ? 'success' : 'default'}>
          {s === 'scheduled' ? '已排程' : s === 'completed' ? '已完成' : s}
        </Tag>
      ),
    },
  ];

  return (
    <div>
      <Typography.Title level={3}>
        <ScheduleOutlined /> 干预计划
      </Typography.Title>
      <Typography.Paragraph type="secondary">基于智能体决策生成的个性化健康干预方案</Typography.Paragraph>

      <Row gutter={[16, 16]}>
        <Col xs={24} md={8}>
          <Card>
            <Statistic title="今日待执行任务" value={plan?.tasks?.length || 0} suffix="项" />
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card>
            <Statistic title="优先级" value={plan?.priority || '-'} suffix={plan ? '级' : ''} />
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card>
            <Statistic title="计划状态" value={plan?.status || '待生成'} />
          </Card>
        </Col>
      </Row>

      <Card style={{ marginTop: 16 }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <Button type="primary" size="large" icon={<ScheduleOutlined />} onClick={handleGenerate} loading={loading} block>
            生成干预计划
          </Button>

          {plan && (
            <>
              <Typography.Title level={4} style={{ marginTop: 16 }}>{plan.title}</Typography.Title>
              <Typography.Text type="secondary">计划ID: {plan.plan_id}</Typography.Text>

              <Table
                style={{ marginTop: 16 }}
                dataSource={plan.tasks?.map((t, i) => ({ ...t, key: i })) || []}
                columns={taskColumns}
                pagination={false}
              />

              <Typography.Title level={5} style={{ marginTop: 16 }}>执行时间线</Typography.Title>
              <Timeline
                items={plan.tasks?.map((t) => ({
                  dot: typeIcons[t.task?.type] || <CheckCircleOutlined />,
                  color: plan.priority <= 2 ? 'red' : 'blue',
                  children: (
                    <div>
                      <Typography.Text strong>{t.task?.description}</Typography.Text>
                      <br />
                      <Typography.Text type="secondary">
                        {t.schedule} · {t.notification}
                      </Typography.Text>
                    </div>
                  ),
                })) || []}
              />
            </>
          )}
        </Space>
      </Card>
    </div>
  );
}
