"""MiMo Web3 Command Center — FastAPI server."""
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates

from src.core.kernel import AgentKernel
from src.core.llm import LLMClient
from src.data.alchemy import AlchemyClient, CHAINS
from src.data.defillama import DeFiLlamaClient
from src.data.coingecko import CoinGeckoClient
from src.data.merkl import MerklClient
from src.agents.wallet_agent import WalletAgent
from src.agents.gas_agent import GasAgent
from src.agents.yield_agent import YieldAgent
from src.agents.price_agent import PriceAgent
from src.agents.activity_agent import ActivityAgent
from src.agents.pnl_agent import PnLAgent
from src.agents.token_agent import TokenAgent

kernel = AgentKernel()
llm = LLMClient()
alchemy = AlchemyClient()
defillama = DeFiLlamaClient()
coingecko = CoinGeckoClient()
merkl = MerklClient()

# Default wallets to monitor (10 HD wallets from OKX seed)
DEFAULT_WALLETS = [
    "0xD1a9D199303438f42a20c5cd00e01B924F58A3A1",  # Account 1
    "0xD81319C0dBaB0397737315B66Ee29e737089fEB2",  # Account 2
    "0x93cbd8b0419325A10dF868B28F4be60Edbf95876",  # Account 3
    "0xf6B39Caedf68A3229ea37bE4F47A224FAE444fa1",  # Account 4
    "0x99e76b42413874E7C36080BADA0E605b85F72931",  # Account 5
    "0xd46e22136108553DDae82B69561cB25dCF8137DB",  # Account 6
    "0x640DD461C40D30592a28A34389Fea9360ff6E10b",  # Account 7
    "0x4Eb17AE41722D03E4d114d71993aAF92BcA2bCE0",  # Account 8
    "0xA086bF76FaDD1f81a38651d36fbBcE91E7E821ef",  # Account 9
    "0xF739E236fbaFe17874E03274561fA74fbB15B4ca",  # Account 10
]

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[boot] MiMo Web3 Command Center starting...")
    kernel.register("wallet", WalletAgent(alchemy, coingecko, llm))
    kernel.register("gas", GasAgent(alchemy, llm))
    kernel.register("yield", YieldAgent(defillama, merkl, llm))
    kernel.register("price", PriceAgent(coingecko, llm))
    kernel.register("activity", ActivityAgent(alchemy, llm))
    kernel.register("pnl", PnLAgent(alchemy, coingecko, llm))
    kernel.register("token", TokenAgent(alchemy, coingecko, llm))
    await kernel.start_all()
    print("[boot] All 6 agents running")
    yield
    await kernel.stop_all()

app = FastAPI(title="MiMo Web3 Command Center", lifespan=lifespan)
templates = Jinja2Templates(directory="templates")

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/health")
async def health():
    return {"status": "ok", "agents": kernel.status()}

@app.get("/api/agents")
async def agents_status():
    return kernel.status()

@app.get("/api/chains")
async def chains():
    return alchemy.get_chain_info()

@app.post("/api/wallet")
async def wallet_endpoint(request: Request):
    body = await request.json()
    address = body.get("address", DEFAULT_WALLETS[0])
    kernel.metrics["total_queries"] += 1
    result = await kernel.dispatch("wallet", {"address": address})
    return result

@app.post("/api/wallets/all")
async def all_wallets():
    """Get all wallets overview."""
    kernel.metrics["total_queries"] += 1
    results = []
    
    # Collect all symbols needed across all wallets
    chain_info = alchemy.get_chain_info()
    symbols = set()
    all_balances = {}
    for addr in DEFAULT_WALLETS:
        balances = alchemy.get_balances_multichain(addr)
        all_balances[addr] = balances
        for chain, bal in balances.items():
            if "error" not in bal:
                symbols.add(chain_info.get(chain, {}).get("symbol", "ETH"))
    
    # Fetch real prices in ONE batch
    prices = await coingecko.get_native_prices(list(symbols))
    
    for addr in DEFAULT_WALLETS:
        balances = all_balances[addr]
        total_usd = 0
        chain_data = []
        for chain, bal in balances.items():
            if "error" in bal:
                chain_data.append({"chain": chain, "balance": 0, "usd": 0})
                continue
            native = bal.get("balance", 0)
            symbol = chain_info.get(chain, {}).get("symbol", "ETH")
            price = prices.get(symbol, 0)
            usd = native * price
            chain_data.append({"chain": chain, "balance": round(native, 6), "usd": round(usd, 2)})
            total_usd += usd
        results.append({"address": addr, "balances": chain_data, "total_usd": round(total_usd, 2)})
    
    return {"wallets": results, "total_wallets": len(results), "prices": {k: round(v, 4) for k, v in prices.items()}}

