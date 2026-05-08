"""多智能体调度引擎 - 任务编排器

核心能力：
1. 意图识别 - 分析用户请求，确定任务类型
2. 任务分解 - 将复杂任务拆分为子任务 DAG
3. 智能体分配 - 为每个子任务分配最优智能体
4. 依赖管理 - 管理子任务之间的执行顺序
"""
import json
from datetime import datetime
from shared.llm.client import chat_completion
from shared.llm.prompts import ORCHESTRATOR_SYSTEM
from shared.utils.logger import logger
from services.agent_engine.protocol.messaging import AgentMessage, MessageType, AgentRole


class TaskOrchestrator:
    """任务编排器"""

    def __init__(self, orchestrator_id: str = "orchestrator_001"):
        self.orchestrator_id = orchestrator_id
        self.agent_registry = {
            "medication_inquiry": AgentRole.MEDICATION,
            "health_data_input": AgentRole.DATA_COLLECTION,
            "intervention_request": AgentRole.INTERVENTION,
            "efficacy_query": AgentRole.EFFICACY,
            "emergency": AgentRole.ORCHESTRATOR,
        }

    async def process_request(self, user_input: str, patient_id: str, context: dict | None = None) -> dict:
        """处理用户请求 - 完整编排流程"""
        # Step 1: 意图识别
        intent = await self._identify_intent(user_input)

        # Step 2: 任务分解
        sub_tasks = await self._decompose_task(intent, user_input, context or {})

        # Step 3: 生成执行计划 (DAG)
        execution_plan = self._build_execution_plan(sub_tasks)

        # Step 4: 生成调度消息
        messages = self._generate_agent_messages(execution_plan, patient_id)

        result = {
            "orchestrator_id": self.orchestrator_id,
            "intent": intent,
            "sub_tasks": sub_tasks,
            "execution_plan": execution_plan,
            "messages": [m.to_json() for m in messages],
            "patient_id": patient_id,
            "timestamp": datetime.now().isoformat(),
        }
        logger.info(f"[编排器] 处理完成: intent={intent['intent_type']}, sub_tasks={len(sub_tasks)}")
        return result

    async def _identify_intent(self, user_input: str) -> dict:
        """意图识别"""
        prompt = f"分析以下用户输入，识别意图：\n{user_input}"
        llm_response = await chat_completion(
            system_prompt=ORCHESTRATOR_SYSTEM,
            user_message=prompt,
            temperature=0.1,
        )
        try:
            result = json.loads(llm_response)
            # 兼容 LLM 返回 intent 或 intent_type 两种格式
            if "intent_type" not in result and "intent" in result:
                result["intent_type"] = result.pop("intent")
            if "intent_type" not in result:
                return self._rule_based_intent(user_input)
            return result
        except json.JSONDecodeError:
            return self._rule_based_intent(user_input)

    async def _decompose_task(self, intent: dict, user_input: str, context: dict) -> list[dict]:
        """任务分解"""
        intent_type = intent.get("intent_type", "unknown")

        # 根据意图类型预设的分解模板
        templates = {
            "medication_inquiry": [
                {"id": "1", "type": "data_collection", "agent": "data_collection_agent", "action": "获取患者最新健康数据"},
                {"id": "2", "type": "knowledge_retrieval", "agent": "rag_service", "action": "检索用药知识"},
                {"id": "3", "type": "medication_advice", "agent": "medication_agent", "action": "生成用药建议", "depends_on": ["1", "2"]},
            ],
            "health_data_input": [
                {"id": "1", "type": "data_collection", "agent": "data_collection_agent", "action": "采集并结构化健康数据"},
                {"id": "2", "type": "efficacy_update", "agent": "efficacy_agent", "action": "更新疗效评估", "depends_on": ["1"]},
            ],
            "intervention_request": [
                {"id": "1", "type": "data_collection", "agent": "data_collection_agent", "action": "获取当前健康状态"},
                {"id": "2", "type": "intervention_planning", "agent": "intervention_agent", "action": "生成干预计划", "depends_on": ["1"]},
            ],
            "efficacy_query": [
                {"id": "1", "type": "data_collection", "agent": "data_collection_agent", "action": "获取历史健康数据"},
                {"id": "2", "type": "efficacy_assessment", "agent": "efficacy_agent", "action": "评估疗效并生成报告", "depends_on": ["1"]},
            ],
            "emergency": [
                {"id": "1", "type": "risk_assessment", "agent": "efficacy_agent", "action": "紧急风险评估"},
                {"id": "2", "type": "emergency_guidance", "agent": "medication_agent", "action": "紧急处理指导", "depends_on": ["1"]},
            ],
        }

        sub_tasks = templates.get(intent_type, [
            {"id": "1", "type": "general_response", "agent": "medication_agent", "action": "通用回复"},
        ])

        # 注入上下文
        for task in sub_tasks:
            task["input"] = user_input
            task["patient_id"] = context.get("patient_id", "")

        return sub_tasks

    def _build_execution_plan(self, sub_tasks: list[dict]) -> dict:
        """构建 DAG 执行计划"""
        # 拓扑排序：按依赖关系排列
        sorted_tasks = self._topological_sort(sub_tasks)

        # 识别可并行的任务
        parallel_groups = self._group_parallel_tasks(sorted_tasks)

        return {
            "total_tasks": len(sub_tasks),
            "execution_order": [t["id"] for t in sorted_tasks],
            "parallel_groups": parallel_groups,
            "estimated_steps": len(parallel_groups),
        }

    def _topological_sort(self, tasks: list[dict]) -> list[dict]:
        """简单拓扑排序"""
        sorted_ids = []
        visited = set()
        task_map = {t["id"]: t for t in tasks}

        def visit(task_id: str):
            if task_id in visited:
                return
            visited.add(task_id)
            task = task_map.get(task_id)
            if task:
                for dep_id in task.get("depends_on", []):
                    visit(dep_id)
            sorted_ids.append(task_id)

        for task in tasks:
            visit(task["id"])

        return [task_map[tid] for tid in sorted_ids if tid in task_map]

    def _group_parallel_tasks(self, sorted_tasks: list[dict]) -> list[list[str]]:
        """识别可并行的任务组"""
        groups = []
        completed = set()

        while len(completed) < len(sorted_tasks):
            current_group = []
            for task in sorted_tasks:
                if task["id"] in completed:
                    continue
                deps = task.get("depends_on", [])
                if all(d in completed for d in deps):
                    current_group.append(task["id"])
            if current_group:
                groups.append(current_group)
                completed.update(current_group)
            else:
                break

        return groups

    def _generate_agent_messages(self, execution_plan: dict, patient_id: str) -> list[AgentMessage]:
        """生成智能体调度消息"""
        messages = []
        for group in execution_plan["parallel_groups"]:
            for task_id in group:
                msg = AgentMessage(
                    from_agent=self.orchestrator_id,
                    to_agent=task_id,
                    msg_type=MessageType.REQUEST,
                    payload={"action": "execute_task", "task_id": task_id, "patient_id": patient_id},
                    priority=3,
                )
                messages.append(msg)
        return messages

    def _rule_based_intent(self, user_input: str) -> dict:
        """基于规则的意图识别（降级策略）"""
        u = user_input.lower()
        if any(kw in u for kw in ["药", "用药", "吃药", "服用", "禁忌", "副作用", "处方"]):
            return {"intent_type": "medication_inquiry", "confidence": 0.8}
        if any(kw in u for kw in ["血压", "血糖", "体温", "体检", "化验", "检查", "报告"]):
            return {"intent_type": "health_data_input", "confidence": 0.8}
        if any(kw in u for kw in ["计划", "方案", "干预", "建议", "康复"]):
            return {"intent_type": "intervention_request", "confidence": 0.7}
        if any(kw in u for kw in ["效果", "疗效", "评估", "改善"]):
            return {"intent_type": "efficacy_query", "confidence": 0.7}
        if any(kw in u for kw in ["紧急", "疼", "痛", "出血", "晕", "呼吸困难"]):
            return {"intent_type": "emergency", "confidence": 0.9}
        return {"intent_type": "medication_inquiry", "confidence": 0.5}


orchestrator = TaskOrchestrator()
