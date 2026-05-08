"""用药助手智能体 - FastAPI 服务入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from services.medication_agent.agent import medication_agent
from shared.utils.logger import logger


class MedicationRequest(BaseModel):
    patient_message: str = Field(..., description="患者输入", min_length=1, max_length=2000)
    patient_id: str | None = None
    medical_history: list[str] = Field(default_factory=list)
    current_medications: list[str] = Field(default_factory=list)
    allergies: list[str] = Field(default_factory=list)
    recent_health_data: dict = Field(default_factory=dict)


class MedicationResponse(BaseModel):
    agent: str
    agent_id: str
    final_response: str
    tool_results: list = []
    learning_record: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("用药助手智能体服务启动")
    yield
    logger.info("用药助手智能体服务关闭")


app = FastAPI(title="VDTS 用药助手智能体", version="0.1.0", lifespan=lifespan)


@app.post("/agent/medication/run", response_model=MedicationResponse)
async def run_medication_agent(req: MedicationRequest):
    """运行用药助手智能体完整闭环"""
    context = {
        "patient_id": req.patient_id,
        "medical_history": req.medical_history,
        "current_medications": req.current_medications,
        "allergies": req.allergies,
        "recent_health_data": req.recent_health_data,
    }
    result = await medication_agent.run(req.patient_message, context)
    return MedicationResponse(
        agent=result["agent"],
        agent_id=result["agent_id"],
        final_response=result["final_response"],
        tool_results=result["execution"].get("tool_results", []),
        learning_record=result["learning"],
    )


@app.get("/agent/medication/health")
async def health_check():
    return {"status": "healthy", "agent": "medication_agent"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
