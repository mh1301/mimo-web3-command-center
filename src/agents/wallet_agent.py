"""Wallet Agent — real wallet balances across chains."""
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
        
        # Get ETH price for USD conversion
        eth_price = await self.coingecko.get_eth_price()
        
        # Calculate totals
        wallet_data = []
        total_usd = 0
        
        for chain, bal in balances.items():
            if "error" in bal:
                wallet_data.append({"chain": chain, "balance": 0, "usd": 0, "error": bal["error"]})
                continue
            
            native_balance = bal.get("balance", 0)
            # Approximate USD (ETH price for ETH-based chains, rough estimate for others)
            chain_info = self.alchemy.get_chain_info().get(chain, {})
            symbol = chain_info.get("symbol", "ETH")
            
            if symbol == "ETH":
                usd = native_balance * eth_price
            elif symbol == "BNB":
                usd = native_balance * 600  # rough BNB price
            elif symbol == "MATIC":
                usd = native_balance * 0.7
            elif symbol == "AVAX":
                usd = native_balance * 35
            else:
                usd = native_balance * eth_price  # fallback
            
            wallet_data.append({
                "chain": chain,
                "chain_name": chain_info.get("name", chain),
                "symbol": symbol,
                "balance": round(native_balance, 6),
                "usd": round(usd, 2)
            })
            total_usd += usd
        
        return {
            "address": address,
            "balances": wallet_data,
            "total_usd": round(total_usd, 2),
            "eth_price": eth_price,
            "chains_checked": len(wallet_data)
        }
