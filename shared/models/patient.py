"""患者模型"""
import uuid
from datetime import date, datetime
from sqlalchemy import String, Date, DateTime, Float, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from shared.database import Base


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    gender: Mapped[str] = mapped_column(String(10), nullable=False)  # 男/女
    birth_date: Mapped[date] = mapped_column(Date, nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=True)
    medical_history: Mapped[str] = mapped_column(Text, nullable=True)  # 既往病史 JSON
    allergies: Mapped[str] = mapped_column(Text, nullable=True)  # 过敏史 JSON
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class HealthRecord(Base):
    """健康档案 - 多模态数据"""
    __tablename__ = "health_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    record_type: Mapped[str] = mapped_column(String(50), nullable=False)  # text/structured/lab_report/voice/device
    data_source: Mapped[str] = mapped_column(String(100), nullable=True)  # 数据来源
    content: Mapped[str] = mapped_column(Text, nullable=False)  # 原始内容
    structured_data: Mapped[str] = mapped_column(Text, nullable=True)  # 结构化后 JSON
    # 关键健康指标
    blood_pressure: Mapped[str] = mapped_column(String(20), nullable=True)  # 血压
    heart_rate: Mapped[float] = mapped_column(Float, nullable=True)
    blood_sugar: Mapped[float] = mapped_column(Float, nullable=True)
    weight: Mapped[float] = mapped_column(Float, nullable=True)
    height: Mapped[float] = mapped_column(Float, nullable=True)
    bmi: Mapped[float] = mapped_column(Float, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
