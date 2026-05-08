// VDTS 前端类型定义

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  toolResults?: ToolResult[];
}

export interface ToolResult {
  tool: string;
  result: Record<string, unknown>;
}

export interface ChatResponse {
  orchestration: {
    intent: { intent_type: string; confidence: number };
    sub_tasks: SubTask[];
  };
  rag_knowledge?: { results: KnowledgeResult[] };
  agent_response: {
    agent: string;
    final_response: string;
    tool_results: ToolResult[];
    learning_record: Record<string, unknown>;
  };
}

export interface SubTask {
  id: string;
  type: string;
  agent: string;
  action: string;
  depends_on?: string[];
}

export interface KnowledgeResult {
  title: string;
  content: string;
  score: number;
}

export interface HealthRecord {
  patient_id: string;
  data_type: string;
  structured_data: Record<string, unknown>;
  quality_score: number;
  missing_fields: string[];
}

export interface InterventionPlan {
  plan_id: string;
  plan_type: string;
  title: string;
  priority: number;
  tasks: PlanTask[];
  status: string;
  created_at: string;
}

export interface PlanTask {
  task: {
    type: string;
    description: string;
    frequency: string;
  };
  schedule: string;
  notification: string;
  status: string;
}

export interface EfficacyReport {
  report_id: string;
  efficacy_score: number;
  risk_level: string;
  indicators_change: Record<string, IndicatorChange>;
  attribution: AttributionItem[];
  trend: string;
  recommendation: string;
}

export interface IndicatorChange {
  before: number;
  after: number;
  change_percent: number;
  direction: string;
}

export interface AttributionItem {
  type: string;
  effectiveness: number;
}

export interface HealthStatus {
  blood_pressure: number;
  blood_sugar: number;
  heart_rate: number;
  bmi: number;
  adherence: number;
  risk_score: number;
}

export interface LLMSettings {
  api_key: string;
  base_url: string;
  model: string;
  embedding_model: string;
  has_api_key: boolean;
}
