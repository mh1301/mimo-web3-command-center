"""Gas Agent — real gas prices across chains."""
from .base import BaseAgent

class GasAgent(BaseAgent):
    def __init__(self, alchemy, llm=None):
        super().__init__("gas", llm)
        self.alchemy = alchemy

    async def execute(self, payload: dict) -> dict:
        gas_data = self.alchemy.get_gas_all_chains()
        
        # Find cheapest and most expensive
        valid = [g for g in gas_data if "error" not in g and g.get("gwei", 0) > 0]
        
        if not valid:
            return {"error": "Could not fetch gas prices", "gas": gas_data}
        
        cheapest = min(valid, key=lambda x: x["gwei"])
        most_expensive = max(valid, key=lambda x: x["gwei"])
        
        # Categorize
        for g in valid:
            gwei = g["gwei"]
            if gwei < 5:
                g["status"] = "LOW"
                g["color"] = "green"
            elif gwei < 20:
                g["status"] = "MEDIUM"
                g["color"] = "yellow"
            else:
                g["status"] = "HIGH"
                g["color"] = "red"
        
        return {
            "gas": valid,
            "cheapest": {"chain": cheapest["chain_name"], "gwei": cheapest["gwei"]},
            "most_expensive": {"chain": most_expensive["chain_name"], "gwei": most_expensive["gwei"]},
            "recommendation": f"Best time to transact on {cheapest['chain_name']} ({cheapest['gwei']} Gwei)"
        }
