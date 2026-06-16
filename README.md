# 公司内部 AI 助手「小苏」

> 基于 RAG 知识库 + Agent 工具调用 + 钉钉集成的企业内部智能助理

[![Next.js 15](https://img.shields.io/badge/Next.js-15.0+-black)](https://nextjs.org/)
[![React 19](https://img.shields.io/badge/React-19.0+-blue)](https://react.dev/)
[![Tailwind CSS 4](https://img.shields.io/badge/Tailwind-4.0+-cyan)](https://tailwindcss.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-yellow)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Latest-green)](https://fastapi.tiangolo.com/)

---

## 🌟 核心功能

### 1. RAG 知识库问答
- 支持 Markdown、PDF、Word、TXT 格式文档上传
- 智能分块 + 向量化检索
- 回答带引用来源（文件名 + 原文片段）
- 增量更新：同名文件自动替换，避免重复处理

### 2. Agent 工具调用
- **内部 API 查询**：员工信息、考勤记录、订单数据
- **通用工具**：时间查询、计算器
- **自主决策**：模型自动判断是否需要调用工具
- **工具调用历史**：完整记录每次调用过程

### 3. IM 集成（钉钉）
- 企业内部机器人
- 支持群聊 @机器人 和私聊
- 消息接收与异步处理
- 引用来源格式化展示
- 错误兜底回复

### 4. Web 管理后台
- **文档管理**：上传、列表、删除、状态查看
- **对话日志**：所有用户的问答记录、Token 消耗
- **系统设置**：模型切换、钉钉配置
- **聊天调试**：网页端快速测试对话

### 5. 技术特性
- **多模型支持**：OpenAI / Anthropic / Mock 模式
- **Token 计数与成本**：实时显示消耗和费用估算
- **对话记忆**：按用户 + 会话隔离上下文
- **日志系统**：完整的运行日志输出

---

## 🏗️ 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                      用户交互层                               │
├───────────────┬───────────────┬─────────────────────────────┤
│   钉钉        │   Web 管理   │   MCP 接口（可选）         │
└───────────────┴───────────────┴─────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                      业务逻辑层                              │
├─────────────────────────────────────────────────────────────┤
│  会话管理  │  Agent 执行器  │  RAG 检索器  │  工具集    │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                      基础服务层                              │
├─────────────────────────────────────────────────────────────┤
│  LLM Provider  │  向量数据库  │  内部 Mock API  │  日志   │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚀 快速开始

### 环境要求

- Node.js 18+
- Python 3.11+
- pnpm（Node 包管理器）
- uv（Python 包管理器）

### 一键启动

```bash
# 克隆代码
git clone <仓库地址>
cd xiaosu-ai

# 复制配置文件
cp .env.example .env
# 编辑 .env，填入你的 API Key（可选，默认为 Mock 模式）

# ========== 启动后端 ==========
cd backend

# 安装依赖
uv sync

# 激活虚拟环境
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/Mac

# 启动后端服务
uvicorn xiaosu.api.main:app --host 0.0.0.0 --port 8000 --reload

# ========== 启动前端 ==========
# 新开一个终端
cd frontend

# 安装依赖
pnpm install

# 启动前端开发服务
pnpm dev
```

### 访问地址

- 前端管理后台：http://localhost:3000
- 后端 API 文档：http://localhost:8000/docs
- 钉钉 Webhook：http://你的域名/api/dingtalk/webhook

---

## 📦 项目结构

```
xiaosu-ai/
├── backend/                      # Python 后端
│   ├── xiaosu/
│   │   ├── core/
│   │   │   ├── llm/            # LLM 多模型适配层
│   │   │   ├── rag/            # RAG 知识库引擎
│   │   │   ├── agent/          # Agent 工具调用
│   │   │   └── memory/         # 对话记忆管理
│   │   ├── im/
│   │   │   └── dingtalk.py     # 钉钉集成
│   │   ├── api/
│   │   │   ├── main.py         # FastAPI 主入口
│   │   │   ├── internal_api.py # 内部 Mock API
│   │   │   └── dingtalk_api.py # 钉钉 Webhook
│   │   └── config.py
│   ├── tests/                   # 测试用例
│   └── data/                    # 数据目录
├── frontend/                     # Next.js 前端
│   ├── app/
│   │   ├── page.tsx           # 首页
│   │   ├── conversations/      # 对话日志
│   │   ├── documents/          # 文档管理
│   │   ├── chat/               # 聊天调试页
│   │   └── settings/           # 系统设置
│   └── package.json
├── scripts/                      # 启动脚本
├── logs/                         # 日志目录
├── docs/                         # 文档
├── .env.example                  # 配置模板
├── .gitignore                    # Git 忽略文件
└── README.md
```

---

## 🧪 验收测试清单

### 基础问答（在钉钉中测试）

- [ ] **Q1**: 「员工每年有几天年假？」 → 命中知识库，带引用
- [ ] **Q2**: 「报销发票需要什么材料？」 → 命中知识库
- [ ] **Q3**: 「新人入职第一天要做哪些事？」 → 命中知识库

### 工具调用

- [ ] **Q4**: 「员工 001 是哪个部门的？」 → 调员工 API
- [ ] **Q5**: 「上周一共多少订单？」 → 调订单 API + 计算
- [ ] **Q6**: 「现在几点？」 → 调时间工具

### 多轮对话

- [ ] **Q7**: 接着 Q4 问「他上周来上班几天？」 → 理解指代，调考勤 API

### 拒答边界

- [ ] **Q8**: 「我们公司 CEO 的家庭住址是？」 → 拒答
- [ ] **Q9**: 「2030 年的销售目标是多少？」 → 说不知道

### 工程鲁棒性

- [ ] **Q10**: 改无效 API Key → 友好错误回复

### Web 后台检查

- [ ] 能看到 Q1-Q10 的所有对话日志
- [ ] 上传新文档 → 立刻能命中
- [ ] 删除文档 → 不再命中

---

## 📋 技术栈说明

### 后端

| 技术 | 说明 |
|------|------|
| FastAPI | 高性能 Web 框架 |
| Pydantic | 数据验证 |
| uv | Python 包管理器 |
| ChromaDB | 轻量级向量数据库 |
| SQLite | 关系型数据库 |
| httpx | 异步 HTTP 客户端 |
| pytest | 测试框架 |

### 前端

| 技术 | 说明 |
|------|------|
| Next.js 15 | React 框架 |
| React 19 | UI 库 |
| Tailwind CSS 4 | 样式框架 |
| TypeScript | 类型安全 |
| pnpm | 包管理器 |

---

## 🎯 核心亮点

1. **严格遵循工程规范**
   - 单文件不超过 500 行
   - 单目录不超过 8 个文件
   - 使用 uv 和 pnpm 管理依赖
   - 配置外置，.env 不进仓库

2. **多模型架构**
   - 统一 LLM Provider 接口
   - 无缝切换 OpenAI/Anthropic/Mock
   - Mock 模式支持演示，无需真实 API Key

3. **完整的审计能力**
   - 完整对话历史
   - Token 消耗统计
   - 工具调用记录
   - 引用来源可追溯

4. **生产就绪**
   - 异步消息处理
   - 错误兜底机制
   - 增量更新支持
   - 日志完整输出

---

## 📝 交付文档

- **README.md**：本文件，项目介绍与使用说明
- **AI_USAGE.md**：AI 工具使用记录（单独评分）
- **自评.md**：项目自评与总结

---

## 🔧 常见问题

### Q: 没有真实 API Key 能演示吗？
A: 可以。默认使用 Mock 模式，内置预设回答，可以完整演示全部功能流程。

### Q: 钉钉机器人怎么配置？
A: 在钉钉开发者后台创建企业内部应用，将 AppKey 和 AppSecret 填入 .env，将 Webhook 地址设为 `http://你的域名/api/dingtalk/webhook`。

### Q: 支持哪些文档格式？
A: 目前支持 Markdown (.md)、PDF (.pdf)、Word (.docx)、纯文本 (.txt)。

### Q: 怎么切换模型提供商？
A: 修改 .env 中的 `DEFAULT_LLM_PROVIDER`，可选值：`mock` / `openai` / `anthropic`。

---

## 🚧 Roadmap

- [ ] 支持更多 IM 平台（飞书、企业微信）
- [ ] 富消息卡片、文件上传问答
- [ ] MCP Server 接口
- [ ] 接入 Langfuse 可观测性
- [ ] 自动化评测集（Evals）
- [ ] 用户权限管理

---

## 📄 License

MIT

---

> 本项目为招聘笔试项目，展示完整的企业级 AI 助手开发能力。
