"""CoinGecko Client — real token prices for ALL chains."""
import httpx
import time
from typing import List

BASE_URL = "https://api.coingecko.com/api/v3"

# Complete native token mapping — every symbol in our 35 chains
TOKEN_IDS = {
    # Ethereum & L2s (ETH-based)
    "ETH": "ethereum", "WETH": "weth",
    # Alt L1s
    "BNB": "binancecoin", "MATIC": "matic-network", "POL": "matic-network",
    "AVAX": "avalanche-2", "SOL": "solana",
    "FTM": "fantom", "CRO": "crypto-com-chain",
    "CELO": "celo", "GLMR": "moonbeam", "MOVR": "moonriver",
    "METIS": "metis-token", "KAVA": "kava", "MNT": "mantle",
    "ONE": "harmony", "SEI": "sei-network",
    "BERA": "berachain-bera", "S": "sonic-3",
    "G": "gravity", "MON": "monad",
    "PLUME": "plume", "XDAI": "xdai",
    # Stablecoins
    "USDT": "tether", "USDC": "usd-coin", "DAI": "dai",
    # DeFi / Utility
    "LINK": "chainlink", "UNI": "uniswap", "AAVE": "aave",
    "CRV": "curve-dao-token", "MKR": "maker", "LDO": "lido-dao",
    "RPL": "rocket-pool", "COMP": "compound-governance-token",
    "SNX": "havven", "SUSHI": "sushi", "YFI": "yearn-finance",
    "DYDX": "dydx-chain", "OP": "optimism", "ARB": "arbitrum",
    "MORPHO": "morpho",
}

# Fallback prices for tokens that might not be on CoinGecko (in case API fails)
FALLBACK_PRICES = {
    "ETH": 1800, "BNB": 600, "MATIC": 0.25, "POL": 0.25,
    "AVAX": 22, "SOL": 145, "FTM": 0.35, "CRO": 0.08,
    "CELO": 0.45, "GLMR": 0.12, "MOVR": 0.60, "METIS": 18,
    "KAVA": 0.40, "MNT": 0.85, "ONE": 0.012, "SEI": 0.18,
    "BERA": 3.5, "S": 0.55, "G": 0.015, "MON": 0.00,
    "PLUME": 0.02, "XDAI": 1.0, "USDT": 1.0, "USDC": 1.0, "DAI": 1.0,
}

class CoinGeckoClient:
    def __init__(self):
        self._price_cache = {}
        self._cache_time = 0
        self._native_price_cache = {}
        self._native_cache_time = 0

    async def get_prices(self, ids: List[str], vs_currency: str = "usd") -> dict:
        """Get current prices for multiple CoinGecko IDs."""
        now = time.time()
        cache_key = ",".join(sorted(ids))
        if cache_key in self._price_cache and now - self._cache_time < 60:
            return self._price_cache[cache_key]
        
        try:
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
        except Exception as e:
            print(f"CoinGecko error: {e}")
            return {}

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
        return data.get("usd", FALLBACK_PRICES["ETH"])

    async def get_native_prices(self, symbols: List[str]) -> dict:
        """Get prices for native tokens. Returns {SYMBOL: price_usd} dict.
        Uses batched CoinGecko call with fallback to hardcoded prices."""
        now = time.time()
        # Check cache (5 min for native prices)
        if self._native_price_cache and now - self._native_cache_time < 300:
            result = {}
            for sym in symbols:
                s = sym.upper()
                result[s] = self._native_price_cache.get(s, FALLBACK_PRICES.get(s, 0))
            return result

        # Resolve all symbols to CoinGecko IDs
        resolve_map = {}  # coingecko_id -> symbol
        for sym in symbols:
            s = sym.upper()
            cg_id = TOKEN_IDS.get(s)
            if cg_id:
                resolve_map[cg_id] = s

        # Batch fetch from CoinGecko
        prices_map = {}
        if resolve_map:
            try:
                cg_ids = list(resolve_map.keys())
                raw = await self.get_prices(cg_ids)
                for cg_id, data in raw.items():
                    sym = resolve_map.get(cg_id)
                    if sym and "usd" in data:
                        prices_map[sym] = data["usd"]
            except Exception as e:
                print(f"CoinGecko batch error: {e}")

        # Merge with fallback for missing
        result = {}
        for sym in symbols:
            s = sym.upper()
            if s in prices_map:
                result[s] = prices_map[s]
            else:
                result[s] = FALLBACK_PRICES.get(s, 0)

        # Update cache
        self._native_price_cache = {**self._native_price_cache, **prices_map}
        self._native_cache_time = now

        return result
