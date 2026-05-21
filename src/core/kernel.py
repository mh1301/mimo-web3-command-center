"""Agent Kernel — lifecycle manager for all agents."""
import time
from typing import Any, Dict

class AgentKernel:
    def __init__(self):
        self.agents: Dict[str, Any] = {}
        self.metrics = {"total_queries": 0, "errors": 0, "start_time": None}

    def register(self, name: str, agent: Any):
        self.agents[name] = agent
        agent.kernel = self

    async def start_all(self):
        self.metrics["start_time"] = time.time()
        for name, agent in self.agents.items():
            try:
                await agent.start()
                print(f"  [kernel] {name} started")
            except Exception as e:
                print(f"  [kernel] {name} FAILED: {e}")

    async def stop_all(self):
        for name, agent in self.agents.items():
            try:
                await agent.stop()
            except Exception:
                pass

    async def dispatch(self, agent_name: str, payload: dict) -> dict:
        agent = self.agents.get(agent_name)
        if not agent:
            return {"error": f"Agent '{agent_name}' not found"}
        start = time.time()
        try:
            result = await agent.execute(payload)
            agent._tasks += 1
            agent._latency = time.time() - start
            return result
        except Exception as e:
            agent._errors += 1
            self.metrics["errors"] += 1
            return {"error": str(e)}

    def status(self) -> dict:
        return {
            "agents": {
                name: {
                    "state": getattr(a, "_state", "unknown"),
                    "tasks": getattr(a, "_tasks", 0),
                    "errors": getattr(a, "_errors", 0),
                    "latency": round(getattr(a, "_latency", 0), 2)
                }
                for name, a in self.agents.items()
            },
            "total_queries": self.metrics["total_queries"],
            "total_errors": self.metrics["errors"],
            "uptime": round(time.time() - self.metrics["start_time"], 0) if self.metrics["start_time"] else 0
        }
