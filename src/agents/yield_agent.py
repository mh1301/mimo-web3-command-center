"""Yield Agent — real yield opportunities from DeFiLlama + Merkl."""
from .base import BaseAgent

class YieldAgent(BaseAgent):
    def __init__(self, defillama, merkl, llm=None):
        super().__init__("yield", llm)
        self.defillama = defillama
        self.merkl = merkl

    async def execute(self, payload: dict) -> dict:
        mode = payload.get("mode", "top")  # top, stablecoin, custom
        min_tvl = payload.get("min_tvl", 500000)
        min_apy = payload.get("min_apy", 5.0)
        chains = payload.get("chains", None)
        limit = payload.get("limit", 20)
        
        # Get DeFiLlama yields
        if mode == "stablecoin":
            defillama_pools = await self.defillama.get_stablecoin_yields(limit=limit)
        else:
            defillama_pools = await self.defillama.get_yield_pools(
                min_tvl=min_tvl, min_apy=min_apy, chains=chains, limit=limit
            )
        
        # Get Merkl opportunities
        merkl_opps = await self.merkl.get_opportunities(chains=chains, limit=limit)
        
        # Combine and deduplicate
        all_opportunities = []
        
        for pool in defillama_pools:
            pool_id = pool.get("pool_id", "")
            link = f"https://defillama.com/yields/pool/{pool_id}" if pool_id else ""
            all_opportunities.append({
                "source": "DeFiLlama",
                "protocol": pool["protocol"],
                "chain": pool["chain"],
                "symbol": pool["symbol"],
                "apy": pool["apy"],
                "tvl_usd": pool["tvl_usd"],
                "il_risk": pool["il_risk"],
                "stablecoin": pool["stablecoin"],
                "prediction": pool["prediction"],
                "link": link,
            })
        
        for opp in merkl_opps:
            if "note" in opp:
                continue
            all_opportunities.append({
                "source": "Merkl",
                "protocol": opp.get("protocol", ""),
                "chain": opp.get("chain", ""),
                "symbol": opp.get("symbol", ""),
                "apy": opp.get("apy", 0),
                "tvl_usd": opp.get("tvl", 0),
                "il_risk": "unknown",
                "stablecoin": False,
                "prediction": "",
            })
        
        # Sort by APY
        all_opportunities.sort(key=lambda x: x.get("apy", 0), reverse=True)
        
        # Stats
        if all_opportunities:
            avg_apy = sum(o.get("apy", 0) for o in all_opportunities) / len(all_opportunities)
            best = all_opportunities[0]
        else:
            avg_apy = 0
            best = {}
        
        return {
            "opportunities": all_opportunities[:limit],
            "total_found": len(all_opportunities),
            "avg_apy": round(avg_apy, 2),
            "best": best,
            "sources": ["DeFiLlama", "Merkl"],
        }
