# 智能日程管理系统（Schedule System）

前后端分离的日程管理系统，含自然语言查询与文本任务抽取两个智能体。

**技术栈**：FastAPI · SQLAlchemy 2.0 · MySQL 8.0 · Vue 3 · Vite · Element Plus · LangChain

[![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Vue 3](https://img.shields.io/badge/Vue-3.5-42b883?logo=vue.js&logoColor=white)](https://vuejs.org/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-4479a1?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![LangChain](https://img.shields.io/badge/LangChain-0.3-1c3c3c)](https://www.langchain.com/)

---

## 功能一览

| 模块 | 能力 |
| --- | --- |
| 日历视图 | 日 / 周 / 月三视图切换，分类着色，点击空白新建，拖拽改期（失败自动回滚），月视图任务数角标 |
| 任务管理 | 增删改查、标记完成、批量删除、批量改分类与优先级、关键词搜索、多条件筛选与排序、分页 |
| 分类体系 | 内置 4 个分类，支持自定义增删改与颜色标识，删除分类不删任务 |
| 智能问答 | 自然语言查询任务（时间 / 分类 / 状态 / 优先级），工具调用可追溯，支持多轮追问，结果卡片可跳转日历 |
| 文本抽取 | 粘贴会议纪要 / 通知，自动拆成多条任务，可编辑确认后一键入库 |
| 系统基础 | 注册登录、JWT 鉴权、数据按用户隔离、统一响应格式、全局异常处理 |

## 文档

| 文档 | 内容 |
| --- | --- |
| [实践设计文档](docs/实践设计文档.md) | 提交用主文档：需求分析、架构图、ER 图、流程图、智能体设计、CodeBuddy 应用、部署、总结 |
| [需求分析与系统设计](docs/需求分析与系统设计.md) | 开发期详版设计，含接口清单与验收对照 |
| [启动指南](docs/启动指南.md) | 一页版启动步骤与故障排查 |
| [演示脚本](docs/演示脚本.md) | 8 分钟验收演示流程与讲解词 |

## 目录结构

```
schedule-system/
├── backend/            FastAPI 后端
│   ├── app/
│   │   ├── core/       配置 / 数据库 / 安全 / 异常
│   │   ├── models/     四张表的 ORM 定义
│   │   ├── schemas/    请求与响应模型
│   │   ├── api/        依赖注入与路由
│   │   ├── agent/      智能体：工具 / 查询 Agent / 文本抽取
│   │   └── main.py     应用入口
│   ├── tests/          冒烟测试（22 项）
│   ├── requirements.txt
│   └── .env.example    配置模板，复制为 .env 后修改
├── frontend/           Vue3 前端
│   └── src/
│       ├── api/        axios 封装与接口函数
│       ├── stores/     Pinia 状态
│       ├── views/      页面
│       └── router/     路由与守卫
├── sql/
│   ├── schema.sql      建库建表（可重复执行）
│   └── seed.sql        演示数据（14 条任务）
└── docs/               设计文档、启动指南、演示脚本
```

## 环境要求

| 依赖 | 版本 | 本机现状 |
| --- | --- | --- |
| Python | 3.10+，建议 3.12 | 3.12.5（`py -3.12`） |
| Node.js | 18+，建议 22 | 22.14.0，装在 `D:\nodejs` |
| MySQL | 8.0+ | 8.0.19，root / 123456 |

## 快速开始

### 1. 导入数据库

```powershell
mysql -u root -p < sql/schema.sql
mysql -u root -p < sql/seed.sql
```

执行完成后应有 `users`、`categories`、`tasks` 三张表，`demo` 账号带 5 个分类（工作、学习、考试、个人、其他）、14 条任务。

### 2. 启动后端

双击项目根目录的 `start-backend.bat`，或在命令行执行：

```powershell
cd backend
.\.venv\Scripts\Activate.ps1        # 首次：py -3.12 -m venv .venv
pip install -r requirements.txt
python run.py
```

- 接口文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/api/health>

### 3. 启动前端

双击 `start-frontend.bat`，或执行：

```powershell
cd frontend
npm install
npm run dev
```

打开 <http://127.0.0.1:5173>，演示账号 `demo / 123456`。

### 4. 跑冒烟测试

```powershell
backend\.venv\Scripts\python.exe backend\tests\smoke_test.py
```

预期输出 `通过 15/15`。

## 配置说明

后端所有可变配置集中在 `backend/.env`：

| 变量 | 含义 |
| --- | --- |
| `DB_HOST` / `DB_PORT` / `DB_USER` / `DB_PASSWORD` / `DB_NAME` | MySQL 连接信息 |
| `SECRET_KEY` | JWT 签名密钥，部署时务必更换 |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 令牌有效期，默认 7 天 |
| `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` | 大模型接口，Day 4 使用 |
| `CORS_ORIGINS` | 允许的前端来源 |

前端通过 Vite 代理访问后端（`vite.config.js` 中 `/api` → `http://127.0.0.1:8000`），因此无需处理跨域；生产部署时由 Nginx 反向代理。

## 已完成进度

| 天 | 内容 | 状态 |
| --- | --- | --- |
| Day 1 | 需求文档、数据库、后端接口、前端骨架 | 已完成 |
| Day 2 | 日 / 周 / 月视图与拖拽改期 | 已完成 |
| Day 3 | 列表视图、批量操作、分类管理 | 已完成 |
| Day 4 | 查询智能体、抽取智能体 | 已完成 |
| Day 5 | 测试、文档、演示 | 已完成 |

## 常见问题

**接口返回 `???` 乱码**：检查 `DB_NAME` 连接串是否带 `charset=utf8mb4`，建库字符集是否为 `utf8mb4`。

**前端提示「无法连接后端服务」**：后端未启动，或端口不是 8000，与 `vite.config.js` 的代理目标保持一致。

**登录返回 401**：`seed.sql` 中的密码哈希对应 `123456`，若手动改过密码请重新注册账号。

**删除分类报外键错误**：需确认 `fk_task_category` 为 `ON DELETE SET NULL`，重新执行 `schema.sql` 即可。
