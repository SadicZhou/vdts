"""数据采集智能体 - 实现感知→决策→执行→学习闭环

负责：
- 感知：接收多模态健康数据输入（文本、化验单、设备数据、语音）
- 决策：判断数据类型、选择处理策略、识别缺失字段
- 执行：调用对应的数据处理器，清洗-归一化-结构化
- 学习：根据数据质量和用户补全情况优化采集策略
"""
import json
from datetime import datetime
from enum import Enum
from shared.llm.client import chat_completion
from shared.llm.prompts import DATA_COLLECTION_SYSTEM
from shared.utils.logger import logger
from services.data_collection_agent.pipeline import DataCollectionPipeline, DataType


class DataCollectionAgent:
    """数据采集智能体"""

    def __init__(self, agent_id: str = "data_collection_agent_001"):
        self.agent_id = agent_id
        self.name = "数据采集智能体"
        self.pipeline = DataCollectionPipeline()
        self.collection_stats: dict[str, int] = {"total": 0, "success": 0, "incomplete": 0}

    # ---------- 1. 感知阶段 ----------
    async def perceive(self, data_input: str, patient_id: str, source: str = "patient_input") -> dict:
        """感知：接收原始数据输入，识别数据类型"""
        # 自动识别数据类型
        data_type = await self._classify_data_type(data_input)

        perception = {
            "patient_id": patient_id,
            "raw_data": data_input,
            "detected_type": data_type,
            "source": source,
            "input_length": len(data_input),
            "timestamp": datetime.now().isoformat(),
        }
        logger.info(f"[{self.name}] 感知: type={data_type.value}, len={perception['input_length']}")
        return perception

    # ---------- 2. 决策阶段 ----------
    async def decide(self, perception: dict) -> dict:
        """决策：选择处理策略，判断是否需要补充信息"""
        data_type = perception["detected_type"]
        quality_check = await self._pre_check_quality(perception["raw_data"], data_type)

        decision = {
            "data_type": data_type,
            "should_process": quality_check["processable"],
            "need_clarification": quality_check["need_clarification"],
            "clarification_questions": quality_check.get("questions", []),
            "processing_strategy": self._select_strategy(data_type),
            "expected_indicators": self._get_expected_indicators(data_type),
        }
        logger.info(f"[{self.name}] 决策: processable={decision['should_process']}, need_clarification={len(decision['clarification_questions'])}")
        return decision

    # ---------- 3. 执行阶段 ----------
    async def execute(self, perception: dict, decision: dict) -> dict:
        """执行：运行数据采集流水线"""
        if not decision["should_process"]:
            return {
                "status": "need_clarification",
                "questions": decision["clarification_questions"],
                "message": "需要补充以下信息以完成健康数据采集",
            }

        try:
            record = await self.pipeline.process(
                patient_id=perception["patient_id"],
                data=perception["raw_data"],
                data_type=decision["data_type"],
                source=perception["source"],
            )
            self.collection_stats["total"] += 1
            if record.quality_score >= 0.7:
                self.collection_stats["success"] += 1
            else:
                self.collection_stats["incomplete"] += 1

            execution_result = {
                "status": "success",
                "record": {
                    "patient_id": record.patient_id,
                    "data_type": record.data_type.value,
                    "structured_data": record.structured_data,
                    "indicators": record.indicators,
                    "quality_score": record.quality_score,
                    "missing_fields": record.missing_fields,
                    "processed_at": record.processed_at,
                },
                "message": f"数据采集完成，质量评分: {record.quality_score:.0%}",
            }
        except Exception as e:
            execution_result = {"status": "error", "message": f"数据采集失败: {str(e)}"}

        logger.info(f"[{self.name}] 执行: status={execution_result['status']}")
        return execution_result

    # ---------- 4. 学习阶段 ----------
    async def learn(self, execution_result: dict, user_feedback: dict | None = None) -> dict:
        """学习：根据采集质量和用户反馈优化采集策略"""
        feedback = user_feedback or {}
        learning = {
            "agent_id": self.agent_id,
            "quality_score": execution_result.get("record", {}).get("quality_score", 0),
            "missing_fields": execution_result.get("record", {}).get("missing_fields", []),
            "user_corrections": feedback.get("corrections", []),
            "improvement_notes": [],
            "stats": self.collection_stats,
            "timestamp": datetime.now().isoformat(),
        }

        # 学习：哪些字段经常缺失
        if learning["missing_fields"]:
            learning["improvement_notes"].append(f"建议优化对 {learning['missing_fields']} 的采集提示")

        logger.info(f"[{self.name}] 学习: quality={learning['quality_score']}, missing={len(learning['missing_fields'])}")
        return learning

    # ---------- 完整闭环 ----------
    async def run(self, data_input: str, patient_id: str, source: str = "patient_input", feedback: dict | None = None) -> dict:
        perception = await self.perceive(data_input, patient_id, source)
        decision = await self.decide(perception)
        execution = await self.execute(perception, decision)
        learning = await self.learn(execution, feedback)

        return {
            "agent": self.name,
            "agent_id": self.agent_id,
            "perception": perception,
            "decision": decision,
            "execution": execution,
            "learning": learning,
        }

    # ---------- 辅助方法 ----------
    async def _classify_data_type(self, data: str) -> DataType:
        """自动识别数据类型"""
        data_lower = data.lower()
        if any(kw in data for kw in ["化验", "检测", "指标", "报告", "mmol", "g/l", "10^9"]):
            return DataType.LAB_REPORT
        if any(kw in data_lower for kw in ["心率", "步数", "睡眠", "手表", "手环", "血糖仪"]):
            return DataType.DEVICE
        if any(kw in data for kw in ["体重", "身高", "血压", "体温", "bmi"]):
            return DataType.STRUCTURED
        return DataType.TEXT

    async def _pre_check_quality(self, data: str, data_type: DataType) -> dict:
        """预处理质量检查"""
        if not data or len(data.strip()) < 5:
            return {"processable": False, "need_clarification": True, "questions": ["请提供更详细的健康数据"]}
        return {"processable": True, "need_clarification": False, "questions": []}

    def _select_strategy(self, data_type: DataType) -> str:
        strategies = {
            DataType.TEXT: "nlp_extraction",
            DataType.LAB_REPORT: "lab_parsing",
            DataType.STRUCTURED: "direct_mapping",
            DataType.VOICE: "asr_then_nlp",
            DataType.DEVICE: "api_normalization",
        }
        return strategies.get(data_type, "generic")

    def _get_expected_indicators(self, data_type: DataType) -> list:
        indicators_map = {
            DataType.TEXT: ["symptoms", "duration", "severity"],
            DataType.LAB_REPORT: ["indicators[]", "reference_ranges", "abnormal_flags"],
            DataType.STRUCTURED: ["weight", "height", "blood_pressure", "heart_rate", "blood_sugar", "bmi"],
            DataType.DEVICE: ["heart_rate", "steps", "sleep_hours", "activity_minutes"],
            DataType.VOICE: ["transcription", "symptoms", "concerns"],
        }
        return indicators_map.get(data_type, [])


data_collection_agent = DataCollectionAgent()
