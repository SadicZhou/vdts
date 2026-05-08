"""数据采集智能体 - FastAPI 服务入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from services.data_collection_agent.agent import data_collection_agent
from shared.utils.logger import logger


class DataCollectionRequest(BaseModel):
    data_input: str = Field(..., description="原始健康数据", min_length=1)
    patient_id: str = Field(..., description="患者ID")
    source: str = Field(default="patient_input", description="数据来源")


class DataCollectionResponse(BaseModel):
    agent: str
    agent_id: str
    status: str
    record: dict | None = None
    questions: list[str] = []
    message: str = ""


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("数据采集智能体服务启动")
    yield
    logger.info("数据采集智能体服务关闭")


app = FastAPI(title="VDTS 数据采集智能体", version="0.1.0", lifespan=lifespan)


@app.post("/agent/data-collection/run", response_model=DataCollectionResponse)
async def run_data_collection(req: DataCollectionRequest):
    """运行数据采集智能体完整闭环"""
    result = await data_collection_agent.run(
        data_input=req.data_input,
        patient_id=req.patient_id,
        source=req.source,
    )
    execution = result["execution"]
    return DataCollectionResponse(
        agent=result["agent"],
        agent_id=result["agent_id"],
        status=execution.get("status", "unknown"),
        record=execution.get("record"),
        questions=execution.get("questions", []),
        message=execution.get("message", ""),
    )


@app.get("/agent/data-collection/stats")
async def get_stats():
    return {"agent": "data_collection_agent", "stats": data_collection_agent.collection_stats}


@app.get("/agent/data-collection/health")
async def health_check():
    return {"status": "healthy", "agent": "data_collection_agent"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)
