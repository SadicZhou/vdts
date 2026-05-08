"""医疗知识图谱服务 - FastAPI 入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel
from services.knowledge_graph.graph.medical_kg import kg
from shared.utils.logger import logger


class KGRelationRequest(BaseModel):
    drug_a: str
    drug_b: str


class KGQueryRequest(BaseModel):
    entity_name: str
    entity_type: str = "drug"  # drug/disease


class HealthPlanRequest(BaseModel):
    diseases: list[str]


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("知识图谱服务启动，初始化图谱...")
    kg.initialize()
    yield


app = FastAPI(title="VDTS 医疗知识图谱", version="0.1.0", lifespan=lifespan)


@app.get("/kg/status")
async def status():
    return {"nodes": kg.graph.number_of_nodes(), "edges": kg.graph.number_of_edges()}


@app.post("/kg/drug/info")
async def drug_info(req: KGQueryRequest):
    return kg.query_drug_info(req.entity_name)


@app.post("/kg/disease/info")
async def disease_info(req: KGQueryRequest):
    return kg.query_disease_info(req.entity_name)


@app.post("/kg/interaction/check")
async def check_interaction(req: KGRelationRequest):
    return kg.check_interaction(req.drug_a, req.drug_b)


@app.post("/kg/health-plan")
async def health_plan(req: HealthPlanRequest):
    return {"plan": kg.get_health_check_plan(req.diseases)}


@app.get("/kg/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8007)