@app.post("/api/gas")
async def gas_endpoint():
    kernel.metrics["total_queries"] += 1
    return await kernel.dispatch("gas", {})

@app.post("/api/yield")
async def yield_endpoint(request: Request):
    body = await request.json()
    kernel.metrics["total_queries"] += 1
    return await kernel.dispatch("yield", body)

@app.post("/api/price")
async def price_endpoint(request: Request):
    body = await request.json()
    kernel.metrics["total_queries"] += 1
    return await kernel.dispatch("price", body)

@app.post("/api/activity")
async def activity_endpoint(request: Request):
    body = await request.json()
    kernel.metrics["total_queries"] += 1
    return await kernel.dispatch("activity", body)

@app.post("/api/pnl")
async def pnl_endpoint(request: Request):
    body = await request.json()
    kernel.metrics["total_queries"] += 1
    return await kernel.dispatch("pnl", body)

@app.post("/api/search")
async def search_endpoint(request: Request):
    """Search any address — full overview (balance + tokens + activity)."""
    body = await request.json()
    address = body.get("address", "")
    chain = body.get("chain", "ethereum")
    
    if not address:
        return {"error": "No address provided"}
    
    kernel.metrics["total_queries"] += 1
    
    # Get balance across all chains
    wallet_result = await kernel.dispatch("wallet", {"address": address})
    
    # Get activity on selected chain
    activity_result = await kernel.dispatch("activity", {"address": address, "chain": chain, "limit": 10})
    
    # Get PnL
    pnl_result = await kernel.dispatch("pnl", {"address": address})
    
    # Get token holdings (DeBank-like)
    token_result = await kernel.dispatch("token", {"address": address})
    
    return {
        "address": address,
        "wallet": wallet_result,
        "activity": activity_result,
        "pnl": pnl_result,
        "tokens": token_result,
    }

@app.post("/api/ai-analyze")
async def ai_analyze_endpoint(request: Request):
    """MiMo AI Analysis — generate insights for a wallet address."""
    body = await request.json()
    address = body.get("address", "")
    wallet_data = body.get("wallet", {})
    token_data = body.get("tokens", {})
    pnl_data = body.get("pnl", {})
    
    if not address:
        return {"error": "No address provided"}
    
    kernel.metrics["total_queries"] += 1
    
    # Build context for LLM
    balances = wallet_data.get("balances", [])
    tokens = token_data.get("tokens", [])
    total_native = wallet_data.get("total_usd", 0)
    total_tokens = token_data.get("total_value_usd", 0)
    
    # Format balance info
    balance_text = ""
    for b in balances:
        if b.get("balance", 0) > 0.0001:
            balance_text += f"- {b['chain']}: {b['balance']:.6f} {b.get('symbol','?')} (${b.get('usd',0):.2f})\n"
    
    token_text = ""
    for t in tokens:
        if t.get("balance", 0) > 0.0001:
            token_text += f"- {t['symbol']}: {t['balance']:.4f} (${t.get('value_usd',0):.2f}) on {t['chain']}\n"
    
    system_prompt = """You are MiMo AI, a Web3 portfolio analyst. Analyze the wallet data and provide:
1. Portfolio Summary (1-2 sentences)
2. Risk Assessment (idle assets, concentration risk)
3. Optimization Suggestions (where to deploy idle capital for yield)
4. Actionable Recommendations (specific protocols with current APY)

Be concise, specific, and use real protocol names (Aave, Compound, Lido, Morpho, etc).
Format: Use bullet points. Include specific dollar amounts and percentages.
Max 200 words."""

    user_prompt = f"""Wallet: {address}
Total Value: ${total_native + total_tokens:.2f}

Native Balances:
{balance_text if balance_text else "No native balances"}

Token Holdings:
{token_text if token_text else "No token holdings"}

Analyze this portfolio and provide recommendations."""

    try:
        analysis = await llm.generate(system_prompt, user_prompt, temperature=0.7, max_tokens=400)
        return {
            "address": address,
            "analysis": analysis,
            "total_value": round(total_native + total_tokens, 2),
        }
    except Exception as e:
        return {
            "address": address,
            "analysis": f"AI analysis unavailable: {str(e)}",
            "total_value": round(total_native + total_tokens, 2),
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=80)
