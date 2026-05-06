# VDTS 医疗健康智能体平台

**Virtual Digital Therapeutic System** — 基于多智能体协作的 AI 驱动数字疗法平台。

## 系统概述

VDTS 是一个完整的医疗健康智能体平台，通过"感知 → 决策 → 执行 → 学习"闭环，实现：
- 智能用药管理与药物安全审查
- 多模态健康数据自动采集与结构化
- 个性化健康干预计划生成
- 疗效评估与可归因分析
- 强化学习驱动的持续策略优化

## 架构亮点

```
患者端 (React) → API 网关 → 调度引擎 → 5 大核心智能体 → AI 能力层 (RAG+KG+RL)
                                    ↓
                          感知→决策→执行→学习 闭环
```

## 快速开始

### 环境要求
- Python 3.11+
- Node.js 18+
- Docker & Docker Compose (可选)

### 安装

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY
```

### 启动

```bash
# 一键启动所有服务（Docker）
docker-compose up -d

# 或逐个启动
python -m services.api-gateway.main
```

访问 http://localhost:8000/docs 查看 API 文档。

## 项目结构

```
VDTS/
├── docs/                  # 项目文档
│   ├── 01-职位描述.md
│   ├── 02-系统架构设计.md
│   ├── 03-API接口文档.md
│   ├── 04-开发路线图.md
│   └── 05-部署运维手册.md
├── services/              # 微服务
│   ├── api-gateway/       # API 网关 (:8000)
│   ├── agent-engine/      # 调度引擎 (:8001)
│   ├── medication-agent/  # 用药助手 (:8002)
│   ├── data-collection-agent/ # 数据采集 (:8003)
│   ├── intervention-agent/   # 健康干预 (:8004)
│   ├── efficacy-agent/       # 疗效评估 (:8005)
│   ├── rag-service/          # RAG 服务 (:8006)
│   ├── knowledge-graph/      # 知识图谱 (:8007)
│   └── rl-optimizer/         # RL 优化 (:8008)
├── shared/                # 共享模块
├── frontend/              # 前端 (React)
└── docker-compose.yml     # 部署编排
```

## 核心能力

| 能力 | 描述 | 技术 |
|------|------|------|
| 智能用药管理 | 药物相互作用检查、禁忌症筛查、用药提醒 | LLM + 知识图谱 + Function Calling |
| 多智能体协同 | 任务自动分解、并行调度、状态同步 | DAG 编排 + 消息协议 |
| 医疗 RAG | 基于医疗知识库的检索增强生成 | ChromaDB + Embedding |
| 知识图谱推理 | 药品-疾病-症状关系推理 | NetworkX / Neo4j |
| 强化学习优化 | 最优干预策略学习 | DQN / PPO + MDP 建模 |
| 疗效飞轮 | 可归因、可复制的持续优化闭环 | Flywheel Engine |

## 技术栈

- **后端**: Python / FastAPI
- **前端**: React / TypeScript / Ant Design
- **数据库**: SQLite (开发) / PostgreSQL (生产)
- **消息队列**: Redis
- **向量库**: ChromaDB
- **知识图谱**: NetworkX / Neo4j
- **LLM**: OpenAI Compatible API
- **强化学习**: Stable-Baselines3 / PyTorch
- **部署**: Docker Compose

## 文档

| 文档 | 路径 |
|------|------|
| 职位描述 | [docs/01-职位描述.md](docs/01-职位描述.md) |
| 架构设计 | [docs/02-系统架构设计.md](docs/02-系统架构设计.md) |
| API 文档 | [docs/03-API接口文档.md](docs/03-API接口文档.md) |
| 开发路线图 | [docs/04-开发路线图.md](docs/04-开发路线图.md) |
| 部署运维 | [docs/05-部署运维手册.md](docs/05-部署运维手册.md) |

## License

MIT
# vdts
