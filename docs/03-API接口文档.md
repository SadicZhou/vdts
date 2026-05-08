# VDTS API 接口文档

## 概述

- **Base URL**: `http://localhost:8000`
- **API Version**: v1
- **Content-Type**: `application/json`
- **认证方式**: Bearer JWT Token
- **Swagger UI**: `http://localhost:8000/docs`

---

## 一、认证接口

### 1.1 登录

```
POST /api/v1/auth/login
```

**请求体**:
```json
{
    "username": "patient",
    "password": "vdts2024"
}
```

**响应**:
```json
{
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer"
}
```

---

## 二、核心业务接口

### 2.1 智能体对话（用药助手）

```
POST /api/v1/chat
```

**功能**: 患者与用药助手智能体对话，自动进行意图识别和多智能体编排。

**请求体**:
```json
{
    "message": "我最近血压有点高，正在吃氨氯地平，需要注意什么？",
    "patient_id": "p001",
    "session_id": "sess_001"
}
```

**响应**:
```json
{
    "orchestration": {
        "intent": {"intent_type": "medication_inquiry", "confidence": 0.9},
        "sub_tasks": [...],
        "execution_plan": {...}
    },
    "rag_knowledge": {
        "results": [
            {"title": "高血压用药指南", "content": "...", "score": 0.95}
        ]
    },
    "agent_response": {
        "agent": "用药助手智能体",
        "final_response": "氨氯地平是CCB类降压药...",
        "tool_results": [
            {"tool": "check_drug_interaction", "result": {...}},
            {"tool": "search_medical_knowledge", "result": {...}}
        ]
    }
}
```

### 2.2 上传健康数据

```
POST /api/v1/health-records
```

**请求体**:
```json
{
    "patient_id": "p001",
    "data": "血压 145/95，心率 78，空腹血糖 6.8，体重 75kg",
    "data_type": "text",
    "source": "patient_input"
}
```

**响应**:
```json
{
    "agent": "数据采集智能体",
    "status": "success",
    "record": {
        "patient_id": "p001",
        "data_type": "text",
        "structured_data": {
            "symptoms": [],
            "vital_signs": {
                "blood_pressure": "145/95",
                "heart_rate": 78,
                "blood_sugar": 6.8,
                "weight": 75.0
            }
        },
        "quality_score": 0.8,
        "missing_fields": ["未识别到明确症状"]
    }
}
```

### 2.3 获取干预计划

```
POST /api/v1/intervention-plan/{patient_id}
```

**请求体**:
```json
{
    "patient_id": "p001",
    "health_context": {
        "health_status": {"blood_pressure": "145/95", "blood_sugar": 6.8},
        "medications": ["氨氯地平 5mg 每日一次"],
        "risk_factors": ["血压偏高", "血糖偏高"]
    }
}
```

**响应**:
```json
{
    "agent": "健康干预智能体",
    "execution": {
        "plan_id": "plan_20260507120000",
        "plan_type": "composite",
        "title": "高血压+血糖管理综合方案",
        "priority": 2,
        "tasks": [
            {
                "task": {"type": "medication_reminder", "description": "按时服用氨氯地平 5mg", "frequency": "每日"},
                "schedule": "每天 08:00",
                "notification": "[VDTS] 按时服用氨氯地平 5mg"
            },
            {
                "task": {"type": "health_monitoring", "description": "每日监测血压和血糖", "frequency": "每日"},
                "schedule": "每天 08:00"
            }
        ]
    }
}
```

### 2.4 获取疗效报告

```
POST /api/v1/efficacy-report/{patient_id}
```

**请求体**:
```json
{
    "patient_id": "p001",
    "health_before": {"blood_pressure": 155, "blood_sugar": 7.5},
    "health_after": {"blood_pressure": 135, "blood_sugar": 6.2},
    "interventions": [
        {"type": "medication_reminder", "description": "氨氯地平每日一次"},
        {"type": "diet_advice", "description": "低盐低脂饮食"}
    ]
}
```

**响应**:
```json
{
    "agent": "疗效评估智能体",
    "report": {
        "report_id": "eff_20260507120000",
        "efficacy_score": 78.5,
        "risk_level": "medium",
        "indicators_change": {
            "blood_pressure": {"before": 155, "after": 135, "change_percent": -12.9, "direction": "improved"},
            "blood_sugar": {"before": 7.5, "after": 6.2, "change_percent": -17.3, "direction": "improved"}
        },
        "attribution": [
            {"type": "medication_reminder", "effectiveness": 0.75},
            {"type": "diet_advice", "effectiveness": 0.60}
        ],
        "trend": "improving"
    }
}
```

---

## 三、知识服务接口

### 3.1 药品信息查询

```
POST /api/v1/knowledge/drug-info?drug_name=氨氯地平
```

### 3.2 药物相互作用检查

```
POST /api/v1/knowledge/drug-interaction?drug_a=阿司匹林&drug_b=布洛芬
```

### 3.3 RAG 知识问答

```
POST /api/v1/rag/ask
```

**请求体**:
```json
{
    "question": "二甲双胍有哪些副作用？"
}
```

---

## 四、强化学习接口

### 4.1 训练 RL 模型

```
POST /api/v1/rl/train?episodes=500
```

### 4.2 获取最优干预策略

```
POST /api/v1/rl/policy
```

**请求体**:
```json
{
    "blood_pressure": 145.0,
    "blood_sugar": 7.5,
    "heart_rate": 80.0,
    "bmi": 26.0,
    "adherence": 0.7,
    "risk_score": 0.5
}
```

**响应**:
```json
{
    "best_action": "medication_reminder",
    "q_values": {
        "medication_reminder": 0.8521,
        "recheck_reminder": 0.7213,
        "composite_intervention": 0.6542,
        "diet_advice": 0.4321,
        "exercise_plan": 0.3210,
        "no_action": 0.1234
    }
}
```

### 4.3 疗效飞轮报告

```
GET /api/v1/flywheel/report?patient_id=p001
```

---

## 五、健康检查

### 5.1 网关健康检查

```
GET /api/v1/health
```

**响应**:
```json
{
    "gateway": "healthy",
    "services": {
        "agent_engine": "healthy",
        "medication": "healthy",
        "data_collection": "healthy",
        "intervention": "healthy",
        "efficacy": "healthy",
        "rag": "healthy",
        "kg": "healthy",
        "rl": "healthy"
    }
}
```

---

## 六、错误码

| HTTP 状态码 | 含义 |
|------------|------|
| 200 | 成功 |
| 400 | 请求参数错误 |
| 401 | 未认证 |
| 404 | 资源不存在 |
| 422 | 请求体验证失败 |
| 500 | 服务内部错误 |
| 503 | 下游服务不可用 |

---

## 七、各服务 Swagger 地址

| 服务 | 端口 | Swagger |
|------|------|---------|
| API 网关 | 8000 | http://localhost:8000/docs |
| 调度引擎 | 8001 | http://localhost:8001/docs |
| 用药助手 | 8002 | http://localhost:8002/docs |
| 数据采集 | 8003 | http://localhost:8003/docs |
| 健康干预 | 8004 | http://localhost:8004/docs |
| 疗效评估 | 8005 | http://localhost:8005/docs |
| RAG 服务 | 8006 | http://localhost:8006/docs |
| 知识图谱 | 8007 | http://localhost:8007/docs |
| RL 优化器 | 8008 | http://localhost:8008/docs |
