"""强化学习优化服务 - FastAPI 入口"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel
from services.rl_optimizer.models.dqn_trainer import trainer
from services.rl_optimizer.mdp.health_mdp import HealthState, HealthEnvironment
from services.rl_optimizer.flywheel.efficacy_flywheel import flywheel
from shared.utils.logger import logger
import numpy as np


class TrainRequest(BaseModel):
    episodes: int = 500


class PolicyRequest(BaseModel):
    blood_pressure: float = 145.0
    blood_sugar: float = 7.5
    heart_rate: float = 80.0
    bmi: float = 26.0
    adherence: float = 0.7
    risk_score: float = 0.5


class FlywheelCycleRequest(BaseModel):
    patient_id: str
    state_before: dict
    intervention: dict
    state_after: dict
    efficacy_score: float
    attribution: list = []
    rl_state: list = []
    rl_action: int = 0
    rl_reward: float = 0.0
    rl_next_state: list = []


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("强化学习优化服务启动")
    yield


app = FastAPI(title="VDTS 强化学习优化器", version="0.1.0", lifespan=lifespan)


@app.post("/rl/train")
async def train(req: TrainRequest):
    """训练 DQN 模型"""
    result = trainer.train(episodes=req.episodes, verbose=True)
    return result


@app.post("/rl/policy")
async def get_policy(req: PolicyRequest):
    """获取最优干预策略"""
    state = HealthState(
        blood_pressure=req.blood_pressure,
        blood_sugar=req.blood_sugar,
        heart_rate=req.heart_rate,
        bmi=req.bmi,
        adherence=req.adherence,
        risk_score=req.risk_score,
    )
    result = trainer.get_optimal_policy(state.normalize())
    result["raw_state"] = state.to_array().tolist()
    return result


@app.get("/rl/status")
async def status():
    return {
        "episodes_trained": len(trainer.episode_rewards),
        "latest_rewards": trainer.episode_rewards[-10:] if trainer.episode_rewards else [],
        "epsilon": trainer.epsilon,
        "buffer_size": len(trainer.replay_buffer),
    }


@app.post("/rl/flywheel/cycle")
async def record_cycle(req: FlywheelCycleRequest):
    """记录疗效飞轮循环"""
    cycle_id = flywheel.start_cycle(req.patient_id, req.state_before, req.intervention)
    flywheel.complete_cycle(
        cycle_id, req.state_after, req.efficacy_score, req.attribution,
        req.rl_state, req.rl_action, req.rl_reward, req.rl_next_state,
    )
    return {"cycle_id": cycle_id, "status": "recorded"}


@app.get("/rl/flywheel/report")
async def get_report(patient_id: str | None = None):
    return flywheel.get_attribution_report(patient_id)


@app.get("/rl/flywheel/summary")
async def flywheel_summary():
    return flywheel.summary()


@app.get("/rl/health")
async def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8008)
