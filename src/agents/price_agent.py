"""Price Agent — real token prices from CoinGecko."""
from .base import BaseAgent

class PriceAgent(BaseAgent):
    def __init__(self, coingecko, llm=None):
        super().__init__("price", llm)
        self.coingecko = coingecko

    async def execute(self, payload: dict) -> dict:
        mode = payload.get("mode", "top")  # top, specific, watchlist
        tokens = payload.get("tokens", [])
        limit = payload.get("limit", 20)
        
        if mode == "specific" and tokens:
            # Get specific token prices
            ids = [self.coingecko.resolve_token_id(t) for t in tokens]
            prices = await self.coingecko.get_prices(ids)
            
            result = []
            for token in tokens:
                token_id = self.coingecko.resolve_token_id(token)
                price_data = prices.get(token_id, {})
                result.append({
                    "symbol": token.upper(),
                    "price": price_data.get("usd", 0),
                    "change_24h": price_data.get("usd_24h_change", 0),
                    "market_cap": price_data.get("usd_market_cap", 0),
                    "volume_24h": price_data.get("usd_24h_vol", 0),
                })
            
            return {"prices": result, "mode": mode}
        
        else:
            # Get top coins
            coins = await self.coingecko.get_top_coins(limit=limit)
            
            result = []
            for coin in coins:
                result.append({
                    "symbol": coin.get("symbol", "").upper(),
                    "name": coin.get("name", ""),
                    "price": coin.get("current_price", 0),
                    "change_24h": round(coin.get("price_change_percentage_24h", 0) or 0, 2),
                    "change_7d": round(coin.get("price_change_percentage_7d_in_currency", 0) or 0, 2),
                    "market_cap": coin.get("market_cap", 0),
                    "volume_24h": coin.get("total_volume", 0),
                    "image": coin.get("image", ""),
                })
            
            return {"prices": result, "mode": mode, "count": len(result)}
