"""健康干预智能体 - 实现感知→决策→执行→学习闭环

负责：
- 感知：获取患者健康状态、用药记录、疗效数据
- 决策：生成个性化干预计划（用药、饮食、运动、复查）
- 执行：推送干预任务，生成提醒
- 学习：根据依从性和疗效反馈优化干预策略
"""
import json
from datetime import datetime, date
from shared.llm.client import chat_completion
from shared.llm.prompts import INTERVENTION_SYSTEM
from shared.utils.logger import logger


class InterventionAgent:
    """健康干预智能体"""

    def __init__(self, agent_id: str = "intervention_agent_001"):
        self.agent_id = agent_id
        self.name = "健康干预智能体"
        self.intervention_history: list[dict] = []
        self.strategy_weights = {
            "medication_reminder": 1.0,
            "diet_advice": 0.8,
            "exercise_plan": 0.7,
            "recheck_reminder": 0.9,
        }

    # ---------- 1. 感知 ----------
    async def perceive(self, patient_id: str, health_context: dict) -> dict:
        perception = {
            "patient_id": patient_id,
            "health_status": health_context.get("health_status", {}),
            "current_medications": health_context.get("medications", []),
            "recent_efficacy": health_context.get("efficacy", {}),
            "lifestyle": health_context.get("lifestyle", {}),
            "risk_factors": health_context.get("risk_factors", []),
            "timestamp": datetime.now().isoformat(),
        }
        logger.info(f"[{self.name}] 感知: patient={patient_id}, risk_factors={len(perception['risk_factors'])}")
        return perception

    # ---------- 2. 决策 ----------
    async def decide(self, perception: dict) -> dict:
        # 构建 LLM 决策请求
        prompt = self._build_intervention_prompt(perception)
        llm_response = await chat_completion(
            system_prompt=INTERVENTION_SYSTEM,
            user_message=prompt,
            temperature=0.4,
        )

        try:
            plan_data = json.loads(llm_response)
        except json.JSONDecodeError:
            plan_data = self._generate_fallback_plan(perception)

        # 计算优先级
        plan_data["priority"] = self._calculate_priority(perception)
        plan_data["agent_generated"] = self.agent_id
        plan_data["generated_at"] = datetime.now().isoformat()

        logger.info(f"[{self.name}] 决策: type={plan_data.get('plan_type')}, priority={plan_data['priority']}")
        return plan_data

    # ---------- 3. 执行 ----------
    async def execute(self, decision: dict) -> dict:
        tasks = decision.get("tasks", [])
        executed_tasks = []

        for task in tasks:
            task_result = {
                "task": task,
                "schedule": self._generate_task_schedule(task),
                "notification": self._build_notification(task),
                "status": "scheduled",
            }
            executed_tasks.append(task_result)

        execution = {
            "plan_id": f"plan_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "plan_type": decision.get("plan_type"),
            "title": decision.get("title"),
            "priority": decision.get("priority"),
            "tasks": executed_tasks,
            "status": "active",
            "created_at": decision.get("generated_at"),
        }
        logger.info(f"[{self.name}] 执行: {len(executed_tasks)} 个任务已生成")
        return execution

    # ---------- 4. 学习 ----------
    async def learn(self, execution: dict, feedback: dict | None = None) -> dict:
        feedback = feedback or {}
        adherence = feedback.get("adherence", 1.0)
        efficacy_change = feedback.get("efficacy_change", 0.0)

        # 调整策略权重
        for task in execution.get("tasks", []):
            task_type = task.get("task", {}).get("type", "")
            if task_type in self.strategy_weights:
                # 根据依从性和疗效调整权重
                adjustment = 0.1 * (adherence - 0.5) + 0.05 * efficacy_change
                self.strategy_weights[task_type] = max(0.1, min(2.0, self.strategy_weights[task_type] + adjustment))

        learning = {
            "agent_id": self.agent_id,
            "adherence": adherence,
            "efficacy_change": efficacy_change,
            "updated_weights": dict(self.strategy_weights),
            "timestamp": datetime.now().isoformat(),
        }
        self.intervention_history.append(learning)
        logger.info(f"[{self.name}] 学习: adherence={adherence}, efficacy_change={efficacy_change}")
        return learning

    # ---------- 完整闭环 ----------
    async def run(self, patient_id: str, health_context: dict, feedback: dict | None = None) -> dict:
        perception = await self.perceive(patient_id, health_context)
        decision = await self.decide(perception)
        execution = await self.execute(decision)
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
    def _build_intervention_prompt(self, perception: dict) -> str:
        parts = ["请根据以下患者信息生成个性化干预计划："]
        hs = perception.get("health_status", {})
        if hs:
            parts.append(f"健康状态：{json.dumps(hs, ensure_ascii=False)}")
        meds = perception.get("current_medications", [])
        if meds:
            parts.append(f"当前用药：{', '.join(meds)}")
        risks = perception.get("risk_factors", [])
        if risks:
            parts.append(f"风险因素：{', '.join(risks)}")
        return "\n".join(parts)

    def _calculate_priority(self, perception: dict) -> int:
        """计算干预优先级 1-5"""
        priority = 3  # 默认中等
        risks = perception.get("risk_factors", [])
        if any(r in risks for r in ["高血压危象", "糖尿病急性并发症", "严重心律失常"]):
            priority = 1
        elif any(r in risks for r in ["血压偏高", "血糖偏高", "依从性差"]):
            priority = 2
        return priority

    def _generate_fallback_plan(self, perception: dict) -> dict:
        return {
            "plan_type": "composite",
            "title": "综合健康管理计划",
            "tasks": [
                {"type": "medication_reminder", "description": "按时服药", "frequency": "每日", "priority": 1},
                {"type": "health_monitoring", "description": "每日监测血压/血糖", "frequency": "每日", "priority": 1},
                {"type": "diet_advice", "description": "低盐低脂饮食", "frequency": "持续", "priority": 2},
                {"type": "exercise_plan", "description": "每周150分钟中等强度运动", "frequency": "每周", "priority": 2},
                {"type": "recheck_reminder", "description": "定期复查", "frequency": "每月", "priority": 2},
            ],
        }

    def _generate_task_schedule(self, task: dict) -> str:
        freq = task.get("frequency", "每日")
        schedules = {"每日": "每天 08:00", "每周": "每周一 09:00", "每月": "每月1日 09:00", "持续": "持续提醒"}
        return schedules.get(freq, "每天 08:00")

    def _build_notification(self, task: dict) -> str:
        return f"[VDTS 健康干预] {task.get('description', '健康提醒')}"


intervention_agent = InterventionAgent()
