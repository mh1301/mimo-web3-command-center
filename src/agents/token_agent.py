"""Token Agent — DeBank-like token holdings with prices."""
from .base import BaseAgent

class TokenAgent(BaseAgent):
    def __init__(self, alchemy, coingecko, llm=None):
        super().__init__("token", llm)
        self.alchemy = alchemy
        self.coingecko = coingecko

    async def execute(self, payload: dict) -> dict:
        address = payload.get("address", "")
        chains = payload.get("chains", ["ethereum"])  # Default ethereum only for speed
        
        if not address:
            return {"error": "No address provided"}
        
        all_tokens = []
        
        for chain in chains:
            # Get ERC-20 token balances with metadata
            tokens = self.alchemy.get_token_balances_with_metadata(chain, address)
            
            for tok in tokens:
                raw = tok["balance_raw"]
                decimals = tok.get("decimals") or 18  # default 18 if None
                human_balance = raw / (10 ** decimals)
                
                all_tokens.append({
                    "chain": chain,
                    "name": tok["name"],
                    "symbol": tok["symbol"],
                    "contract": tok["contract"],
                    "balance": human_balance,
                    "decimals": decimals,
                    "logo": tok["logo"],
                })
        
        # Try to get prices from CoinGecko for known tokens
        # Map common contract addresses to CoinGecko IDs
        CONTRACT_TO_COINGECKO = {
            "0xdac17f958d2ee523a2206206994597c13d831ec7": "tether",
            "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": "usd-coin",
            "0x6b175474e89094c44da98b954eedeac495271d0f": "dai",
            "0x2260fac5e5542a773aa44fbcfedf7c193bc2c599": "wrapped-bitcoin",
            "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": "weth",
            "0x7fc66500c84a76ad7e9c93437bfc5ac33e2ddae9": "aave",
            "0x1f9840a85d5af5bf1d1762f925bdaddc4201f984": "uniswap",
            "0x514910771af9ca656af840dff83e8264ecf986ca": "chainlink",
            "0x7d1afa7b718fb893db30a3abc0cfc608aacfebb0": "matic-network",
            "0xae78736cd615f374d3085123a210448e74fc6393": "rocket-pool-eth",
            "0x5a98fcbea516cf06857215779fd812ca3bef1b32": "lido-dao",
            "0xbe9895146f7af43049ca1c1ae358b0541ea49704": "coinbase-wrapped-staked-eth",
            "0x58d97b57bb95320f9a05dc918aef65434969c2b2": "morpho",  # MORPHO token
            "0x0765e17a71899b012b8325d58e59a8ab76115274": "morpho",  # MORPHO (alt)
        }
        
        # Get prices for known tokens
        known_ids = []
        for tok in all_tokens:
            cg_id = CONTRACT_TO_COINGECKO.get(tok["contract"].lower())
            if cg_id:
                known_ids.append(cg_id)
                tok["coingecko_id"] = cg_id
        
        if known_ids:
            try:
                prices = await self.coingecko.get_prices(list(set(known_ids)))
                for tok in all_tokens:
                    cg_id = tok.get("coingecko_id")
                    if cg_id and cg_id in prices:
                        price = prices[cg_id].get("usd", 0)
                        tok["price"] = price
                        tok["value_usd"] = tok["balance"] * price
                        tok["change_24h"] = prices[cg_id].get("usd_24h_change", 0)
            except Exception:
                pass
        
        # Calculate totals
        total_value = sum(t.get("value_usd", 0) for t in all_tokens)
        
        # Sort by value
        all_tokens.sort(key=lambda x: x.get("value_usd", 0), reverse=True)
        
        return {
            "address": address,
            "tokens": all_tokens,
            "total_tokens": len(all_tokens),
            "total_value_usd": round(total_value, 2),
            "chains_scanned": len(chains),
        }
