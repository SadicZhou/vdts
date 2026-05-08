"""医疗健康 MDP (马尔可夫决策过程) 建模

状态 S：患者当前健康指标、用药情况、生活习惯
动作 A：干预策略（用药提醒、运动、饮食、复查）
奖励 R：疗效提升、依从性提升、风险下降
"""
from dataclasses import dataclass
import numpy as np


@dataclass
class HealthState:
    """健康状态"""
    blood_pressure: float = 120.0     # 收缩压
    blood_sugar: float = 5.5          # 空腹血糖
    heart_rate: float = 72.0          # 心率
    bmi: float = 23.0                 # BMI
    adherence: float = 1.0            # 依从性 0-1
    risk_score: float = 0.0           # 综合风险评分 0-1

    def to_array(self) -> np.ndarray:
        return np.array([self.blood_pressure, self.blood_sugar, self.heart_rate, self.bmi, self.adherence, self.risk_score], dtype=np.float32)

    def normalize(self) -> np.ndarray:
        """归一化到 [0,1] 范围"""
        arr = self.to_array()
        norms = np.array([200.0, 20.0, 200.0, 40.0, 1.0, 1.0])
        return np.clip(arr / norms, 0, 1)

    @classmethod
    def from_array(cls, arr: np.ndarray) -> "HealthState":
        return cls(
            blood_pressure=float(arr[0]),
            blood_sugar=float(arr[1]),
            heart_rate=float(arr[2]),
            bmi=float(arr[3]),
            adherence=float(arr[4]),
            risk_score=float(arr[5]),
        )


# 动作空间（离散）
ACTIONS = {
    0: "medication_reminder",   # 用药提醒
    1: "diet_advice",           # 饮食建议
    2: "exercise_plan",         # 运动计划
    3: "recheck_reminder",      # 复查提醒
    4: "composite_intervention", # 综合干预
    5: "no_action",             # 不干预（观察）
}

ACTION_COST = {
    0: 0.05, 1: 0.05, 2: 0.08, 3: 0.05, 4: 0.12, 5: 0.0,
}


class HealthEnvironment:
    """健康环境模拟器 - 模拟干预对患者健康的影响"""

    def __init__(self):
        self.state: HealthState | None = None
        self.step_count: int = 0

    def reset(self, initial_state: HealthState | None = None) -> np.ndarray:
        """重置环境"""
        if initial_state:
            self.state = initial_state
        else:
            # 随机初始状态（模拟一个亚健康患者）
            self.state = HealthState(
                blood_pressure=np.random.normal(145, 10),
                blood_sugar=np.random.normal(7.5, 1.5),
                heart_rate=np.random.normal(80, 8),
                bmi=np.random.normal(26, 2),
                adherence=np.random.uniform(0.5, 0.9),
                risk_score=np.random.uniform(0.3, 0.7),
            )
        self.step_count = 0
        return self.state.normalize()

    def step(self, action: int) -> tuple[np.ndarray, float, bool, dict]:
        """执行一步干预动作"""
        if self.state is None:
            raise ValueError("环境未初始化，请先调用 reset()")

        reward = self._calculate_reward(action)
        self._apply_action_effect(action)
        self._apply_natural_progression()
        self.step_count += 1

        done = self.step_count >= 30  # 30 步为一次评估周期

        info = {
            "action_taken": ACTIONS.get(action, "unknown"),
            "step": self.step_count,
            "raw_state": self.state.to_array().tolist(),
        }
        return self.state.normalize(), reward, done, info

    def _calculate_reward(self, action: int) -> float:
        """计算奖励：疗效改善 + 依从性 - 干预成本 - 风险"""
        s = self.state

        # 健康改善奖励（指标趋近理想值）
        bp_reward = max(0, 1.0 - abs(s.blood_pressure - 120) / 40)
        sugar_reward = max(0, 1.0 - abs(s.blood_sugar - 5.5) / 5)
        bmi_reward = max(0, 1.0 - abs(s.bmi - 23) / 10)

        health_score = (bp_reward + sugar_reward + bmi_reward) / 3

        # 依从性奖励
        adherence_bonus = s.adherence * 0.2

        # 干预成本
        cost = ACTION_COST.get(action, 0.05)

        # 风险惩罚
        risk_penalty = s.risk_score * 0.5

        return float(health_score + adherence_bonus - cost - risk_penalty)

    def _apply_action_effect(self, action: int):
        """模拟干预对健康状态的影响"""
        s = self.state
        effect_noise = np.random.normal(0, 0.05)

        if action == 0:  # 用药提醒 → 改善依从性，间接改善指标
            s.adherence = min(1.0, s.adherence + 0.05 + effect_noise)
            if s.adherence > 0.7:
                s.blood_pressure -= 1.5 * s.adherence + effect_noise
                s.blood_sugar -= 0.2 * s.adherence + effect_noise

        elif action == 1:  # 饮食建议
            s.blood_sugar -= 0.3 + effect_noise
            s.bmi -= 0.05 + effect_noise * 0.1

        elif action == 2:  # 运动计划
            s.bmi -= 0.1 + effect_noise
            s.heart_rate -= 1.0 + effect_noise
            s.blood_pressure -= 2.0 + effect_noise

        elif action == 3:  # 复查提醒
            s.risk_score = max(0, s.risk_score - 0.1 + effect_noise)

        elif action == 4:  # 综合干预
            s.blood_pressure -= 2.0 + effect_noise
            s.blood_sugar -= 0.3 + effect_noise
            s.bmi -= 0.08 + effect_noise
            s.adherence = min(1.0, s.adherence + 0.03)

        # action 5: no_action - 不做干预

    def _apply_natural_progression(self):
        """模拟疾病自然进展"""
        s = self.state
        # 依从性差的自然恶化
        if s.adherence < 0.5:
            s.blood_pressure += np.random.normal(2, 1)
            s.blood_sugar += np.random.normal(0.5, 0.2)
            s.risk_score = min(1.0, s.risk_score + 0.03)
