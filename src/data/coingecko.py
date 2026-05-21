"""CoinGecko Client — real token prices."""
import httpx
from typing import List

BASE_URL = "https://api.coingecko.com/api/v3"

# Common token IDs mapping
TOKEN_IDS = {
    "ETH": "ethereum", "BTC": "bitcoin", "BNB": "binancecoin", "MATIC": "matic-network",
    "AVAX": "avalanche-2", "OP": "optimism", "ARB": "arbitrum", "USDT": "tether",
    "USDC": "usd-coin", "DAI": "dai", "LINK": "chainlink", "UNI": "uniswap",
    "AAVE": "aave", "CRV": "curve-dao-token", "MKR": "maker", "LDO": "lido-dao",
    "RPL": "rocket-pool", "COMP": "compound-governance-token", "SNX": "havven",
    "SUSHI": "sushi", "YFI": "yearn-finance", "DYDX": "dydx-chain",
}

class CoinGeckoClient:
    def __init__(self):
        self._price_cache = {}
        self._cache_time = 0

    async def get_prices(self, ids: List[str], vs_currency: str = "usd") -> dict:
        """Get current prices for multiple tokens."""
        import time
        now = time.time()
        
        # Cache for 60 seconds
        cache_key = ",".join(sorted(ids))
        if cache_key in self._price_cache and now - self._cache_time < 60:
            return self._price_cache[cache_key]
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{BASE_URL}/simple/price", params={
                "ids": ",".join(ids),
                "vs_currencies": vs_currency,
                "include_24hr_change": "true",
                "include_market_cap": "true",
                "include_24hr_vol": "true"
            })
            resp.raise_for_status()
            data = resp.json()
            
            self._price_cache[cache_key] = data
            self._cache_time = now
            return data

    async def get_price(self, token_id: str) -> dict:
        """Get price for a single token."""
        data = await self.get_prices([token_id])
        return data.get(token_id, {})

    async def get_top_coins(self, limit: int = 20) -> list:
        """Get top coins by market cap."""
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{BASE_URL}/coins/markets", params={
                "vs_currency": "usd",
                "order": "market_cap_desc",
                "per_page": limit,
                "page": 1,
                "sparkline": "false",
                "price_change_percentage": "24h,7d"
            })
            resp.raise_for_status()
            return resp.json()

    def resolve_token_id(self, symbol: str) -> str:
        """Resolve token symbol to CoinGecko ID."""
        return TOKEN_IDS.get(symbol.upper(), symbol.lower())

    async def get_eth_price(self) -> float:
        """Get current ETH price."""
        data = await self.get_price("ethereum")
        return data.get("usd", 0)
