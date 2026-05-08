"""DQN 训练器 - 优化健康干预策略

使用 DQN 学习最优干预策略：在给定患者健康状态下选择最佳干预动作
"""
import numpy as np
import torch
import torch.nn as nn
from collections import deque
import random
from services.rl_optimizer.mdp.health_mdp import HealthEnvironment, ACTIONS
from shared.utils.logger import logger


class DQN(nn.Module):
    """Deep Q-Network"""

    def __init__(self, state_dim: int = 6, action_dim: int = 6, hidden_dim: int = 128):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, action_dim),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


class ReplayBuffer:
    """经验回放池"""

    def __init__(self, capacity: int = 10000):
        self.buffer = deque(maxlen=capacity)

    def push(self, state, action, reward, next_state, done):
        self.buffer.append((state, action, reward, next_state, done))

    def sample(self, batch_size: int) -> tuple:
        batch = random.sample(self.buffer, min(batch_size, len(self.buffer)))
        states, actions, rewards, next_states, dones = zip(*batch)
        return (
            torch.FloatTensor(np.array(states)),
            torch.LongTensor(actions),
            torch.FloatTensor(rewards),
            torch.FloatTensor(np.array(next_states)),
            torch.FloatTensor(dones),
        )

    def __len__(self) -> int:
        return len(self.buffer)


class DQNTrainer:
    """DQN 训练器"""

    def __init__(
        self,
        state_dim: int = 6,
        action_dim: int = 6,
        lr: float = 1e-3,
        gamma: float = 0.99,
        epsilon_start: float = 1.0,
        epsilon_end: float = 0.01,
        epsilon_decay: int = 500,
        buffer_capacity: int = 10000,
        batch_size: int = 64,
        target_update: int = 10,
    ):
        self.state_dim = state_dim
        self.action_dim = action_dim
        self.gamma = gamma
        self.batch_size = batch_size
        self.target_update = target_update

        self.policy_net = DQN(state_dim, action_dim)
        self.target_net = DQN(state_dim, action_dim)
        self.target_net.load_state_dict(self.policy_net.state_dict())

        self.optimizer = torch.optim.Adam(self.policy_net.parameters(), lr=lr)
        self.loss_fn = nn.SmoothL1Loss()
        self.replay_buffer = ReplayBuffer(buffer_capacity)

        self.epsilon = epsilon_start
        self.epsilon_end = epsilon_end
        self.epsilon_decay = epsilon_decay

        self.env = HealthEnvironment()
        self.episode_rewards: list[float] = []

    def select_action(self, state: np.ndarray, training: bool = True) -> int:
        """ε-greedy 动作选择"""
        if training and random.random() < self.epsilon:
            return random.randrange(self.action_dim)

        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0)
            q_values = self.policy_net(state_tensor)
            return int(q_values.argmax().item())

    def train_episode(self) -> float:
        """训练一个 episode"""
        state = self.env.reset()
        total_reward = 0.0

        while True:
            action = self.select_action(state, training=True)
            next_state, reward, done, info = self.env.step(action)

            self.replay_buffer.push(state.tolist(), action, reward, next_state.tolist(), float(done))
            total_reward += reward
            state = next_state

            # 经验回放训练
            if len(self.replay_buffer) >= self.batch_size:
                self._optimize_model()

            if done:
                break

        # 衰减 epsilon
        self.epsilon = max(self.epsilon_end, self.epsilon - (1.0 - self.epsilon_end) / self.epsilon_decay)
        self.episode_rewards.append(total_reward)
        return total_reward

    def train(self, episodes: int = 500, verbose: bool = True) -> dict:
        """完整训练流程"""
        logger.info(f"开始 DQN 训练: {episodes} episodes")
        for ep in range(episodes):
            reward = self.train_episode()

            if ep % self.target_update == 0:
                self.target_net.load_state_dict(self.policy_net.state_dict())

            if verbose and ep % 50 == 0:
                avg_reward = np.mean(self.episode_rewards[-50:]) if self.episode_rewards else 0
                logger.info(f"Episode {ep}/{episodes} | Avg Reward: {avg_reward:.3f} | ε: {self.epsilon:.3f}")

        result = {
            "episodes": episodes,
            "final_avg_reward": float(np.mean(self.episode_rewards[-100:])),
            "max_reward": float(max(self.episode_rewards)),
            "action_distribution": self._get_action_distribution(),
        }
        logger.info(f"训练完成: avg_reward={result['final_avg_reward']:.3f}")
        return result

    def _optimize_model(self):
        """单步优化"""
        states, actions, rewards, next_states, dones = self.replay_buffer.sample(self.batch_size)

        # 当前 Q 值
        q_values = self.policy_net(states).gather(1, actions.unsqueeze(1)).squeeze()

        # 目标 Q 值
        with torch.no_grad():
            next_q_values = self.target_net(next_states).max(1)[0]
            target_q = rewards + self.gamma * next_q_values * (1 - dones)

        loss = self.loss_fn(q_values, target_q)

        self.optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(self.policy_net.parameters(), 10.0)
        self.optimizer.step()

    def _get_action_distribution(self) -> dict:
        """统计动作分布"""
        dist = {ACTIONS.get(i, str(i)): 0 for i in range(self.action_dim)}
        # 快速评估 100 步
        state = self.env.reset()
        for _ in range(100):
            action = self.select_action(state, training=False)
            dist[ACTIONS.get(action, str(action))] += 1
            state, _, done, _ = self.env.step(action)
            if done:
                state = self.env.reset()
        return dist

    def get_optimal_policy(self, state: np.ndarray) -> dict:
        """获取给定状态的最优干预策略"""
        with torch.no_grad():
            state_tensor = torch.FloatTensor(state).unsqueeze(0)
            q_values = self.policy_net(state_tensor).squeeze().tolist()

        ranked_actions = sorted(
            [(ACTIONS[i], q) for i, q in enumerate(q_values)],
            key=lambda x: x[1],
            reverse=True,
        )
        return {
            "state": state.tolist(),
            "best_action": ranked_actions[0][0],
            "q_values": {a: round(q, 4) for a, q in ranked_actions},
        }

    def save_model(self, path: str):
        torch.save({
            "policy_net": self.policy_net.state_dict(),
            "target_net": self.target_net.state_dict(),
            "optimizer": self.optimizer.state_dict(),
            "epsilon": self.epsilon,
            "rewards": self.episode_rewards,
        }, path)
        logger.info(f"模型已保存: {path}")

    def load_model(self, path: str):
        checkpoint = torch.load(path)
        self.policy_net.load_state_dict(checkpoint["policy_net"])
        self.target_net.load_state_dict(checkpoint["target_net"])
        self.optimizer.load_state_dict(checkpoint["optimizer"])
        self.epsilon = checkpoint["epsilon"]
        self.episode_rewards = checkpoint.get("rewards", [])
        logger.info(f"模型已加载: {path}")


# 全局单例
trainer = DQNTrainer()
