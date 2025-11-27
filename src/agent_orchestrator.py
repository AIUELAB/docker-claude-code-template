"""
エージェントオーケストレーター

サブエージェントシステムの管理と調整を行います。
"""
import logging
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class AgentOrchestrator:
    """サブエージェントの管理とタスク調整"""

    def __init__(self, agent_dir: Path = Path(".claude/agents")):
        self.agent_dir = agent_dir
        self.active_agents: Dict[str, dict] = {}
        logger.info(f"AgentOrchestrator initialized with dir: {agent_dir}")

    def discover_agents(self) -> List[str]:
        """利用可能なエージェントを発見"""
        if not self.agent_dir.exists():
            logger.warning(f"Agent directory does not exist: {self.agent_dir}")
            return []

        agents = []
        for item in self.agent_dir.iterdir():
            if item.is_dir() and not item.name.startswith("_"):
                agents.append(item.name)

        logger.info(f"Discovered {len(agents)} agents: {agents}")
        return agents

    def get_status(self) -> dict:
        """現在のステータスを取得"""
        available_agents = self.discover_agents()
        return {
            "agent_dir": str(self.agent_dir),
            "available_agents": available_agents,
            "active_agents": list(self.active_agents.keys()),
            "total_available": len(available_agents),
            "total_active": len(self.active_agents),
        }


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    orchestrator = AgentOrchestrator()
    status = orchestrator.get_status()
    print("\n=== Agent Orchestrator Status ===")
    for key, value in status.items():
        print(f"{key}: {value}")
