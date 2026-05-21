"""Activity Agent — real transaction activity from Alchemy."""
from .base import BaseAgent

class ActivityAgent(BaseAgent):
    def __init__(self, alchemy, llm=None):
        super().__init__("activity", llm)
        self.alchemy = alchemy

    async def execute(self, payload: dict) -> dict:
        address = payload.get("address", "")
        chain = payload.get("chain", "ethereum")
        limit = payload.get("limit", 10)
        
        if not address:
            return {"error": "No address provided"}
        
        # Get recent transactions
        txs = self.alchemy.get_recent_transactions(chain, address, limit=limit)
        
        # Get current block
        current_block = self.alchemy.get_block_number(chain)
        
        # Get token balances
        token_bals = self.alchemy.get_token_balances(chain, address)
        
        return {
            "address": address,
            "chain": chain,
            "transactions": txs,
            "tx_count": len(txs),
            "current_block": current_block,
            "token_balances": token_bals[:10],
        }
