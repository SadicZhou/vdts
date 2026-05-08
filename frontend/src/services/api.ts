// VDTS API 服务层
import axios from 'axios';

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
});

// 认证
export const login = (username: string, password: string) =>
  api.post('/auth/login', { username, password });

// 智能体对话
export const chat = (message: string, patientId?: string) =>
  api.post('/chat', { message, patient_id: patientId });

// 健康数据上传
export const uploadHealthData = (patientId: string, data: string, dataType = 'text', source = 'patient_input') =>
  api.post('/health-records', { patient_id: patientId, data, data_type: dataType, source });

// 干预计划
export const getInterventionPlan = (patientId: string, healthContext: Record<string, unknown> = {}) =>
  api.post(`/intervention-plan/${patientId}`, { patient_id: patientId, health_context: healthContext });

// 疗效报告
export const getEfficacyReport = (patientId: string, healthBefore: Record<string, unknown> = {}, healthAfter: Record<string, unknown> = {}, interventions: unknown[] = []) =>
  api.post(`/efficacy-report/${patientId}`, { patient_id: patientId, health_before: healthBefore, health_after: healthAfter, interventions });

// 药品信息
export const getDrugInfo = (drugName: string) =>
  api.post('/knowledge/drug-info', null, { params: { drug_name: drugName } });

// 药物相互作用
export const checkDrugInteraction = (drugA: string, drugB: string) =>
  api.post('/knowledge/drug-interaction', null, { params: { drug_a: drugA, drug_b: drugB } });

// RAG 问答
export const ragAsk = (question: string) =>
  api.post('/rag/ask', { question, use_rag: true });

// RL 策略
export const getRLPolicy = (state: Record<string, number>) =>
  api.post('/rl/policy', state);

// 健康检查
export const healthCheck = () =>
  api.get('/health');

// 疗效飞轮
export const getFlywheelReport = (patientId?: string) =>
  api.get('/flywheel/report', { params: patientId ? { patient_id: patientId } : {} });

// LLM 配置
export const getLLMSettings = () =>
  api.get('/settings/llm');

export const updateLLMSettings = (data: { api_key?: string; base_url?: string; model?: string; embedding_model?: string }) =>
  api.post('/settings/llm', data);

export default api;
