"""DeFiLlama Client — real yield data from DeFiLlama API."""
import httpx
from typing import List, Optional

YIELDS_URL = "https://yields.llama.fi/pools"
TVL_URL = "https://api.llama.fi/protocols"

class DeFiLlamaClient:
    def __init__(self):
        self._pools_cache = None
        self._cache_time = 0
        self._cache_ttl = 300  # 5 minutes

    async def get_yield_pools(self, min_tvl: float = 100000, min_apy: float = 1.0, 
                                chains: List[str] = None, stablecoins: bool = False,
                                limit: int = 50) -> list:
        """Get yield pools from DeFiLlama."""
        import time
        now = time.time()
        
        if self._pools_cache is None or now - self._cache_time > self._cache_ttl:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.get(YIELDS_URL)
                resp.raise_for_status()
                data = resp.json()
                self._pools_cache = data.get("data", [])
                self._cache_time = now
        
        pools = self._pools_cache
        
        # Filter
        filtered = []
        for p in pools:
            tvl = p.get("tvlUsd", 0) or 0
            apy = p.get("apy", 0) or 0
            chain = p.get("chain", "")
            stable = p.get("stablecoin", False)
            
            if tvl < min_tvl:
                continue
            if apy < min_apy:
                continue
            if chains and chain not in chains:
                continue
            if stablecoins and not stable:
                continue
            
            filtered.append({
                "chain": chain,
                "protocol": p.get("project", ""),
                "symbol": p.get("symbol", ""),
                "tvl_usd": tvl,
                "apy": round(apy, 2),
                "apy_base": round(p.get("apyBase", 0) or 0, 2),
                "apy_reward": round(p.get("apyReward", 0) or 0, 2),
                "il_risk": p.get("ilRisk", "unknown"),
                "stablecoin": stable,
                "exposure": p.get("exposure", "unknown"),
                "pool_id": p.get("pool", ""),
                "prediction": p.get("predictions", {}).get("predictedClass", ""),
            })
        
        # Sort by APY descending
        filtered.sort(key=lambda x: x["apy"], reverse=True)
        return filtered[:limit]

    async def get_top_yields(self, limit: int = 20) -> list:
        """Get top yield opportunities by APY with minimum TVL."""
        return await self.get_yield_pools(min_tvl=500000, min_apy=5.0, limit=limit)

    async def get_stablecoin_yields(self, limit: int = 20) -> list:
        """Get top stablecoin yields (low risk)."""
        return await self.get_yield_pools(min_tvl=1000000, min_apy=1.0, stablecoins=True, limit=limit)

    async def get_protocols(self, limit: int = 20) -> list:
        """Get top protocols by TVL."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(TVL_URL)
            resp.raise_for_status()
            data = resp.json()
            
            protocols = []
            for p in data[:limit]:
                protocols.append({
                    "name": p.get("name", ""),
                    "tvl": p.get("tvl", 0),
                    "chain": p.get("chain", "Multi"),
                    "category": p.get("category", ""),
                    "change_1d": round(p.get("change_1d", 0) or 0, 2),
                    "change_7d": round(p.get("change_7d", 0) or 0, 2),
                })
            return protocols
