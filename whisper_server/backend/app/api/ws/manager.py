import json
import logging

from fastapi import WebSocket


logger = logging.getLogger(__name__)

class ConnectionManager:
    def __init__(self):
        # 使用字典来存储活跃的连接，键为user_id，值为WebSocket连接对象
        self.active_connections: dict[int, WebSocket] = {}

    async def connect(self, user_id: int, websocket: WebSocket):
        """连接新的WebSocket客户端"""
        await websocket.accept()
        self.active_connections[user_id] = websocket
        logger.info("用户 %s 已连接，当前在线人数: %s", user_id, len(self.active_connections))

    async def disconnect(self, user_id: int, code: int | None = None, reason: str | None = None):
        """断开WebSocket客户端连接"""
        websocket = self.active_connections.pop(user_id, None)
        if websocket is not None:
            try:
                await websocket.close(code=code or 1000, reason=reason)
            except Exception:
                pass
            logger.info("用户 %s 已断开，当前在线人数: %s", user_id, len(self.active_connections))

    # 根据 user_id 查找并返回一个用户的连接对象。
    def get(self, user_id):
        return self.active_connections.get(user_id)

    # 返回当前所有在线用户的 user_id 列表。
    def get_online_users(self):
        return list(self.active_connections.keys())

    async def send_json_to_user(self, payload: dict, user_id: int) -> bool:
        return await self.send_personal_message(json.dumps(payload), user_id)

    async def send_personal_message(self, message: str, user_id: int) -> bool:
        ws = self.get(user_id)
        if ws:
            try:
                await ws.send_text(message)
                return True
            except Exception:
                self.active_connections.pop(user_id, None)
                logger.warning("向用户 %s 发送实时消息失败，连接已移除", user_id)
        return False

    async def broadcast_json(self, payload: dict):
        await self.broadcast(json.dumps(payload))

    # 向所有在线用户广播一条消息。
    async def broadcast(self, message):
        disconnected_user_ids = []
        for user_id, ws in self.active_connections.items():
            try:
                await ws.send_text(message)
            except Exception:
                disconnected_user_ids.append(user_id)

        for user_id in disconnected_user_ids:
            self.active_connections.pop(user_id, None)
            logger.warning("广播消息时移除了失效连接: %s", user_id)

    async def broadcast_user_status(self, user_id: int, status: str):
        await self.broadcast_json({
            "type": "user_status",
            "data": {
                "userId": user_id,
                "status": status,
            }
        })

    def get_connection(self, user_id: int) -> WebSocket | None:
        """安全地获取单个用户的WebSocket连接"""
        return self.active_connections.get(user_id)

    def is_user_connected(self, user_id: int) -> bool:
        """检查用户是否在线（是否有活跃的WebSocket连接）"""
        return user_id in self.active_connections

    def get_online_user_ids(self) -> list[int]:
        """获取所有在线用户的ID列表"""
        return list(self.active_connections.keys())

manager = ConnectionManager()
