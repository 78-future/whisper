# Whisper Server

Whisper Server 是 Whisper 通讯项目的后端服务，负责账号认证、好友关系、消息中转、WebSocket 在线投递、用户在线状态、文件上传和 E2EE 公钥材料分发。

它是一个 C/S 架构里的共享服务端。桌面端可以部署在多台电脑上，但所有客户端必须连接到同一个可访问的后端地址，才能互相搜索、添加好友和收发消息。

## 功能总览

- 账号认证：注册、登录、JWT 鉴权、当前用户信息。
- 好友系统：搜索用户、发送好友申请、处理申请、联系人列表。
- 消息系统：保存密文消息、查询聊天历史、WebSocket 在线投递。
- 在线状态：WebSocket 连接状态、心跳、离线清理、状态查询。
- E2EE key bundle：保存 identity public key、signed pre-key、one-time pre-keys，并在会话发起时安全消费 one-time pre-key。
- 上传能力：头像、图片和文件上传。
- 本地开发数据库：默认 SQLite。

## 目录结构

```text
backend/
  app/
    api/v1/          HTTP API 路由
    api/ws/          WebSocket 事件和连接管理
    core/            配置、安全、JWT、通用基础设施
    db/              SQLAlchemy 模型和数据库连接
    repositories/    数据访问封装
    schemas/         Pydantic 请求/响应模型
    services/        业务逻辑
  tests/             pytest 接口测试
  requirements.txt   Python 依赖
data/                本地 SQLite、上传文件和日志，不能提交
```

## 本地启动

```powershell
cd E:\Code\python\whisper\whisper_server\backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

本机地址：

- HTTP API: `http://127.0.0.1:8000/api/v1`
- Swagger: `http://127.0.0.1:8000/docs`
- WebSocket: `ws://127.0.0.1:8000/ws/{user_id}?token=...`

## 两台电脑如何互相通信

两台电脑聊天时，不能各自运行自己的 `127.0.0.1:8000` 后端。那会形成两个独立数据库和两个独立 WebSocket 管理器，用户互相看不到。

正确方式是部署一个共享后端，例如局域网内电脑 A 的 IP 是 `192.168.1.10`：

```powershell
cd E:\Code\python\whisper\whisper_server\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

两台桌面端都配置：

```env
VITE_API_BASE_URL=http://192.168.1.10:8000
VITE_WS_BASE_URL=ws://192.168.1.10:8000
```

每台电脑仍然各自运行本机 Signal bridge，因为私钥和 session state 属于客户端本地状态。

## 环境变量

```env
SECRET_KEY=replace-with-a-real-secret
DATABASE_URL=sqlite:///E:/Code/python/whisper/whisper_server/data/Server.db
CORS_ORIGINS=http://localhost:1420,http://127.0.0.1:1420
APP_HOST=0.0.0.0
APP_PORT=8000
HEARTBEAT_INTERVAL_SECONDS=60
HEARTBEAT_TIMEOUT_SECONDS=120
```

生产环境必须更换 `SECRET_KEY`，并建议使用 PostgreSQL 或 MySQL，不要继续使用开发 SQLite。

## 核心 API

### 认证

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `GET /api/v1/auth/me`

### 好友和联系人

- `GET /api/v1/users/search?q=keyword`
- `POST /api/v1/contacts/request`
- `GET /api/v1/requests?request_type=received|sent`
- `POST /api/v1/requests/handle`
- `GET /api/v1/contacts`
- `DELETE /api/v1/contacts/{user_id}`

### 消息

- `POST /api/v1/messages`
- `GET /api/v1/messages/history/{friend_id}`
- `DELETE /api/v1/messages/{message_id}`

服务端保存的是 `encryptedContent` 字符串。对于 E2EE 消息，这个字段是桌面端生成的 Signal envelope JSON 字符串；服务端不解密、不读取明文。

### E2EE key bundle

- `POST /api/v1/e2ee/key-bundle`
- `GET /api/v1/e2ee/key-bundle/me`
- `GET /api/v1/e2ee/key-bundle/{user_id:int}?consumeOneTimeKey=true`

详见 [E2EE API 文档](docs/E2EE_API.md)。

### WebSocket

```text
ws://host:8000/ws/{user_id}?token={jwt}
```

用于在线消息投递、好友在线状态和实时事件。JWT 中的用户 ID 必须与路径里的 `{user_id}` 一致。

## 测试

```powershell
cd E:\Code\python\whisper\whisper_server\backend
.\.venv\Scripts\python.exe -m pytest tests\test_e2ee_routes.py -q
.\.venv\Scripts\python.exe -m compileall app
```

当前测试重点覆盖 E2EE key bundle 上传、查询、缺失返回和 one-time pre-key 消费。

## 部署注意

- `data/`、`.env`、`*.db` 不要提交到 GitHub。
- 局域网测试需要开放防火墙端口 `8000`。
- 公网部署需要 HTTPS/WSS，桌面端 `VITE_WS_BASE_URL` 要改成 `wss://...`。
- 生产数据库不要使用本地 SQLite。
- 服务端只保存 E2EE 公钥材料和密文，不保存私钥。

## 更多文档

- [E2EE API 文档](docs/E2EE_API.md)
- [部署手册](docs/DEPLOYMENT.md)
- [Codex 接手更新报告](docs/CODEX_UPDATE_REPORT.md)
