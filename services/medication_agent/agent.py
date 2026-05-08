"""用药助手智能体 - 实现感知→决策→执行→学习闭环

VDTS 核心智能体之一，负责：
- 感知：接收患者症状/用药咨询，获取患者病史和用药记录
- 决策：基于 LLM + 医疗知识库 + RAG，推理用药建议
- 执行：调用工具（药物相互作用检查、禁忌症检查、用药提醒生成）
- 学习：收集患者依从性和疗效反馈，更新建议策略
"""
import json
from datetime import datetime
from typing import Any
from shared.llm.client import chat_completion, chat_with_tools
from shared.llm.prompts import MEDICATION_ASSISTANT_SYSTEM
from shared.utils.logger import logger


# ---------- 工具定义 (Function Calling) ----------

MEDICATION_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_drug_interaction",
            "description": "检查两种药物之间的相互作用",
            "parameters": {
                "type": "object",
                "properties": {
                    "drug_a": {"type": "string", "description": "药物A名称"},
                    "drug_b": {"type": "string", "description": "药物B名称"},
                },
                "required": ["drug_a", "drug_b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_contraindication",
            "description": "检查药物对特定人群/病症的禁忌",
            "parameters": {
                "type": "object",
                "properties": {
                    "drug_name": {"type": "string", "description": "药物名称"},
                    "patient_condition": {"type": "string", "description": "患者病症或特殊情况"},
                },
                "required": ["drug_name", "patient_condition"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "generate_medication_reminder",
            "description": "生成用药提醒计划",
            "parameters": {
                "type": "object",
                "properties": {
                    "drug_name": {"type": "string", "description": "药物名称"},
                    "dosage": {"type": "string", "description": "剂量"},
                    "frequency": {"type": "string", "description": "服药频次"},
                    "duration_days": {"type": "integer", "description": "服药天数"},
                    "notes": {"type": "string", "description": "注意事项"},
                },
                "required": ["drug_name", "dosage", "frequency", "duration_days"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_medical_knowledge",
            "description": "搜索医疗知识库获取药品说明、用法、副作用等信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "搜索关键词"},
                    "category": {"type": "string", "description": "分类: drug_info/side_effect/usage/contraindication"},
                },
                "required": ["query"],
            },
        },
    },
]

# ---------- 工具实现 ----------

DRUG_INTERACTIONS_DB = {
    ("阿司匹林", "布洛芬"): {"severity": "moderate", "desc": "增加胃肠道出血风险", "recommendation": "避免联用，或在医生指导下间隔服用"},
    ("阿司匹林", "华法林"): {"severity": "severe", "desc": "显著增加出血风险", "recommendation": "禁止联用"},
    ("头孢类", "酒精"): {"severity": "severe", "desc": "双硫仑样反应", "recommendation": "服药期间及停药7天内禁止饮酒"},
    ("二甲双胍", "碘造影剂"): {"severity": "moderate", "desc": "增加乳酸酸中毒风险", "recommendation": "造影前后48小时停用二甲双胍"},
    ("他汀类", "葡萄柚"): {"severity": "mild", "desc": "增加他汀血药浓度，增加肌肉损伤风险", "recommendation": "避免大量食用葡萄柚"},
}

DRUG_CONTRAINDICATIONS_DB = {
    ("阿司匹林", "胃溃疡"): {"risk": "contraindicated", "desc": "可能加重溃疡出血"},
    ("布洛芬", "肾功能不全"): {"risk": "contraindicated", "desc": "可能加重肾损伤"},
    ("二甲双胍", "严重肝功能不全"): {"risk": "contraindicated", "desc": "增加乳酸酸中毒风险"},
    ("普萘洛尔", "哮喘"): {"risk": "contraindicated", "desc": "可能诱发支气管痉挛"},
    ("ACEI类", "妊娠"): {"risk": "contraindicated", "desc": "可能导致胎儿畸形"},
}


async def execute_tool(name: str, arguments: dict) -> str:
    """执行工具调用"""
    if name == "check_drug_interaction":
        key = (arguments["drug_a"], arguments["drug_b"])
        key_rev = (arguments["drug_b"], arguments["drug_a"])
        result = DRUG_INTERACTIONS_DB.get(key) or DRUG_INTERACTIONS_DB.get(key_rev)
        if result:
            return json.dumps({"found": True, **result}, ensure_ascii=False)
        return json.dumps({"found": False, "message": "未查到已知相互作用，但仍建议咨询医生"}, ensure_ascii=False)

    if name == "check_contraindication":
        key = (arguments["drug_name"], arguments["patient_condition"])
        result = DRUG_CONTRAINDICATIONS_DB.get(key)
        if result:
            return json.dumps({"found": True, **result}, ensure_ascii=False)
        return json.dumps({"found": False, "message": "未查到明确禁忌，但仍需遵医嘱"}, ensure_ascii=False)

    if name == "generate_medication_reminder":
        plan = {
            "drug_name": arguments["drug_name"],
            "dosage": arguments["dosage"],
            "frequency": arguments["frequency"],
            "duration_days": arguments["duration_days"],
            "reminders": _generate_reminder_schedule(arguments["frequency"], arguments["duration_days"]),
            "notes": arguments.get("notes", ""),
            "created_at": datetime.now().isoformat(),
        }
        return json.dumps(plan, ensure_ascii=False)

    if name == "search_medical_knowledge":
        return json.dumps({
            "query": arguments["query"],
            "results": [
                {"title": "药品说明书数据库", "snippet": f"关于 {arguments['query']} 的说明：请参考国家药品监督管理局最新版说明书，本品需在医师指导下使用。"}
            ],
            "disclaimer": "此为模拟知识库结果，实际生产需接入真实医疗知识库",
        }, ensure_ascii=False)

    return json.dumps({"error": f"未知工具: {name}"})


def _generate_reminder_schedule(frequency: str, duration_days: int) -> list:
    """生成用药提醒时间表"""
    schedules = {
        "每日一次": ["08:00"],
        "每日两次": ["08:00", "20:00"],
        "每日三次": ["08:00", "14:00", "20:00"],
        "每8小时": ["06:00", "14:00", "22:00"],
        "每6小时": ["06:00", "12:00", "18:00", "24:00"],
    }
    times = schedules.get(frequency, ["08:00"])
    return [{"day": d + 1, "time": t} for d in range(duration_days) for t in times]


# ============== 用药助手智能体核心 ==============

class MedicationAgent:
    """用药助手智能体 - 完整闭环实现"""

    def __init__(self, agent_id: str = "medication_agent_001"):
        self.agent_id = agent_id
        self.name = "用药助手智能体"
        self.tools = MEDICATION_TOOLS
        self.system_prompt = MEDICATION_ASSISTANT_SYSTEM
        self.feedback_history: list[dict] = []

    # ---------- 1. 感知阶段 ----------
    async def perceive(self, patient_input: str, patient_context: dict | None = None) -> dict:
        """感知：接收患者输入，聚合患者上下文信息"""
        context = patient_context or {}
        perception = {
            "patient_message": patient_input,
            "patient_id": context.get("patient_id"),
            "medical_history": context.get("medical_history", []),
            "current_medications": context.get("current_medications", []),
            "allergies": context.get("allergies", []),
            "recent_health_data": context.get("recent_health_data", {}),
            "timestamp": datetime.now().isoformat(),
        }
        logger.info(f"[{self.name}] 感知阶段完成: {patient_input[:50]}...")
        return perception

    # ---------- 2. 决策阶段 ----------
    async def decide(self, perception: dict) -> dict:
        """决策：基于 LLM + 知识库推理，决定下一步动作"""
        user_msg = self._build_decision_prompt(perception)
        llm_response = await chat_with_tools(
            system_prompt=self.system_prompt,
            user_message=user_msg,
            tools=self.tools,
        )
        decision = {
            "response_type": llm_response["type"],
            "content": llm_response.get("content", ""),
            "tool_calls": llm_response.get("calls", []),
            "perception_ref": perception["timestamp"],
        }
        logger.info(f"[{self.name}] 决策阶段完成: type={decision['response_type']}")
        return decision

    # ---------- 3. 执行阶段 ----------
    async def execute(self, decision: dict) -> dict:
        """执行：调用工具、生成最终回复"""
        results = {"text_response": "", "tool_results": [], "reminders": []}

        if decision["response_type"] == "tool_call":
            for call in decision["tool_calls"]:
                try:
                    args = json.loads(call["arguments"]) if isinstance(call["arguments"], str) else call["arguments"]
                    tool_result = await execute_tool(call["name"], args)
                    results["tool_results"].append({
                        "tool": call["name"],
                        "arguments": args,
                        "result": json.loads(tool_result) if isinstance(tool_result, str) else tool_result,
                    })
                except Exception as e:
                    results["tool_results"].append({"tool": call["name"], "error": str(e)})

            # 用工具结果生成最终回答
            tool_context = json.dumps(results["tool_results"], ensure_ascii=False)
            final_answer = await chat_completion(
                system_prompt=self.system_prompt,
                user_message=f"工具调用结果：{tool_context}\n请基于结果给出最终用药建议（含免责声明）。",
            )
            results["text_response"] = final_answer
        else:
            results["text_response"] = decision["content"]

        logger.info(f"[{self.name}] 执行阶段完成: 调用 {len(results['tool_results'])} 个工具")
        return results

    # ---------- 4. 学习阶段 ----------
    async def learn(self, execution_result: dict, feedback: dict | None = None) -> dict:
        """学习：收集反馈，更新经验"""
        feedback = feedback or {}
        learning_record = {
            "agent_id": self.agent_id,
            "execution_summary": {
                "tool_calls_count": len(execution_result.get("tool_results", [])),
                "response_length": len(execution_result.get("text_response", "")),
            },
            "user_feedback": feedback.get("rating"),  # 1-5 评分
            "adherence": feedback.get("adherence"),  # 患者依从性
            "outcome": feedback.get("outcome"),  # 实际疗效
            "timestamp": datetime.now().isoformat(),
        }
        self.feedback_history.append(learning_record)
        logger.info(f"[{self.name}] 学习阶段完成: 反馈={feedback.get('rating')}")
        return learning_record

    # ---------- 完整闭环 ----------
    async def run(self, patient_input: str, patient_context: dict | None = None, feedback: dict | None = None) -> dict:
        """运行完整感知→决策→执行→学习闭环"""
        perception = await self.perceive(patient_input, patient_context)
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
            "final_response": execution["text_response"],
        }

    def _build_decision_prompt(self, perception: dict) -> str:
        parts = [f"患者问题：{perception['patient_message']}"]
        if perception["medical_history"]:
            parts.append(f"既往病史：{', '.join(perception['medical_history'])}")
        if perception["current_medications"]:
            parts.append(f"当前用药：{', '.join(perception['current_medications'])}")
        if perception["allergies"]:
            parts.append(f"过敏史：{', '.join(perception['allergies'])}")
        if perception["recent_health_data"]:
            parts.append(f"近期健康数据：{json.dumps(perception['recent_health_data'], ensure_ascii=False)}")
        return "\n".join(parts)


# 全局单例
medication_agent = MedicationAgent()
