"""多智能体调度引擎 - FastAPI 入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel, Field
from services.agent_engine.orchestrator.task_orchestrator import orchestrator
from shared.utils.logger import logger


class OrchestrationRequest(BaseModel):
    user_input: str
    patient_id: str = Field(default="anonymous")
    context: dict = Field(default_factory=dict)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("多智能体调度引擎启动")
    yield


app = FastAPI(title="VDTS 多智能体调度引擎", version="0.1.0", lifespan=lifespan)


@app.post("/orchestrate")
async def orchestrate(req: OrchestrationRequest):
    result = await orchestrator.process_request(req.user_input, req.patient_id, req.context)
    return result


@app.get("/orchestrator/agents")
async def list_agents():
    return {"registered_agents": list(orchestrator.agent_registry.keys())}


@app.get("/orchestrator/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
