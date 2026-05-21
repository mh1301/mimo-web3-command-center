"""Merkl.xyz Client — yield opportunities from Merkl."""
import httpx
from typing import List, Optional

MERKL_BASE = "https://api.merkl.xyz"

class MerklClient:
    def __init__(self):
        self._cache = {}
        self._cache_time = 0
        self._cache_ttl = 300

    async def get_opportunities(self, chains: List[str] = None, limit: int = 50) -> list:
        """Get yield opportunities from Merkl."""
        import time
        now = time.time()
        
        if "opportunities" in self._cache and now - self._cache_time < self._cache_ttl:
            data = self._cache["opportunities"]
        else:
            async with httpx.AsyncClient(timeout=20.0) as client:
                # Try v3 endpoints
                for path in ["/v3/opportunities", "/v3/campaigns", "/opportunities"]:
                    try:
                        resp = await client.get(f"{MERKL_BASE}{path}")
                        if resp.status_code == 200:
                            data = resp.json()
                            self._cache["opportunities"] = data
                            self._cache_time = now
                            break
                    except:
                        continue
                else:
                    return self._fallback_data()
        
        # Parse and filter
        opportunities = []
        items = data if isinstance(data, list) else data.get("items", data.get("data", []))
        
        for item in items[:limit]:
            chain = item.get("chain", item.get("network", ""))
            if chains and chain not in chains:
                continue
            opportunities.append({
                "protocol": item.get("protocol", item.get("name", "")),
                "chain": chain,
                "symbol": item.get("symbol", item.get("token", "")),
                "apy": item.get("apy", item.get("apr", 0)),
                "tvl": item.get("tvl", item.get("tvlUsd", 0)),
                "rewards": item.get("rewards", []),
                "campaign_id": item.get("campaignId", item.get("id", "")),
            })
        
        return opportunities

    def _fallback_data(self) -> list:
        """Fallback: Merkl API structure may have changed, return empty with note."""
        return [{"note": "Merkl API endpoint not available — using DeFiLlama as primary yield source"}]
