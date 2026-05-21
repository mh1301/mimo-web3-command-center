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

kernel = AgentKernel()
llm = LLMClient()
alchemy = AlchemyClient()
defillama = DeFiLlamaClient()
coingecko = CoinGeckoClient()
merkl = MerklClient()

# Default wallets to monitor
DEFAULT_WALLETS = [
    "0x400383f348687b9C855c0A8c4f961c6722E296dF",  # main
    "0xdE80F3a98Eb6Ff1B8DeA2c31ad9191ff7BD160f4",  # wallet2
    "0xD50D80C062Ee36D6615064063EDA549500303d6D",  # wallet3
    "0xBA86d9273d2e3BC9B9FCfe22a099b229F37F6B36",  # wallet4
    "0x14Ed91c924fBdd7Dd6883bA3846C94B88Ab6D5ff",  # wallet5
    "0x54545d05a23A2FFB5B9ac15d0A79d01A58cf144d",  # wallet6
    "0x4485b51315A423142032cb4DD57a7Bd693458b61",  # wallet7
    "0xDB281f1E8f94622cD8C9A97b99F1337e5F3225dC",  # wallet8
    "0xE0FD23484aE5adE701bEEA95022f5397771d45A0",  # wallet9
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
    eth_price = await coingecko.get_eth_price()
    
    for addr in DEFAULT_WALLETS:
        balances = alchemy.get_balances_multichain(addr)
        total_usd = 0
        chain_data = []
        for chain, bal in balances.items():
            if "error" in bal:
                chain_data.append({"chain": chain, "balance": 0, "usd": 0})
                continue
            native = bal.get("balance", 0)
            symbol = alchemy.get_chain_info().get(chain, {}).get("symbol", "ETH")
            if symbol == "ETH":
                usd = native * eth_price
            elif symbol == "BNB":
                usd = native * 600
            elif symbol == "MATIC":
                usd = native * 0.7
            elif symbol == "AVAX":
                usd = native * 35
            else:
                usd = native * eth_price
            chain_data.append({"chain": chain, "balance": round(native, 6), "usd": round(usd, 2)})
            total_usd += usd
        results.append({"address": addr, "balances": chain_data, "total_usd": round(total_usd, 2)})
    
    return {"wallets": results, "total_wallets": len(results), "eth_price": eth_price}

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

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=80)
