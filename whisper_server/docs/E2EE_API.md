# E2EE API 文档

服务端 E2EE API 是一个公钥材料目录服务，不负责消息加密和解密。

客户端负责：

- 生成 identity key pair、signed pre-key pair、one-time pre-key pair。
- 保存所有私钥和 Double Ratchet session state。
- 发送消息前加密。
- 接收消息后解密。

服务端负责：

- 保存可公开分发的 key bundle。
- 给发起方返回接收方的 pre-key bundle。
- 在返回 bundle 时消费一个 one-time pre-key。
- 中转密文消息。

## 上传当前用户 key bundle

```http
POST /api/v1/e2ee/key-bundle
Authorization: Bearer <token>
Content-Type: application/json
```

请求：

```json
{
  "identityPublicKey": "base64-ed25519-public-key",
  "identityKeyFingerprint": "sha256-fingerprint",
  "signedPreKey": {
    "keyId": 1,
    "publicKey": "base64-x25519-public-key",
    "signature": "base64-ed25519-signature"
  },
  "oneTimePreKeys": [
    {
      "keyId": 1,
      "publicKey": "base64-x25519-public-key"
    }
  ]
}
```

响应：

```json
{
  "success": true,
  "message": "E2EE key bundle uploaded",
  "data": {
    "userId": 1,
    "identityPublicKey": "...",
    "identityKeyFingerprint": "...",
    "signedPreKeyId": 1,
    "uploadedOneTimePreKeys": 1
  }
}
```

行为：

- 会更新用户的 identity public key。
- 当前 active signed pre-key 会被轮换为非 active。
- 新上传的 signed pre-key 会成为 active。
- one-time pre-key 已存在时会更新公钥并重置为未消费。

## 查询当前用户 key 状态

```http
GET /api/v1/e2ee/key-bundle/me
Authorization: Bearer <token>
```

响应：

```json
{
  "success": true,
  "data": {
    "userId": 1,
    "identityPublicKey": "...",
    "identityKeyFingerprint": "...",
    "activeSignedPreKeyId": 1,
    "availableOneTimePreKeys": 20
  }
}
```

用途：

- 客户端启动时检查是否已经上传 key bundle。
- 后续可用于 OPK 低水位补充提醒。

## 获取对方 pre-key bundle

```http
GET /api/v1/e2ee/key-bundle/{user_id}?consumeOneTimeKey=true
Authorization: Bearer <token>
```

响应：

```json
{
  "success": true,
  "data": {
    "userId": 2,
    "username": "bob",
    "identityPublicKey": "...",
    "identityKeyFingerprint": "...",
    "signedPreKey": {
      "keyId": 1,
      "publicKey": "...",
      "signature": "..."
    },
    "oneTimePreKey": {
      "keyId": 7,
      "publicKey": "..."
    }
  }
}
```

行为：

- 默认 `consumeOneTimeKey=true`，服务端会删除一个未消费 OPK，并把它返回给请求方。
- 如果已经没有可用 OPK，`oneTimePreKey` 为 `null`，客户端仍可使用 identity key + signed pre-key 发起会话。
- 调试时可传 `consumeOneTimeKey=false` 查看 bundle 而不消费 OPK。

## 安全边界

- 服务端只保存 public key。
- 服务端不保存 private key。
- 服务端不解密消息。
- one-time pre-key 私钥只存在于接收方客户端本地。
- 当前 SQLite 适合开发验证；生产并发下应使用正式数据库和更严格的事务/锁策略。

## 相关测试

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests\test_e2ee_routes.py -q
```

测试覆盖：

- key bundle 上传。
- 第一次获取 bundle 消费 OPK。
- 第二次获取时 OPK 不再返回。
- 未上传 bundle 时返回 404。
