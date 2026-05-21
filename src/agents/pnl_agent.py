"""PnL Agent — profit/loss analysis with correct native token prices."""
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
        
        # Get balances across chains
        balances = self.alchemy.get_balances_multichain(address)
        
        # Collect unique symbols
        symbols = set()
        chain_info = self.alchemy.get_chain_info()
        for chain, bal in balances.items():
            if "error" not in bal:
                sym = chain_info.get(chain, {}).get("symbol", "ETH")
                symbols.add(sym)
        
        # Fetch real prices in ONE batch
        prices = await self.coingecko.get_native_prices(list(symbols))
        
        # Calculate portfolio
        portfolio = []
        total_value = 0
        
        for chain, bal in balances.items():
            if "error" in bal:
                continue
            native = bal.get("balance", 0)
            if native > 0:
                ci = chain_info.get(chain, {})
                symbol = ci.get("symbol", "ETH")
                price = prices.get(symbol, 0)
                usd = native * price
                
                portfolio.append({
                    "chain": chain,
                    "symbol": symbol,
                    "balance": round(native, 6),
                    "value_usd": round(usd, 2),
                    "price": round(price, 4)
                })
                total_value += usd
        
        # Sort by value desc
        portfolio.sort(key=lambda x: x["value_usd"], reverse=True)
        
        return {
            "address": address,
            "portfolio": portfolio,
            "total_value_usd": round(total_value, 2),
            "prices": {k: round(v, 4) for k, v in prices.items()},
            "positions": len(portfolio),
        }
