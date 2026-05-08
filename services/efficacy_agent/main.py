"""疗效评估智能体 - FastAPI 服务入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel, Field
from services.efficacy_agent.agent import efficacy_agent
from shared.utils.logger import logger


class EfficacyRequest(BaseModel):
    patient_id: str
    health_before: dict = Field(default_factory=dict)
    health_after: dict = Field(default_factory=dict)
    interventions: list = Field(default_factory=list)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("疗效评估智能体服务启动")
    yield


app = FastAPI(title="VDTS 疗效评估智能体", version="0.1.0", lifespan=lifespan)


@app.post("/agent/efficacy/run")
async def run_efficacy(req: EfficacyRequest):
    result = await efficacy_agent.run(req.patient_id, req.health_before, req.health_after, req.interventions)
    return {"agent": result["agent"], "report": result["execution"], "attribution_model": result["learning"]}


@app.get("/agent/efficacy/attribution")
async def get_attribution():
    return {"attribution_model": efficacy_agent.attribution_model}


@app.get("/agent/efficacy/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)
