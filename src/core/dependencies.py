"""API 层的业务服务依赖。"""

from fastapi import Request

from agent.service import AgentService


def get_agent_service(request: Request) -> AgentService:
    """从当前应用状态中获取生命周期管理的 Agent 服务。"""
    return request.app.state.agent_service
