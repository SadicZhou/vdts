"""疗效飞轮 - 形成可归因、可复制的持续优化闭环

飞轮循环：
干预执行 → 数据采集 → 疗效评估 → RL 优化 → 新干预策略
    ↑                                              ↓
    └──────────── 持续反馈优化 ←────────────────────┘

每一步都在积累经验数据，优化模型，提升疗效。
"""
import json
from datetime import datetime
from dataclasses import dataclass, field
from shared.utils.logger import logger


@dataclass
class FlywheelCycle:
    """一次飞轮循环记录"""
    cycle_id: str
    patient_id: str
    # 1. 干预前状态
    state_before: dict
    # 2. 干预策略
    intervention: dict
    # 3. 干预后状态
    state_after: dict
    # 4. 疗效评估
    efficacy_score: float
    attribution: list
    # 5. RL 经验
    state: list
    action: int
    reward: float
    next_state: list
    # 元信息
    started_at: str = ""
    completed_at: str = ""
    duration_hours: float = 0.0


class EfficacyFlywheel:
    """疗效飞轮引擎"""

    def __init__(self):
        self.cycles: list[FlywheelCycle] = []
        self.efficacy_trend: list[float] = []  # 疗效趋势

    def start_cycle(self, patient_id: str, state_before: dict, intervention: dict) -> str:
        """开始一个新的飞轮循环"""
        cycle_id = f"cycle_{datetime.now().strftime('%Y%m%d%H%M%S')}_{patient_id[:8]}"
        cycle = FlywheelCycle(
            cycle_id=cycle_id,
            patient_id=patient_id,
            state_before=state_before,
            intervention=intervention,
            state_after={},
            efficacy_score=0.0,
            attribution=[],
            state=[],
            action=0,
            reward=0.0,
            next_state=[],
            started_at=datetime.now().isoformat(),
        )
        self.cycles.append(cycle)
        logger.info(f"飞轮循环开始: {cycle_id}")
        return cycle_id

    def complete_cycle(self, cycle_id: str, state_after: dict, efficacy_score: float, attribution: list,
                       rl_state: list, rl_action: int, rl_reward: float, rl_next_state: list):
        """完成飞轮循环 - 记录疗效数据"""
        for cycle in self.cycles:
            if cycle.cycle_id == cycle_id:
                cycle.state_after = state_after
                cycle.efficacy_score = efficacy_score
                cycle.attribution = attribution
                cycle.state = rl_state
                cycle.action = rl_action
                cycle.reward = rl_reward
                cycle.next_state = rl_next_state
                cycle.completed_at = datetime.now().isoformat()

                start = datetime.fromisoformat(cycle.started_at)
                end = datetime.fromisoformat(cycle.completed_at)
                cycle.duration_hours = (end - start).total_seconds() / 3600

                self.efficacy_trend.append(efficacy_score)
                logger.info(f"飞轮循环完成: {cycle_id}, efficacy={efficacy_score}, reward={rl_reward:.3f}")
                break

    def get_attribution_report(self, patient_id: str | None = None) -> dict:
        """获取疗效归因报告"""
        relevant = [c for c in self.cycles if patient_id is None or c.patient_id == patient_id]

        if not relevant:
            return {"message": "暂无数据", "cycles": 0}

        # 按干预类型聚合归因
        attribution_summary: dict[str, dict] = {}
        for cycle in relevant:
            for attr in cycle.attribution:
                atype = attr.get("type", "unknown")
                if atype not in attribution_summary:
                    attribution_summary[atype] = {"total": 0, "effective": 0, "scores": []}
                summary = attribution_summary[atype]
                summary["total"] += 1
                if attr.get("effectiveness", 0) > 0.5:
                    summary["effective"] += 1
                summary["scores"].append(cycle.efficacy_score)

        report = {
            "total_cycles": len(relevant),
            "avg_efficacy": sum(c.efficacy_score for c in relevant) / len(relevant) if relevant else 0,
            "trend": self.efficacy_trend[-10:] if self.efficacy_trend else [],
            "trend_direction": "improving" if len(self.efficacy_trend) >= 3 and self.efficacy_trend[-1] > self.efficacy_trend[-3] else "stable",
            "attribution": {
                atype: {
                    "total_interventions": s["total"],
                    "effective_rate": s["effective"] / max(1, s["total"]),
                    "avg_efficacy": sum(s["scores"]) / max(1, len(s["scores"])),
                }
                for atype, s in attribution_summary.items()
            },
            "generated_at": datetime.now().isoformat(),
        }
        return report

    def export_experiences(self) -> list[dict]:
        """导出为 RL 经验回放格式"""
        return [
            {
                "patient_id": c.patient_id,
                "state": c.state,
                "action": c.action,
                "reward": c.reward,
                "next_state": c.next_state,
                "efficacy_score": c.efficacy_score,
            }
            for c in self.cycles
            if c.state and c.next_state
        ]

    @property
    def total_experiences(self) -> int:
        return len([c for c in self.cycles if c.state])

    def summary(self) -> dict:
        return {
            "total_cycles": len(self.cycles),
            "total_experiences": self.total_experiences,
            "avg_efficacy": sum(self.efficacy_trend[-20:]) / min(20, max(1, len(self.efficacy_trend))),
            "latest_trend": self.efficacy_trend[-5:] if self.efficacy_trend else [],
        }


flywheel = EfficacyFlywheel()
