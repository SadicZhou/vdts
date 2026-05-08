"""用药记录模型"""
import uuid
from datetime import datetime, date
from sqlalchemy import String, DateTime, Date, Text, Float, Integer, func
from sqlalchemy.orm import Mapped, mapped_column
from shared.database import Base


class MedicationRecord(Base):
    __tablename__ = "medication_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    drug_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dosage: Mapped[str] = mapped_column(String(100), nullable=False)  # 剂量
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)  # 频次
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=True)
    purpose: Mapped[str] = mapped_column(Text, nullable=True)  # 用药目的
    side_effects: Mapped[str] = mapped_column(Text, nullable=True)  # 不良反应 JSON
    adherence: Mapped[float] = mapped_column(Float, default=1.0)  # 依从性 0-1
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class DrugInteraction(Base):
    """药物相互作用库"""
    __tablename__ = "drug_interactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    drug_a: Mapped[str] = mapped_column(String(200), nullable=False)
    drug_b: Mapped[str] = mapped_column(String(200), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)  # mild/moderate/severe/contraindicated
    description: Mapped[str] = mapped_column(Text, nullable=False)
    recommendation: Mapped[str] = mapped_column(Text, nullable=False)


class DrugContraindication(Base):
    """用药禁忌"""
    __tablename__ = "drug_contraindications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    drug_name: Mapped[str] = mapped_column(String(200), nullable=False)
    condition: Mapped[str] = mapped_column(String(200), nullable=False)  # 禁忌症
    risk_level: Mapped[str] = mapped_column(String(20), nullable=False)  # warning/contraindicated
    description: Mapped[str] = mapped_column(Text, nullable=False)
