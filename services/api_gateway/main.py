"""VDTS API 网关 - 统一入口

作为患者端前端的统一 API 入口，负责：
- 请求路由与转发
- 认证鉴权
- 请求日志
- 多智能体任务编排
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import httpx
from shared.config import settings
from shared.utils.logger import logger
from shared.utils.security import create_access_token, decode_access_token, mask_patient_name
from shared.database import init_db


# ---------- 数据模型 ----------

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    patient_id: str | None = None
    session_id: str | None = None


class HealthDataRequest(BaseModel):
    patient_id: str
    data: str
    data_type: str = "text"  # text/structured/lab_report/device
    source: str = "patient_input"


class InterventionRequest(BaseModel):
    patient_id: str
    health_context: dict = Field(default_factory=dict)


class EfficacyRequest(BaseModel):
    patient_id: str
    health_before: dict = Field(default_factory=dict)
    health_after: dict = Field(default_factory=dict)
    interventions: list = Field(default_factory=list)


class LoginRequest(BaseModel):
    username: str
    password: str


class LLMSettingsRequest(BaseModel):
    api_key: str = ""
    base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"


# ---------- 服务地址 ----------

SERVICE_URLS = {
    "agent_engine": f"http://localhost:{settings.AGENT_ENGINE_PORT}",
    "medication": f"http://localhost:{settings.MEDICATION_AGENT_PORT}",
    "data_collection": f"http://localhost:{settings.DATA_COLLECTION_PORT}",
    "intervention": f"http://localhost:{settings.INTERVENTION_AGENT_PORT}",
    "efficacy": f"http://localhost:{settings.EFFICACY_AGENT_PORT}",
    "rag": f"http://localhost:{settings.RAG_SERVICE_PORT}",
    "kg": f"http://localhost:{settings.KG_SERVICE_PORT}",
    "rl": f"http://localhost:{settings.RL_OPTIMIZER_PORT}",
}

SERVICE_HEALTH_PATHS = {
    "agent_engine": "/orchestrator/health",
    "medication": "/agent/medication/health",
    "data_collection": "/agent/data-collection/health",
    "intervention": "/agent/intervention/health",
    "efficacy": "/agent/efficacy/health",
    "rag": "/rag/health",
    "kg": "/kg/health",
    "rl": "/rl/health",
}


# ---------- 应用 ----------

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("VDTS API 网关启动中...")
    await init_db()
    logger.info(f"所有服务注册完成: {list(SERVICE_URLS.keys())}")
    yield
    logger.info("VDTS API 网关关闭")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    docs_url="/docs",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- 认证 ----------

@app.post("/api/v1/auth/login")
async def login(req: LoginRequest):
    # 开发环境简单验证
    if req.username == "patient" and req.password == "vdts2024":
        token = create_access_token({"sub": req.username, "role": "patient"})
        return {"access_token": token, "token_type": "bearer"}
    raise HTTPException(status_code=401, detail="用户名或密码错误")


# ---------- 核心 API ----------

@app.post("/api/v1/chat")
async def chat(req: ChatRequest):
    """患者与用药助手对话 - 完整多智能体编排"""
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Step 1: 调度引擎进行意图识别和任务分解
        orch_resp = await client.post(
            f"{SERVICE_URLS['agent_engine']}/orchestrate",
            json={"user_input": req.message, "patient_id": req.patient_id or "anonymous"},
        )
        orchestration = orch_resp.json()

        # Step 2: 根据意图类型调用对应智能体
        intent_type = orchestration.get("intent", {}).get("intent_type", "medication_inquiry")

        if intent_type == "medication_inquiry":
            # 并行调用 RAG + 用药智能体
            rag_task = client.post(
                f"{SERVICE_URLS['rag']}/rag/search",
                json={"query": req.message, "n_results": 3},
            )
            med_task = client.post(
                f"{SERVICE_URLS['medication']}/agent/medication/run",
                json={
                    "patient_message": req.message,
                    "patient_id": req.patient_id,
                },
            )
            rag_resp, med_resp = await rag_task, await med_task

            return {
                "orchestration": orchestration,
                "rag_knowledge": rag_resp.json(),
                "agent_response": med_resp.json(),
            }

        elif intent_type == "health_data_input":
            data_resp = await client.post(
                f"{SERVICE_URLS['data_collection']}/agent/data-collection/run",
                json={"data_input": req.message, "patient_id": req.patient_id or "anonymous"},
            )
            return {"orchestration": orchestration, "data_collection": data_resp.json()}

        elif intent_type == "intervention_request":
            interv_resp = await client.post(
                f"{SERVICE_URLS['intervention']}/agent/intervention/run",
                json={"patient_id": req.patient_id or "anonymous", "health_context": {}},
            )
            return {"orchestration": orchestration, "intervention": interv_resp.json()}

        elif intent_type == "efficacy_query":
            eff_resp = await client.post(
                f"{SERVICE_URLS['efficacy']}/agent/efficacy/run",
                json={"patient_id": req.patient_id or "anonymous", "health_before": {}, "health_after": {}, "interventions": []},
            )
            return {"orchestration": orchestration, "efficacy": eff_resp.json()}

        elif intent_type == "emergency":
            return {
                "orchestration": orchestration,
                "alert": {"level": "urgent", "message": "检测到紧急情况，建议立即就医！本AI不能替代急诊医疗。"},
            }

        # 默认：通用对话
        med_resp = await client.post(
            f"{SERVICE_URLS['medication']}/agent/medication/run",
            json={"patient_message": req.message, "patient_id": req.patient_id},
        )
        return {"orchestration": orchestration, "agent_response": med_resp.json()}


@app.post("/api/v1/health-records")
async def upload_health_data(req: HealthDataRequest):
    """上传健康数据"""
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            f"{SERVICE_URLS['data_collection']}/agent/data-collection/run",
            json={"data_input": req.data, "patient_id": req.patient_id, "source": req.source},
        )
        return resp.json()


@app.post("/api/v1/intervention-plan/{patient_id}")
async def get_intervention_plan(patient_id: str, req: InterventionRequest):
    """获取干预计划"""
    req.patient_id = patient_id
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            f"{SERVICE_URLS['intervention']}/agent/intervention/run",
            json={"patient_id": patient_id, "health_context": req.health_context},
        )
        return resp.json()


@app.post("/api/v1/efficacy-report/{patient_id}")
async def get_efficacy_report(patient_id: str, req: EfficacyRequest):
    """获取疗效报告"""
    req.patient_id = patient_id
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            f"{SERVICE_URLS['efficacy']}/agent/efficacy/run",
            json={
                "patient_id": patient_id,
                "health_before": req.health_before,
                "health_after": req.health_after,
                "interventions": req.interventions,
            },
        )
        return resp.json()


@app.post("/api/v1/task/dispatch")
async def dispatch_task(user_input: str, patient_id: str = "anonymous"):
    """调度多智能体任务"""
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            f"{SERVICE_URLS['agent_engine']}/orchestrate",
            json={"user_input": user_input, "patient_id": patient_id},
        )
        return resp.json()


# ---------- 知识服务 API ----------

@app.post("/api/v1/knowledge/drug-info")
async def drug_info(drug_name: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{SERVICE_URLS['kg']}/kg/drug/info",
            json={"entity_name": drug_name, "entity_type": "drug"},
        )
        return resp.json()


@app.post("/api/v1/knowledge/drug-interaction")
async def drug_interaction(drug_a: str, drug_b: str):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(
            f"{SERVICE_URLS['kg']}/kg/interaction/check",
            json={"drug_a": drug_a, "drug_b": drug_b},
        )
        return resp.json()


@app.post("/api/v1/rag/ask")
async def rag_ask(question: str):
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(
            f"{SERVICE_URLS['rag']}/rag/ask",
            json={"question": question, "use_rag": True},
        )
        return resp.json()


# ---------- RL 优化 API ----------

@app.post("/api/v1/rl/train")
async def rl_train(episodes: int = 500):
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            f"{SERVICE_URLS['rl']}/rl/train",
            json={"episodes": episodes},
        )
        return resp.json()


@app.post("/api/v1/rl/policy")
async def rl_policy(**kwargs):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(f"{SERVICE_URLS['rl']}/rl/policy", json=kwargs)
        return resp.json()


@app.get("/api/v1/flywheel/report")
async def flywheel_report(patient_id: str | None = None):
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{SERVICE_URLS['rl']}/rl/flywheel/report",
            params={"patient_id": patient_id} if patient_id else {},
        )
        return resp.json()


# ---------- LLM 配置管理 ----------

import os
import re
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent.parent / ".env"


def _read_env_file() -> dict[str, str]:
    """读取 .env 文件"""
    env_vars = {}
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, value = line.partition("=")
                env_vars[key.strip()] = value.strip()
    return env_vars


def _write_env_file(env_vars: dict[str, str]):
    """写入 .env 文件，保留已有配置"""
    existing = _read_env_file()
    existing.update(env_vars)
    lines = [f"{k}={v}" for k, v in existing.items()]
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")


@app.get("/api/v1/settings/llm")
async def get_llm_settings():
    """获取当前 LLM 配置"""
    env_vars = _read_env_file()
    return {
        "api_key": _mask_key(env_vars.get("OPENAI_API_KEY", settings.LLM_API_KEY)),
        "base_url": env_vars.get("OPENAI_BASE_URL", settings.LLM_BASE_URL),
        "model": env_vars.get("LLM_MODEL", settings.LLM_MODEL),
        "embedding_model": env_vars.get("EMBEDDING_MODEL", settings.EMBEDDING_MODEL),
        "has_api_key": bool(env_vars.get("OPENAI_API_KEY") and env_vars.get("OPENAI_API_KEY") != "sk-xxx"),
    }


@app.post("/api/v1/settings/llm")
async def update_llm_settings(req: LLMSettingsRequest):
    """更新 LLM 配置"""
    updates = {}
    if req.api_key and req.api_key != "sk-***":
        updates["OPENAI_API_KEY"] = req.api_key
    if req.base_url:
        updates["OPENAI_BASE_URL"] = req.base_url
    if req.model:
        updates["LLM_MODEL"] = req.model
    if req.embedding_model:
        updates["EMBEDDING_MODEL"] = req.embedding_model

    _write_env_file(updates)

    # 热更新内存中的配置
    if "OPENAI_API_KEY" in updates:
        settings.LLM_API_KEY = updates["OPENAI_API_KEY"]
    if "OPENAI_BASE_URL" in updates:
        settings.LLM_BASE_URL = updates["OPENAI_BASE_URL"]
    if "LLM_MODEL" in updates:
        settings.LLM_MODEL = updates["LLM_MODEL"]
    if "EMBEDDING_MODEL" in updates:
        settings.EMBEDDING_MODEL = updates["EMBEDDING_MODEL"]

    # 重置 LLM 客户端缓存
    from shared.llm.client import _client
    import shared.llm.client as llm_client
    llm_client._client = None

    logger.info(f"LLM 配置已更新: model={settings.LLM_MODEL}, base_url={settings.LLM_BASE_URL}")
    return {"status": "ok", "message": "配置已保存并生效，请重启各智能体服务以应用新配置", "config": {
        "base_url": settings.LLM_BASE_URL,
        "model": settings.LLM_MODEL,
        "embedding_model": settings.EMBEDDING_MODEL,
    }}


def _mask_key(key: str) -> str:
    """脱敏显示 API Key"""
    if not key or key == "sk-xxx":
        return ""
    if len(key) <= 10:
        return "sk-***"
    return key[:7] + "***" + key[-4:]


# ---------- 健康检查 ----------

@app.get("/api/v1/health")
async def gateway_health():
    """网关健康检查 - 检查所有下游服务"""
    services_status = {}
    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in SERVICE_URLS.items():
            try:
                health_path = SERVICE_HEALTH_PATHS.get(name, "/health")
                resp = await client.get(f"{url}{health_path}")
                services_status[name] = "healthy" if resp.status_code == 200 else "degraded"
            except Exception:
                services_status[name] = "unavailable"
    return {
        "gateway": "healthy",
        "services": services_status,
        "version": settings.VERSION,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
