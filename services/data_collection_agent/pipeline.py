"""多模态数据采集流水线

处理流程：采集 → 清洗 → 归一化 → 标准化 → 健康档案 → 特征库 → 模型输入
"""
import json
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
from shared.utils.logger import logger
from services.data_collection_agent.processors.text_processor import extract_health_indicators, parse_vital_sign
from services.data_collection_agent.processors.lab_report_processor import parse_lab_report


class DataType(Enum):
    TEXT = "text"            # 自由文本（症状描述）
    STRUCTURED = "structured"  # 结构化数据（身高体重血压等）
    LAB_REPORT = "lab_report"  # 化验单
    VOICE = "voice"           # 语音转文本
    DEVICE = "device"         # 可穿戴设备数据


@dataclass
class HealthDataRecord:
    """标准化健康数据记录"""
    patient_id: str
    data_type: DataType
    source: str
    raw_data: dict
    cleaned_data: dict = field(default_factory=dict)
    structured_data: dict = field(default_factory=dict)
    indicators: dict = field(default_factory=dict)
    quality_score: float = 0.0
    missing_fields: list = field(default_factory=list)
    processed_at: str = ""


class DataCollectionPipeline:
    """多模态数据采集流水线"""

    async def process(self, patient_id: str, data: str, data_type: DataType, source: str = "patient_input") -> HealthDataRecord:
        record = HealthDataRecord(
            patient_id=patient_id,
            data_type=data_type,
            source=source,
            raw_data={"content": data, "type": data_type.value},
        )

        # Step 1: 清洗
        record = await self._clean(record)

        # Step 2: 归一化
        record = await self._normalize(record)

        # Step 3: 结构化
        record = await self._structure(record)

        # Step 4: 质量评估
        record = await self._assess_quality(record)

        record.processed_at = datetime.now().isoformat()
        logger.info(f"数据采集完成: patient={patient_id}, type={data_type.value}, quality={record.quality_score}")
        return record

    async def _clean(self, record: HealthDataRecord) -> HealthDataRecord:
        """数据清洗：去噪、去重、格式统一"""
        content = record.raw_data.get("content", "")
        if isinstance(content, str):
            content = content.strip()
            # 移除特殊字符（保留中文、英文、数字、常用标点）
            import re
            content = re.sub(r"[^一-龥a-zA-Z0-9\s，。：:；;、（）()%/\-+.\d]", "", content)
        record.cleaned_data = {"content": content}
        return record

    async def _normalize(self, record: HealthDataRecord) -> HealthDataRecord:
        """数据归一化：统一单位、标准化表达"""
        content = record.cleaned_data.get("content", "")
        replacements = {
            "高压": "收缩压", "低压": "舒张压",
            "空腹": "空腹血糖", "餐后": "餐后血糖",
            "℃": "", "度": "", "次/分": "",
        }
        if isinstance(content, str):
            for old, new in replacements.items():
                content = content.replace(old, new)
        record.cleaned_data["content"] = content

        # 解析生命体征数值
        vitals = parse_vital_sign(content) if isinstance(content, str) else {}
        record.indicators.update(vitals)
        return record

    async def _structure(self, record: HealthDataRecord) -> HealthDataRecord:
        """数据结构化：转为标准 JSON 格式"""
        content = record.cleaned_data.get("content", "")

        if record.data_type == DataType.LAB_REPORT:
            parsed = await parse_lab_report(content)
            record.structured_data = parsed
        elif record.data_type == DataType.TEXT:
            extracted = await extract_health_indicators(content)
            record.structured_data = extracted
        elif record.data_type == DataType.STRUCTURED:
            try:
                record.structured_data = json.loads(content) if isinstance(content, str) else content
            except json.JSONDecodeError:
                record.structured_data = {"value": content}
        else:
            record.structured_data = {"content": content}

        return record

    async def _assess_quality(self, record: HealthDataRecord) -> HealthDataRecord:
        """数据质量评估：完整性、一致性、时效性"""
        score = 1.0
        missing = []

        # 检查关键字段完整性
        required_fields = ["symptoms", "vital_signs"]
        if record.data_type == DataType.TEXT:
            sd = record.structured_data or {}
            if not sd.get("symptoms"):
                score -= 0.3
                missing.append("未识别到明确症状")

        if record.data_type == DataType.LAB_REPORT:
            sd = record.structured_data or {}
            if not sd.get("indicators"):
                score -= 0.5
                missing.append("未能解析化验指标")

        # 时间戳检查
        if not record.processed_at:
            record.processed_at = datetime.now().isoformat()

        record.quality_score = max(0.0, min(1.0, score))
        record.missing_fields = missing
        return record


# 全局单例
pipeline = DataCollectionPipeline()
