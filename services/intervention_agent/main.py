"""健康干预智能体 - FastAPI 服务入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel, Field
from services.intervention_agent.agent import intervention_agent
from shared.utils.logger import logger


class InterventionRequest(BaseModel):
    patient_id: str
    health_context: dict = Field(default_factory=dict)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("健康干预智能体服务启动")
    yield


app = FastAPI(title="VDTS 健康干预智能体", version="0.1.0", lifespan=lifespan)


@app.post("/agent/intervention/run")
async def run_intervention(req: InterventionRequest):
    result = await intervention_agent.run(req.patient_id, req.health_context)
    return {"agent": result["agent"], "execution": result["execution"], "learning": result["learning"]}


@app.get("/agent/intervention/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)
