"""
WebSocket连接管理器

管理WebSocket连接和消息广播
"""

import json
import logging
from typing import List, Dict, Any
from fastapi import WebSocket

logger = logging.getLogger(__name__)

class WebSocketManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_info: Dict[WebSocket, Dict[str, Any]] = {}
    
    async def connect(self, websocket: WebSocket):
        """接受WebSocket连接"""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.connection_info[websocket] = {
            "connected_at": None,
            "last_activity": None,
            "client_ip": websocket.client.host if websocket.client else "unknown"
        }
        logger.info(f"新的WebSocket连接: {websocket.client.host if websocket.client else 'unknown'}")
    
    def disconnect(self, websocket: WebSocket):
        """断开WebSocket连接"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if websocket in self.connection_info:
            del self.connection_info[websocket]
        logger.info("WebSocket连接已断开")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """发送个人消息"""
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"发送个人消息失败: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: str):
        """广播消息给所有连接的客户端"""
        disconnected_clients = []
        
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"广播消息失败: {e}")
                disconnected_clients.append(connection)
        
        # 清理断开的连接
        for connection in disconnected_clients:
            self.disconnect(connection)
    
    async def send_json(self, data: Dict[str, Any], websocket: WebSocket):
        """发送JSON格式的消息"""
        try:
            await websocket.send_text(json.dumps(data, ensure_ascii=False))
        except Exception as e:
            logger.error(f"发送JSON消息失败: {e}")
            self.disconnect(websocket)
    
    async def broadcast_json(self, data: Dict[str, Any]):
        """广播JSON格式的消息"""
        message = json.dumps(data, ensure_ascii=False)
        await self.broadcast(message)
    
    def get_connection_count(self) -> int:
        """获取当前连接数"""
        return len(self.active_connections)
    
    def get_connection_info(self) -> List[Dict[str, Any]]:
        """获取连接信息"""
        return [
            {
                "client_ip": info["client_ip"],
                "connected_at": info["connected_at"],
                "last_activity": info["last_activity"]
            }
            for info in self.connection_info.values()
        ] 