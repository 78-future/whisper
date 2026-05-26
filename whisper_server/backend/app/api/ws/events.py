import json
import logging
from datetime import datetime

from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from .manager import ConnectionManager
from ...db.database import get_db
from ...schemas.http.message import Message as MessageSchema
from ...schemas.ws.chat import (
    ChatMessagePayload,
    ErrorEvent,
    MessageEvent,
    ScreenshotAlertEvent,
    ScreenshotAlertEventData,
    ScreenshotAlertPayload,
    TypingEvent,
    TypingEventData,
    TypingEventPayload,
)
from ...schemas.ws.presence import HeartbeatResponseEvent
from ...schemas.ws.signaling import SignalingForwardEvent
from ...services.message_service import message_service
from ...services.user_states_update import get_user_presence_service


logger = logging.getLogger(__name__)


def get_message_value(message: dict, *keys, default=None):
    for key in keys:
        if key in message and message[key] is not None:
            return message[key]
    return default


def build_signal_forward_message(message_type: str, from_id: int, to_id: int, payload: dict | None = None, **extra_fields) -> dict:
    return SignalingForwardEvent(
        type=message_type,
        from_user_id=from_id,
        to_user_id=to_id,
        payload=payload,
        **extra_fields,
    ).model_dump(by_alias=True, mode="json")


async def websocket_endpoint(websocket: WebSocket, user_id: int, manager: ConnectionManager, db: AsyncSession):
    user_states_service = get_user_presence_service()
    try:
        await manager.connect(user_id, websocket)
        
        # 用户上线处理
        await user_states_service.user_login(db, user_id)
        await send_offline_messages(db, user_id, websocket)
        
        # 广播用户上线
        await manager.broadcast_user_status(user_id, "online")

        # 处理消息
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_text(
                    json.dumps(
                        ErrorEvent(message="消息格式错误，必须为合法 JSON").model_dump(
                            by_alias=True,
                            mode="json",
                        )
                    )
                )
                continue
            
            # 根据消息类型处理
            if message.get('type') == 'private_message':
                await handle_private_message(db, user_id, message, manager)
            elif message.get('type') == 'typing_start':
                await handle_typing(user_id, message, True, manager)
            elif message.get('type') == 'typing_stop':
                await handle_typing(user_id, message, False, manager)
            elif message.get('type') == 'screenshot_reminder':
                await handle_screenshot_alert(user_id, message, manager)
            elif message.get('type') in ['webrtc_offer', 'webrtc_answer', 'webrtc_ice_candidate']:
                await handle_webrtc_signaling(message, user_id, manager)
            elif message.get('type') in ['voice_call_offer', 'voice_call_answer', 'voice_call_ice_candidate', 'voice_call_rejected', 'voice_call_ended']:
                await handle_voice_call_signaling(message, user_id, manager)
            elif message.get('type') in ['video_call_offer', 'video_call_answer', 'video_call_ice_candidate', 'video_call_rejected', 'video_call_ended', 'video_call_toggle']:
                await handle_video_call_signaling(message, user_id, manager)
            elif message.get('type') == 'heartbeat':
                # 更新用户心跳时间
                try:
                    await user_states_service.update_user_heartbeat(db, user_id)
                except Exception as e:
                    logger.warning("更新用户 %s 心跳失败: %s", user_id, str(e))
                
                await websocket.send_text(
                    json.dumps(
                        HeartbeatResponseEvent(
                            timestamp=int(datetime.now().timestamp() * 1000)
                        ).model_dump(by_alias=True, mode="json")
                    )
                )
            elif message.get('type') == 'heartbeat_response':
                # 心跳回复处理
                try:
                    await user_states_service.update_user_heartbeat(db, user_id)
                except Exception as e:
                    logger.warning("更新用户 %s 心跳失败: %s", user_id, str(e))
            else:
                await websocket.send_text(
                    json.dumps(
                        ErrorEvent(
                            message=f"不支持的消息类型: {message.get('type')}"
                        ).model_dump(by_alias=True, mode="json")
                    )
                )
                
    except WebSocketDisconnect:
        await handle_disconnect(user_id, manager, user_states_service)
    finally:
        if manager.is_user_connected(user_id):
            await handle_disconnect(user_id, manager, user_states_service)


async def handle_disconnect(user_id: int, manager: ConnectionManager, user_states_service):
    async for session in get_db():
        try:
            await user_states_service.user_logout(session, user_id)
            await manager.broadcast_user_status(user_id, "offline")
        finally:
            await session.close()
    await manager.disconnect(user_id)

async def handle_private_message(db: AsyncSession, from_id, msg, manager: ConnectionManager):
    payload = ChatMessagePayload.model_validate(msg)
    to_id = payload.to_id
    encrypted_content = payload.encrypted_content
    message_type = payload.message_type
    file_path = payload.file_path
    file_name = payload.file_name

    if not to_id or not encrypted_content:
        logger.warning("用户 %s 发送的私聊消息缺少必要字段", from_id)
        return
    
    # 检查接收方是否在线
    recipient_online = manager.is_user_connected(to_id)
    
    # 保存消息到数据库
    saved_msg = await message_service.send_message(
        db,
        from_id=from_id,
        to_id=to_id,
        encrypted_content=encrypted_content,
        message_type=message_type,
        file_path=file_path,
        file_name=file_name,
        recipient_online=recipient_online
    )
    
    # 构建推送消息数据 - 直接转发不透明的加密数据
    delivered = await manager.send_json_to_user(
        MessageEvent(data=MessageSchema.model_validate(saved_msg)).model_dump(
            by_alias=True,
            mode="json",
        ),
        to_id,
    )
    if delivered:
        await message_service.mark_message_delivered(db, saved_msg)


