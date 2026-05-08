import { Routes, Route, Navigate } from 'react-router-dom';
import { Layout, Menu, Typography } from 'antd';
import {
  DashboardOutlined,
  MedicineBoxOutlined,
  FileTextOutlined,
  ScheduleOutlined,
  BarChartOutlined,
  SettingOutlined,
} from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';
import Dashboard from './pages/Dashboard';
import MedicationAssistant from './pages/MedicationAssistant';
import HealthRecords from './pages/HealthRecords';
import InterventionPlan from './pages/InterventionPlan';
import EfficacyReport from './pages/EfficacyReport';
import Settings from './pages/Settings';

const { Header, Sider, Content } = Layout;

const menuItems = [
  { key: '/dashboard', icon: <DashboardOutlined />, label: '健康仪表盘' },
  { key: '/medication', icon: <MedicineBoxOutlined />, label: '用药助手' },
  { key: '/records', icon: <FileTextOutlined />, label: '健康档案' },
  { key: '/intervention', icon: <ScheduleOutlined />, label: '干预计划' },
  { key: '/efficacy', icon: <BarChartOutlined />, label: '疗效报告' },
  { key: '/settings', icon: <SettingOutlined />, label: '模型配置' },
];

export default function App() {
  const navigate = useNavigate();
  const location = useLocation();

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider breakpoint="lg" collapsedWidth="80">
        <div style={{ height: 48, margin: 16, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <Typography.Text style={{ color: '#fff', fontSize: 16, fontWeight: 'bold', whiteSpace: 'nowrap' }}>
            VDTS
          </Typography.Text>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>
      <Layout>
        <Header style={{ background: '#fff', padding: '0 24px', borderBottom: '1px solid #f0f0f0' }}>
          <Typography.Title level={4} style={{ margin: '16px 0' }}>
            VDTS 医疗健康智能体平台
          </Typography.Title>
        </Header>
        <Content style={{ margin: 24 }}>
          <Routes>
            <Route path="/dashboard" element={<Dashboard />} />
            <Route path="/medication" element={<MedicationAssistant />} />
            <Route path="/records" element={<HealthRecords />} />
            <Route path="/intervention" element={<InterventionPlan />} />
            <Route path="/efficacy" element={<EfficacyReport />} />
            <Route path="/settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  );
}
