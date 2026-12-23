# ChronoFlow

> AI 驱动的智能日程管理系统：用一句话建任务，用一句话查日程。

[![License](https://img.shields.io/badge/license-MIT-2ea44f.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Vue 3](https://img.shields.io/badge/Vue-3.5-42b883?logo=vue.js&logoColor=white)](https://vuejs.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-4479a1?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![LangChain](https://img.shields.io/badge/LangChain-0.3-1c3c3c)](https://www.langchain.com/)
[![DeepSeek](https://img.shields.io/badge/LLM-DeepSeek-4D6BFE)](https://www.deepseek.com/)

ChronoFlow 是一套前后端分离的日程管理系统。它把大模型放在数据库之上，充当一层意图翻译器：把自然语言翻成结构化查询，把会议纪要翻成结构化任务。日历、任务、分类这些常规能力做扎实，自然语言入口做成真正可用的功能，而不是演示按钮。

## 核心能力

| 模块 | 能力 |
| --- | --- |
| 日历视图 | 日 / 周 / 月三视图，分类着色，点击空白新建，拖拽改期（失败自动回滚），月视图任务数角标 |
| 任务管理 | 增删改查、标记完成、批量删除、批量改分类与优先级、关键词搜索、多条件筛选与排序、分页 |
| 分类体系 | 内置四个分类，支持自定义增删改与颜色标识；删除分类不连带删除任务 |
| 智能问答 | 工具调用型 Agent 解析时间、分类、状态、优先级意图，返回自然语言总结与可点击任务卡片，支持多轮追问 |
| 文本抽取 | 粘贴会议纪要或通知，自动拆成多条带起止时间、分类、优先级的任务草稿，人工确认后批量入库 |
| 系统基础 | 注册登录、JWT 鉴权、数据按用户隔离、统一响应体、全局异常处理 |

## 架构

```
浏览器 (Vue 3 + Element Plus + Pinia)
        │  Axios + JWT
        ▼
FastAPI  ──  /auth  /categories  /tasks  /agent
        │
        ├─ LangChain AgentExecutor ── 4 个工具（查任务 / 数任务 / 列分类 / 建任务）
        ├─ 抽取器（Prompt + JSON 强约束）
        ▼
MySQL 8.0（users / categories / tasks / chat_messages）
        │
        └─ DeepSeek Chat API（OpenAI 兼容协议，可替换）
```

设计要点：

- **工具边界清晰**。四个查询工具在构造时闭包绑定当前用户，模型无法通过参数越权读取他人数据。
- **时间语义统一**。日历取数采用重叠语义（`end_time >= 起点 AND start_time <= 终点`），跨天任务不会在两个视口交界处消失；前后端与工具层口径一致。
- **失败路径有出口**。拖拽改期先乐观更新、失败回滚；大模型未配置 Key 时返回 503 且不影响其余功能；模型输出无法解析时转 502 友好提示。
- **数据完整性靠数据库**。外键 `ON DELETE CASCADE / SET NULL` 表达"删用户连带、删分类不删任务"，时间倒挂由 `CHECK` 兜底。

## 技术栈

| 层 | 选型 |
| --- | --- |
| 后端 | Python 3.12 · FastAPI · SQLAlchemy 2.0 · Pydantic v2 · PyJWT |
| 数据库 | MySQL 8.0（InnoDB · utf8mb4） |
| 前端 | Vue 3 · Vite · Element Plus · Pinia · Vue Router · FullCalendar 6 |
| 智能体 | LangChain 0.3 Tool-Calling Agent · DeepSeek Chat API |

## 快速开始

环境要求：Python 3.10+、Node.js 18+、MySQL 8.0.16+（需支持 CHECK 约束）。

**1. 导入数据库**

```bash
mysql -u root -p < sql/schedule_db.sql
```

脚本会建库建表并写入演示数据（5 个分类、35 条任务、对话记录若干）。

**2. 启动后端**

```bash
cd backend
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe run.py
```

接口文档 <http://127.0.0.1:8000/docs>，健康检查 <http://127.0.0.1:8000/api/health>。

**3. 启动前端**

```bash
cd frontend
npm install
npm run dev
```

打开 <http://127.0.0.1:5173>，演示账号 `demo / 123456`。

Windows 下也可直接双击 `start-backend.bat`、`start-frontend.bat`，脚本会检测端口占用并自动打开浏览器。

## 配置

后端可变配置集中在 `backend/.env`，模板见 `backend/.env.example`。

| 变量 | 说明 |
| --- | --- |
| `DB_HOST` / `DB_PORT` / `DB_USER` / `DB_PASSWORD` / `DB_NAME` | MySQL 连接信息 |
| `SECRET_KEY` | JWT 签名密钥，部署时务必更换 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 令牌有效期，默认 7 天 |
| `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` | 大模型接入，兼容任意 OpenAI 协议服务 |
| `CORS_ORIGINS` | 允许的前端来源 |

未配置 `LLM_API_KEY` 时，除智能体外的功能全部可用，智能体会明确提示未配置。

## 接口概览

| 分组 | 接口 |
| --- | --- |
| 认证 | `POST /api/auth/register`、`POST /api/auth/login`、`GET /api/auth/me` |
| 分类 | `GET/POST /api/categories`、`PUT/DELETE /api/categories/{id}` |
| 任务 | `GET/POST /api/tasks`、`GET/PUT/DELETE /api/tasks/{id}`、`PATCH /api/tasks/{id}/complete`、`POST /api/tasks/batch-delete`、`PATCH /api/tasks/batch-update` |
| 智能体 | `GET /api/agent/status`、`POST /api/agent/chat`、`GET/DELETE /api/agent/history`、`POST /api/agent/extract`、`POST /api/agent/extract/save` |

统一响应格式 `{ "code": 0, "message": "ok", "data": ... }`。

## 项目结构

```
chronoflow/
├── backend/
│   ├── app/
│   │   ├── core/       配置、数据库、安全、异常
│   │   ├── models/     四张表的 ORM 定义
│   │   ├── schemas/    Pydantic 模型
│   │   ├── api/        依赖注入与路由
│   │   ├── agent/      工具、查询智能体、文本抽取器
│   │   └── main.py
│   ├── tests/          冒烟测试
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── api/        Axios 封装
│       ├── stores/     Pinia
│       ├── views/      页面
│       └── router/     路由与守卫
├── sql/
│   ├── schedule_db.sql 建库、建表、约束、索引与演示数据
│   └── schema.sql      纯结构版
└── docs/               设计文档与启动指南
```

## 测试

```bash
backend/.venv/Scripts/python.exe backend/tests/smoke_test.py
```

覆盖认证、分类、任务、智能体四组共 22 项接口用例，含时间倒挂拦截、越权拦截、抽取入库与历史读取。

## 已知边界

- 日历按月/周整体拉取，数据量大时应改为窗口化加载与前端缓存。
- 抽取对"月底前""隔天"一类的模糊表达仍有偏差，可通过示例库或用户修正回流改进。
- 尚未实现任务共享、日历订阅（ICS 导出）与回答流式输出。

## License

[MIT](LICENSE)