# update_user_status函数已删除 - 用户状态只在登录时设置为online

async def send_offline_messages(db: AsyncSession, user_id: int, websocket: WebSocket):
    """发送用户离线期间收到的消息"""
    try:
        offline_messages = await message_service.get_undelivered_messages(db, user_id)
        
        if offline_messages:
            delivered_messages = []
            for msg in offline_messages:
                try:
                    await websocket.send_text(
                        json.dumps(
                            MessageEvent(data=MessageSchema.model_validate(msg)).model_dump(
                                by_alias=True,
                                mode="json",
                            )
                        )
                    )
                    delivered_messages.append(msg)
                except Exception:
                    pass

            await message_service.mark_messages_delivered(db, delivered_messages)
    except Exception as exc:
        logger.warning("发送用户 %s 离线消息失败: %s", user_id, exc)

async def handle_typing(from_id, msg, is_start, manager: ConnectionManager):
    payload = TypingEventPayload.model_validate({**msg, "isTyping": is_start})
    await manager.send_json_to_user(
        TypingEvent(
            data=TypingEventData(
                from_id=from_id,
                to_id=payload.to_id,
                is_typing=payload.is_typing,
            )
        ).model_dump(by_alias=True, mode="json"),
        payload.to_id,
    )

async def handle_screenshot_alert(from_id, msg, manager: ConnectionManager):
    payload = ScreenshotAlertPayload.model_validate(msg)
    await manager.send_json_to_user(
        ScreenshotAlertEvent(
            data=ScreenshotAlertEventData(
                from_id=from_id,
                to_id=payload.to_id,
            )
        ).model_dump(by_alias=True, mode="json"),
        payload.to_id,
    )

async def handle_webrtc_signaling(msg, from_id, manager: ConnectionManager):
    to_id = get_message_value(msg, "to_id", "toId", "to")
    forward_msg = build_signal_forward_message(
        msg["type"],
        from_id,
        to_id,
        get_message_value(msg, "payload", "offer", "answer", "candidate"),
    )

    if await manager.send_json_to_user(forward_msg, to_id):
        logger.info("转发 WebRTC 信令 %s: %s -> %s", msg["type"], from_id, to_id)
    else:
        logger.info("目标用户 %s 不在线，无法转发 WebRTC 信令 %s", to_id, msg["type"])

async def handle_voice_call_signaling(msg, from_id, manager: ConnectionManager):
    """处理语音通话信令消息"""
    to_id = get_message_value(msg, "to_id", "toId", "to")
    payload = get_message_value(msg, "payload", "offer", "answer", "candidate")
    forward_msg = build_signal_forward_message(msg["type"], from_id, to_id, payload)

    if msg["type"] == "voice_call_offer":
        forward_msg["call_id"] = get_message_value(msg, "call_id", "callId")
        forward_msg["offer"] = payload
    elif msg["type"] == "voice_call_answer":
        forward_msg["answer"] = payload
    elif msg["type"] == "voice_call_ice_candidate":
        forward_msg["candidate"] = payload
    elif msg["type"] in ["voice_call_rejected", "voice_call_ended"]:
        forward_msg["reason"] = msg.get("reason", "")

    if await manager.send_json_to_user(forward_msg, to_id):
        logger.info("转发语音通话信令 %s: %s -> %s", msg["type"], from_id, to_id)
    else:
        logger.info("目标用户 %s 不在线，无法转发语音通话信令 %s", to_id, msg["type"])

async def handle_video_call_signaling(msg, from_id, manager: ConnectionManager):
    """处理视频通话信令消息"""
    to_id = get_message_value(msg, "to_id", "toId", "to")
    payload = get_message_value(msg, "payload", "offer", "answer", "candidate")
    forward_msg = build_signal_forward_message(msg["type"], from_id, to_id, payload)

    if msg["type"] == "video_call_offer":
        forward_msg["call_id"] = get_message_value(msg, "call_id", "callId")
        forward_msg["offer"] = payload
    elif msg["type"] == "video_call_answer":
        forward_msg["answer"] = payload
    elif msg["type"] == "video_call_ice_candidate":
        forward_msg["candidate"] = payload
    elif msg["type"] in ["video_call_rejected", "video_call_ended"]:
        forward_msg["reason"] = msg.get("reason", "")

    if await manager.send_json_to_user(forward_msg, to_id):
        logger.info("转发视频通话信令 %s: %s -> %s", msg["type"], from_id, to_id)
    else:
        logger.info("目标用户 %s 不在线，无法转发视频通话信令 %s", to_id, msg["type"])

# 状态管理服务已删除
