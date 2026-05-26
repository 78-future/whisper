# Whisper Server 部署手册

## 部署模式

### 本机单人调试

适合开发后端接口、看 Swagger、跑单客户端。

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

桌面端：

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_WS_BASE_URL=ws://127.0.0.1:8000
```

### 局域网多人测试

适合两台或多台电脑登录不同账号互相聊天。

服务端机器：

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

所有桌面端都配置同一个服务端 IP：

```env
VITE_API_BASE_URL=http://192.168.1.10:8000
VITE_WS_BASE_URL=ws://192.168.1.10:8000
```

检查项：

- 服务端机器防火墙允许 `8000` 端口。
- 客户端能打开 `http://192.168.1.10:8000/docs`。
- 两个客户端的 `.env` 指向同一个后端。
- 不要让每个人各自运行自己的 `127.0.0.1:8000` 后端。

### 公网/服务器部署

推荐：

- 使用域名。
- 使用 HTTPS/WSS。
- 使用 PostgreSQL 或 MySQL。
- 设置生产 `SECRET_KEY`。
- 用反向代理处理 TLS 和静态文件。

示例：

```env
VITE_API_BASE_URL=https://api.example.com
VITE_WS_BASE_URL=wss://api.example.com
```

## 环境变量

```env
SECRET_KEY=replace-with-a-strong-random-secret
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/whisper
CORS_ORIGINS=http://localhost:1420,http://127.0.0.1:1420
APP_HOST=0.0.0.0
APP_PORT=8000
HEARTBEAT_INTERVAL_SECONDS=60
HEARTBEAT_TIMEOUT_SECONDS=120
```

当前代码默认使用 SQLite：

```text
sqlite:///data/Server.db
```

这只适合本地开发和小范围验证。

## 初始化与启动

```powershell
cd backend
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

启动时会：

- 创建缺失的数据表。
- 重置在线用户状态。
- 启动在线状态心跳清理服务。

## 验证

```powershell
curl http://127.0.0.1:8000/api/v1/ping
```

预期：

```json
{"status":"ok","msg":"pong"}
```

接口文档：

```text
http://127.0.0.1:8000/docs
```

## 数据和安全

不要提交：

- `data/`
- `.env`
- `*.db`
- `*.sqlite3`
- 日志文件

生产必须：

- 更换 `SECRET_KEY`。
- 启用 HTTPS/WSS。
- 使用正式数据库。
- 设置备份策略。
- 限制 CORS 到可信前端来源。

## 常见问题

### 两台电脑登录后互相看不到

通常是两个客户端没有连接同一个后端。检查 `.env`：

```env
VITE_API_BASE_URL=http://同一个服务端IP:8000
VITE_WS_BASE_URL=ws://同一个服务端IP:8000
```

### WebSocket 1008

通常是 token 缺失、过期，或路径里的 user_id 与 token 内用户 ID 不一致。

### 消息存了但对方没实时收到

检查：

- 对方 WebSocket 是否在线。
- `VITE_WS_BASE_URL` 是否正确。
- 防火墙是否允许 WebSocket 连接。
- 通过历史消息接口是否能拉到密文消息。

### E2EE 消息无法解密

检查：

- 客户端本地 Signal bridge 是否运行。
- 客户端是否已上传 key bundle。
- 接收方本地 `.signal_state` 是否被删除或换了目录。
