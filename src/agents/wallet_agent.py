"""Wallet Agent — real wallet balances across chains with correct prices."""
from .base import BaseAgent

class WalletAgent(BaseAgent):
    def __init__(self, alchemy, coingecko, llm=None):
        super().__init__("wallet", llm)
        self.alchemy = alchemy
        self.coingecko = coingecko

    async def execute(self, payload: dict) -> dict:
        address = payload.get("address", "")
        chains = payload.get("chains", None)
        
        if not address:
            return {"error": "No address provided"}
        
        # Get native balances across all chains
        balances = self.alchemy.get_balances_multichain(address, chains)
        
        # Collect all unique symbols
        symbols = set()
        chain_info = self.alchemy.get_chain_info()
        for chain, bal in balances.items():
            if "error" not in bal:
                sym = chain_info.get(chain, {}).get("symbol", "ETH")
                symbols.add(sym)
        
        # Fetch real prices for all symbols in ONE batch call
        prices = await self.coingecko.get_native_prices(list(symbols))
        
        # Calculate totals
        wallet_data = []
        total_usd = 0
        
        for chain, bal in balances.items():
            if "error" in bal:
                wallet_data.append({"chain": chain, "balance": 0, "usd": 0, "error": bal["error"]})
                continue
            
            native_balance = bal.get("balance", 0)
            ci = chain_info.get(chain, {})
            symbol = ci.get("symbol", "ETH")
            
            price = prices.get(symbol, 0)
            usd = native_balance * price
            
            wallet_data.append({
                "chain": chain,
                "chain_name": ci.get("name", chain),
                "symbol": symbol,
                "balance": round(native_balance, 6),
                "usd": round(usd, 2),
                "price": round(price, 4)
            })
            total_usd += usd
        
        return {
            "address": address,
            "balances": wallet_data,
            "total_usd": round(total_usd, 2),
            "prices": {k: round(v, 4) for k, v in prices.items()},
            "chains_checked": len(wallet_data)
        }
