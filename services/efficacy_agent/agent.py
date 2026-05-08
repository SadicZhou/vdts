"""疗效评估智能体 - 实现感知→决策→执行→学习闭环

负责：
- 感知：获取干预前后的健康数据
- 决策：对比分析，评估疗效
- 执行：生成疗效报告、风险预警
- 学习：构建可归因疗效模型
"""
import json
from datetime import datetime
from shared.llm.client import chat_completion
from shared.llm.prompts import EFFICACY_SYSTEM
from shared.utils.logger import logger


class EfficacyAgent:
    """疗效评估智能体"""

    def __init__(self, agent_id: str = "efficacy_agent_001"):
        self.agent_id = agent_id
        self.name = "疗效评估智能体"
        self.attribution_model: dict[str, dict] = {}  # 干预类型 → 疗效归因数据

    # ---------- 1. 感知 ----------
    async def perceive(self, patient_id: str, health_data_before: dict, health_data_after: dict, interventions: list) -> dict:
        perception = {
            "patient_id": patient_id,
            "health_before": health_data_before,
            "health_after": health_data_after,
            "interventions": interventions,
            "assessment_period": self._calculate_period(health_data_before, health_data_after),
            "timestamp": datetime.now().isoformat(),
        }
        logger.info(f"[{self.name}] 感知: patient={patient_id}")
        return perception

    # ---------- 2. 决策 ----------
    async def decide(self, perception: dict) -> dict:
        # 1. 数值对比
        indicator_changes = self._compare_indicators(
            perception["health_before"],
            perception["health_after"],
        )

        # 2. LLM 综合分析
        prompt = self._build_efficacy_prompt(perception, indicator_changes)
        llm_response = await chat_completion(
            system_prompt=EFFICACY_SYSTEM,
            user_message=prompt,
            temperature=0.2,
        )

        try:
            analysis = json.loads(llm_response)
        except json.JSONDecodeError:
            analysis = {"efficacy_score": 50, "risk_level": "medium", "recommendation": "建议继续观察"}

        decision = {
            "indicator_changes": indicator_changes,
            "efficacy_score": analysis.get("efficacy_score", self._calculate_basic_efficacy(indicator_changes)),
            "risk_level": analysis.get("risk_level", "medium"),
            "attribution": analysis.get("attribution", []),
            "recommendation": analysis.get("recommendation", ""),
        }
        logger.info(f"[{self.name}] 决策: efficacy={decision['efficacy_score']}, risk={decision['risk_level']}")
        return decision

    # ---------- 3. 执行 ----------
    async def execute(self, decision: dict, perception: dict) -> dict:
        # 生成疗效报告
        report = {
            "report_id": f"eff_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            "patient_id": perception["patient_id"],
            "assessment_period": perception["assessment_period"],
            "efficacy_score": decision["efficacy_score"],
            "risk_level": decision["risk_level"],
            "indicators_change": decision["indicator_changes"],
            "attribution": decision["attribution"],
            "recommendation": decision["recommendation"],
            "trend": self._determine_trend(decision["indicator_changes"]),
            "generated_at": datetime.now().isoformat(),
        }

        # 风险预警
        if decision["risk_level"] == "high":
            report["alert"] = {
                "level": "urgent",
                "message": "检测到高风险指标变化，建议立即就医复查",
                "triggered_by": [
                    k for k, v in decision["indicator_changes"].items()
                    if abs(v.get("change_percent", 0)) > 20
                ],
            }

        logger.info(f"[{self.name}] 执行: report_id={report['report_id']}")
        return report

    # ---------- 4. 学习 ----------
    async def learn(self, report: dict, actual_outcome: dict | None = None) -> dict:
        """更新归因模型"""
        actual = actual_outcome or {}

        # 更新每种干预类型的归因数据
        for attr in report.get("attribution", []):
            intervention_type = attr.get("type", "unknown")
            effectiveness = attr.get("effectiveness", 0.0)

            if intervention_type not in self.attribution_model:
                self.attribution_model[intervention_type] = {
                    "total_assessments": 0,
                    "effective_count": 0,
                    "avg_effectiveness": 0.0,
                }

            model = self.attribution_model[intervention_type]
            model["total_assessments"] += 1
            if effectiveness > 0.5:
                model["effective_count"] += 1
            model["avg_effectiveness"] = (
                model["avg_effectiveness"] * (model["total_assessments"] - 1) + effectiveness
            ) / model["total_assessments"]

        learning = {
            "agent_id": self.agent_id,
            "updated_attribution_model": {
                k: {
                    "total": v["total_assessments"],
                    "effective_rate": v["effective_count"] / max(1, v["total_assessments"]),
                    "avg_effectiveness": round(v["avg_effectiveness"], 3),
                }
                for k, v in self.attribution_model.items()
            },
            "timestamp": datetime.now().isoformat(),
        }
        logger.info(f"[{self.name}] 学习: 归因模型已更新 ({len(self.attribution_model)} 种干预类型)")
        return learning

    # ---------- 完整闭环 ----------
    async def run(self, patient_id: str, health_before: dict, health_after: dict, interventions: list, actual_outcome: dict | None = None) -> dict:
        perception = await self.perceive(patient_id, health_before, health_after, interventions)
        decision = await self.decide(perception)
        execution = await self.execute(decision, perception)
        learning = await self.learn(execution, actual_outcome)

        return {
            "agent": self.name,
            "agent_id": self.agent_id,
            "perception": perception,
            "decision": decision,
            "execution": execution,
            "learning": learning,
        }

    # ---------- 辅助方法 ----------
    def _compare_indicators(self, before: dict, after: dict) -> dict:
        changes = {}
        common_keys = set(before.keys()) & set(after.keys())
        for key in common_keys:
            try:
                b_val = float(before[key])
                a_val = float(after[key])
                if b_val != 0:
                    change_percent = round((a_val - b_val) / b_val * 100, 1)
                else:
                    change_percent = 0
                direction = "improved" if self._is_improvement(key, b_val, a_val) else "worsened"
                changes[key] = {
                    "before": b_val, "after": a_val,
                    "change_percent": change_percent, "direction": direction,
                }
            except (ValueError, TypeError):
                changes[key] = {"before": before[key], "after": after[key], "change_percent": 0, "direction": "unchanged"}
        return changes

    def _is_improvement(self, indicator: str, before: float, after: float) -> bool:
        """判断指标变化是否为改善"""
        # 血压、血糖、心率 - 高值下降为改善（简化）
        lower_is_better = ["血压", "blood_pressure", "收缩压", "舒张压", "血糖", "blood_sugar", "心率", "heart_rate", "体重", "weight", "bmi", "胆固醇", "尿酸", "肌酐"]
        if any(kw in indicator.lower() for kw in lower_is_better):
            return after < before
        return after > before  # 默认：升高为改善

    def _calculate_basic_efficacy(self, changes: dict) -> float:
        if not changes:
            return 50.0
        improved = sum(1 for v in changes.values() if v.get("direction") == "improved")
        return round(improved / len(changes) * 100, 1)

    def _determine_trend(self, changes: dict) -> str:
        improved = sum(1 for v in changes.values() if v.get("direction") == "improved")
        worsened = sum(1 for v in changes.values() if v.get("direction") == "worsened")
        if improved > worsened:
            return "improving"
        elif worsened > improved:
            return "declining"
        return "stable"

    def _calculate_period(self, before: dict, after: dict) -> str:
        return f"{before.get('recorded_at', 'unknown')} → {after.get('recorded_at', 'unknown')}"

    def _build_efficacy_prompt(self, perception: dict, changes: dict) -> str:
        return json.dumps({
            "指标变化": changes,
            "干预措施": perception["interventions"],
            "评估周期": perception["assessment_period"],
        }, ensure_ascii=False)


efficacy_agent = EfficacyAgent()
