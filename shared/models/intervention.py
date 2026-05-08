"""干预计划 & 疗效评估模型"""
import uuid
from datetime import datetime, date
from sqlalchemy import String, DateTime, Date, Text, Float, Integer, func
from sqlalchemy.orm import Mapped, mapped_column
from shared.database import Base


class InterventionPlan(Base):
    __tablename__ = "intervention_plans"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    plan_type: Mapped[str] = mapped_column(String(50), nullable=False)  # medication/diet/exercise/recheck/composite
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    tasks: Mapped[str] = mapped_column(Text, nullable=False)  # 子任务 JSON
    priority: Mapped[int] = mapped_column(Integer, default=3)  # 1-5，1最高
    status: Mapped[str] = mapped_column(String(20), default="active")  # active/completed/cancelled
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=True)
    agent_generated: Mapped[str] = mapped_column(String(100), nullable=True)  # 生成该计划的智能体
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class EfficacyAssessment(Base):
    __tablename__ = "efficacy_assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    intervention_plan_id: Mapped[str] = mapped_column(String(36), nullable=True)
    assessment_period: Mapped[str] = mapped_column(String(50), nullable=False)  # 评估周期
    health_score_before: Mapped[float] = mapped_column(Float, nullable=True)
    health_score_after: Mapped[float] = mapped_column(Float, nullable=True)
    adherence_score: Mapped[float] = mapped_column(Float, nullable=True)  # 依从性评分
    efficacy_score: Mapped[float] = mapped_column(Float, nullable=True)  # 疗效评分 0-100
    indicators_change: Mapped[str] = mapped_column(Text, nullable=True)  # 指标变化 JSON
    risk_level: Mapped[str] = mapped_column(String(20), nullable=True)  # low/medium/high
    recommendation: Mapped[str] = mapped_column(Text, nullable=True)
    attribution: Mapped[str] = mapped_column(Text, nullable=True)  # 疗效归因分析 JSON
    assessed_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=func.now())


class AgentTask(Base):
    """智能体任务记录"""
    __tablename__ = "agent_tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    parent_task_id: Mapped[str] = mapped_column(String(36), nullable=True, index=True)
    agent_name: Mapped[str] = mapped_column(String(100), nullable=False)
    task_type: Mapped[str] = mapped_column(String(50), nullable=False)  # perceive/decide/execute/learn
    input_data: Mapped[str] = mapped_column(Text, nullable=True)  # 输入 JSON
    output_data: Mapped[str] = mapped_column(Text, nullable=True)  # 输出 JSON
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending/running/completed/failed
    priority: Mapped[int] = mapped_column(Integer, default=3)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    completed_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)


class RLExperience(Base):
    """强化学习经验回放"""
    __tablename__ = "rl_experiences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    state: Mapped[str] = mapped_column(Text, nullable=False)  # 状态 JSON
    action: Mapped[str] = mapped_column(Text, nullable=False)  # 动作 JSON
    reward: Mapped[float] = mapped_column(Float, nullable=False)
    next_state: Mapped[str] = mapped_column(Text, nullable=False)  # 下一状态 JSON
    done: Mapped[bool] = mapped_column(default=False)
    model_version: Mapped[str] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
