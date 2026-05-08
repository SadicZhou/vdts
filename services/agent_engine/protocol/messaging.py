"""多智能体调度引擎 - 通信协议定义

VDTS 智能体间通信采用异步消息协议，基于 Redis Pub/Sub：
{
    "task_id": "uuid",
    "from_agent": "medication_agent",
    "to_agent": "efficacy_agent",
    "type": "request|response|event|broadcast",
    "payload": {},
    "priority": 1-5,
    "timestamp": "iso8601"
}
"""
import json
import uuid
from datetime import datetime, timezone
from enum import Enum
from dataclasses import dataclass, field
from typing import Any


class MessageType(Enum):
    REQUEST = "request"
    RESPONSE = "response"
    EVENT = "event"
    BROADCAST = "broadcast"
    ERROR = "error"


class AgentRole(Enum):
    MEDICATION = "medication_agent"
    DATA_COLLECTION = "data_collection_agent"
    INTERVENTION = "intervention_agent"
    EFFICACY = "efficacy_agent"
    KNOWLEDGE = "knowledge_agent"
    ORCHESTRATOR = "orchestrator"


@dataclass
class AgentMessage:
    """智能体通信消息"""
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    from_agent: str = ""
    to_agent: str = ""
    msg_type: MessageType = MessageType.REQUEST
    payload: dict = field(default_factory=dict)
    priority: int = 3  # 1-5，1=最高（用药安全）
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    correlation_id: str | None = None  # 关联请求-响应

    def to_json(self) -> str:
        return json.dumps({
            "task_id": self.task_id,
            "from_agent": self.from_agent,
            "to_agent": self.to_agent,
            "type": self.msg_type.value,
            "payload": self.payload,
            "priority": self.priority,
            "timestamp": self.timestamp,
            "correlation_id": self.correlation_id,
        }, ensure_ascii=False)

    @classmethod
    def from_json(cls, data: str) -> "AgentMessage":
        obj = json.loads(data)
        return cls(
            task_id=obj["task_id"],
            from_agent=obj["from_agent"],
            to_agent=obj["to_agent"],
            msg_type=MessageType(obj["type"]),
            payload=obj["payload"],
            priority=obj.get("priority", 3),
            timestamp=obj["timestamp"],
            correlation_id=obj.get("correlation_id"),
        )


# 预定义事件类型
EVENT_TYPES = {
    "medication_reminder_due": "用药提醒到期",
    "health_data_received": "收到新的健康数据",
    "intervention_completed": "干预任务完成",
    "efficacy_assessment_ready": "疗效评估已生成",
    "patient_risk_alert": "患者风险预警",
    "agent_error": "智能体执行错误",
    "task_completed": "任务完成",
    "task_failed": "任务失败",
}


# 优先级定义
PRIORITY_LEVELS = {
    1: "紧急 - 用药安全 / 生命危险",
    2: "高 - 重要健康风险",
    3: "中 - 常规健康管理",
    4: "低 - 健康建议",
    5: "最低 - 信息推送",
}
