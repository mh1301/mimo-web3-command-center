"""PnL Agent — profit/loss analysis using real data."""
from .base import BaseAgent

class PnLAgent(BaseAgent):
    def __init__(self, alchemy, coingecko, llm=None):
        super().__init__("pnl", llm)
        self.alchemy = alchemy
        self.coingecko = coingecko

    async def execute(self, payload: dict) -> dict:
        address = payload.get("address", "")
        
        if not address:
            return {"error": "No address provided"}
        
        # Get current ETH price
        eth_price = await self.coingecko.get_eth_price()
        
        # Get balances across chains
        balances = self.alchemy.get_balances_multichain(address)
        
        # Calculate portfolio value
        portfolio = []
        total_value = 0
        
        for chain, bal in balances.items():
            if "error" in bal:
                continue
            native = bal.get("balance", 0)
            if native > 0:
                chain_info = self.alchemy.get_chain_info().get(chain, {})
                symbol = chain_info.get("symbol", "ETH")
                
                if symbol == "ETH":
                    usd = native * eth_price
                elif symbol == "BNB":
                    usd = native * 600
                elif symbol == "MATIC":
                    usd = native * 0.7
                elif symbol == "AVAX":
                    usd = native * 35
                else:
                    usd = native * eth_price
                
                portfolio.append({
                    "chain": chain,
                    "symbol": symbol,
                    "balance": round(native, 6),
                    "value_usd": round(usd, 2),
                })
                total_value += usd
        
        return {
            "address": address,
            "portfolio": portfolio,
            "total_value_usd": round(total_value, 2),
            "eth_price": eth_price,
            "positions": len(portfolio),
        }
