# AIOps — IT 运维自动化平台

基于 **Django + Vue 3** 的前后端分离 IT 运维管理平台，提供用户管理、CMDB 资产管理和 Web SSH 终端等核心功能。

---

## 技术栈

| 层级 | 技术 |
|------|------|
| **前端** | Vue 3、Vite 6、Element Plus、Pinia、Vue Router 4、xterm.js |
| **后端** | Django 5.1、Django REST Framework、Django Channels (ASGI)、SimpleJWT |
| **数据库** | MySQL 5.7+ / 8.0 |
| **SSH** | Paramiko + WebSocket (Daphne) |

---

## 功能模块

### 用户管理 (`apps.accounts`)
- 用户注册 / JWT 登录（Token 自动刷新）
- 用户 CRUD、个人资料查看
- 用户组管理

### CMDB 资产管理 (`apps.cmdb`)
- 主机信息管理（主机名、IP、端口、操作系统、CPU、内存、磁盘等）
- 主机分组管理
- 主机状态追踪（在线 / 离线 / 维护中）
- SSH 凭据管理（密码或私钥）

### Web SSH 终端 (`apps.terminal`)
- 基于 WebSocket 的实时 SSH 连接
- 前端使用 xterm.js 终端模拟器
- 支持终端窗口大小自适应（resize）
- SSH 连接测试接口

---

## 项目结构

```
aiops/
├── backend/                    # Django 后端
│   ├── aiops/                  # Django 项目配置
│   │   ├── settings.py         # 项目设置（数据库、JWT、CORS 等）
│   │   ├── urls.py             # 根路由
│   │   ├── asgi.py             # ASGI 配置（HTTP + WebSocket）
│   │   └── wsgi.py
│   ├── apps/
│   │   ├── accounts/           # 用户与用户组
│   │   ├── cmdb/               # 主机与主机组
│   │   └── terminal/           # WebSocket SSH 终端
│   ├── manage.py
│   └── requirements.txt
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── api/                # Axios API 封装
│   │   ├── composables/        # 组合式函数
│   │   ├── layout/             # 布局组件
│   │   ├── router/             # 路由配置
│   │   ├── stores/             # Pinia 状态管理
│   │   ├── styles/             # 全局样式
│   │   ├── utils/              # 工具函数
│   │   ├── views/              # 页面组件
│   │   ├── App.vue
│   │   └── main.js
│   ├── package.json
│   └── vite.config.js
├── .gitignore
└── README.md
```

---

## 环境准备

- **Python** 3.10+
- **Node.js** 18+
- **MySQL** 5.7+ / 8.0

---

## 快速开始

### 1. 创建数据库

```sql
CREATE DATABASE aiops DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'aiops_user'@'localhost' IDENTIFIED BY '123';
GRANT ALL PRIVILEGES ON aiops.* TO 'aiops_user'@'localhost';
FLUSH PRIVILEGES;
```

> 如需修改数据库配置，请编辑 `backend/aiops/settings.py` 中的 `DATABASES` 部分。

### 2. 启动后端

```bash
cd backend

# 创建并激活虚拟环境
python3 -m venv venv
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 数据库迁移
python manage.py migrate

# 创建超级管理员（可选）
python manage.py createsuperuser

# 启动开发服务器（Daphne ASGI，支持 WebSocket）
python manage.py runserver 0.0.0.0:8000
```

### 3. 启动前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端默认运行在 `http://localhost:8080`，并自动代理 `/api` 和 `/ws` 请求到后端 `localhost:8000`。

---

## API 概览

| 模块 | 路径 | 说明 |
|------|------|------|
| 认证 | `POST /api/accounts/login/` | JWT 登录，返回 access / refresh token |
| 认证 | `POST /api/accounts/register/` | 用户注册 |
| 认证 | `POST /api/accounts/token/refresh/` | 刷新 access token |
| 用户 | `GET /api/accounts/profile/` | 当前用户信息 |
| 用户 | `/api/accounts/users/` | 用户 CRUD (ViewSet) |
| 用户组 | `/api/accounts/usergroups/` | 用户组 CRUD (ViewSet) |
| 主机 | `/api/cmdb/hosts/` | 主机 CRUD (ViewSet) |
| 主机组 | `/api/cmdb/hostgroups/` | 主机组 CRUD (ViewSet) |
| 终端 | `GET /api/terminal/test/<host_id>/` | 测试 SSH 连接 |
| 终端 | `ws://host/ws/terminal/<host_id>/` | WebSocket SSH 终端 |

---

## 前端页面

| 路由 | 页面 | 说明 |
|------|------|------|
| `/login` | 登录页 | JWT 登录 |
| `/register` | 注册页 | 用户注册 |
| `/users` | 用户管理 | 用户列表与操作 |
| `/usergroups` | 用户组管理 | 用户组列表与操作 |
| `/cmdb/hosts` | 主机管理 | 主机列表与操作（默认首页） |
| `/cmdb/hostgroups` | 主机组管理 | 主机组列表与操作 |
| `/terminal/:hostId` | SSH 终端 | Web SSH 远程连接 |

---

## 配置说明

### JWT 配置

- Access Token 有效期：**12 小时**
- Refresh Token 有效期：**7 天**
- 认证头格式：`Authorization: Bearer <token>`

### CORS

开发环境默认允许所有来源（`CORS_ALLOW_ALL_ORIGINS = True`），生产环境请按需收紧。

### 代理配置（Vite）

前端开发服务器会将以下请求代理到后端：
- `/api/*` → `http://localhost:8000`
- `/ws/*` → `ws://localhost:8000`（WebSocket）

---

## 生产部署建议

1. 将 `DEBUG` 设为 `False`，更换 `SECRET_KEY`
2. 配置 `ALLOWED_HOSTS` 为实际域名
3. 收紧 `CORS_ALLOW_ALL_ORIGINS`，改用白名单
4. 前端执行 `npm run build`，使用 Nginx 托管静态文件并反向代理后端
5. 后端使用 Daphne / Uvicorn 以 ASGI 模式运行，配合 Supervisor 管理进程
6. SSH 密码建议加密存储，切勿明文保存

---

## License

私有项目，仅供内部使用。
