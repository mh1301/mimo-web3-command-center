"""Alchemy RPC Client — real blockchain data from Alchemy."""
import httpx
import os
import time
from typing import Optional, List

ALCHEMY_KEY = open(os.path.expanduser("~/.alchemy_key")).read().strip()

CHAINS = {
    "ethereum": {"rpc": f"https://eth-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}", "chain_id": 1, "symbol": "ETH", "explorer": "etherscan.io", "name": "Ethereum"},
    "bsc": {"rpc": f"https://bnb-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}", "chain_id": 56, "symbol": "BNB", "explorer": "bscscan.com", "name": "BSC"},
    "polygon": {"rpc": f"https://polygon-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}", "chain_id": 137, "symbol": "MATIC", "explorer": "polygonscan.com", "name": "Polygon"},
    "arbitrum": {"rpc": f"https://arb-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}", "chain_id": 42161, "symbol": "ETH", "explorer": "arbiscan.io", "name": "Arbitrum"},
    "optimism": {"rpc": f"https://opt-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}", "chain_id": 10, "symbol": "ETH", "explorer": "optimistic.etherscan.io", "name": "Optimism"},
    "avalanche": {"rpc": f"https://avax-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}", "chain_id": 43114, "symbol": "AVAX", "explorer": "snowtrace.io", "name": "Avalanche"},
    "base": {"rpc": f"https://base-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}", "chain_id": 8453, "symbol": "ETH", "explorer": "basescan.org", "name": "Base"},
    "zksync": {"rpc": f"https://zksync-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}", "chain_id": 324, "symbol": "ETH", "explorer": "explorer.zksync.io", "name": "zkSync"},
    "linea": {"rpc": f"https://linea-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}", "chain_id": 59144, "symbol": "ETH", "explorer": "lineascan.build", "name": "Linea"},
    "scroll": {"rpc": f"https://scroll-mainnet.g.alchemy.com/v2/{ALCHEMY_KEY}", "chain_id": 534352, "symbol": "ETH", "explorer": "scrollscan.com", "name": "Scroll"},
}

class AlchemyClient:
    def __init__(self):
        self._cache = {}
        self._cache_ttl = 30

    def _rpc(self, chain: str, method: str, params: list) -> dict:
        info = CHAINS.get(chain)
        if not info:
            return {"error": f"Unknown chain: {chain}"}
        payload = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        try:
            resp = httpx.post(info["rpc"], json=payload, timeout=15.0)
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                return {"error": data["error"]["message"]}
            return data.get("result", data)
        except Exception as e:
            return {"error": str(e)}

    def get_balance(self, chain: str, address: str) -> dict:
        result = self._rpc(chain, "eth_getBalance", [address, "latest"])
        if isinstance(result, str) and result.startswith("0x"):
            balance_wei = int(result, 16)
            balance_eth = balance_wei / 1e18
            return {"balance_wei": balance_wei, "balance": balance_eth, "chain": chain}
        return {"error": str(result), "chain": chain}

    def get_balances_multichain(self, address: str, chains: List[str] = None) -> dict:
        if chains is None:
            chains = list(CHAINS.keys())
        balances = {}
        for chain in chains:
            bal = self.get_balance(chain, address)
            balances[chain] = bal
        return balances

    def get_gas_price(self, chain: str) -> dict:
        result = self._rpc(chain, "eth_gasPrice", [])
        if isinstance(result, str) and result.startswith("0x"):
            gwei = int(result, 16) / 1e9
            return {"gwei": round(gwei, 4), "chain": chain, "chain_name": CHAINS[chain]["name"]}
        return {"error": str(result), "chain": chain}

    def get_gas_all_chains(self) -> list:
        results = []
        for chain in CHAINS:
            gas = self.get_gas_price(chain)
            results.append(gas)
        return results

    def get_recent_transactions(self, chain: str, address: str, limit: int = 10) -> list:
        """Get recent transactions by scanning recent blocks."""
        block_num = self.get_block_number(chain)
        if block_num == 0:
            return []
        
        txs = []
        for i in range(50):  # scan last 50 blocks
            block = self._rpc(chain, "eth_getBlockByNumber", [hex(block_num - i), True])
            if not block or not isinstance(block, dict) or "transactions" not in block:
                continue
            for tx in block.get("transactions", []):
                if not isinstance(tx, dict):
                    continue
                if tx.get("from", "").lower() == address.lower() or (tx.get("to", "") or "").lower() == address.lower():
                    value = int(tx.get("value", "0x0"), 16) / 1e18
                    txs.append({
                        "hash": tx.get("hash", ""),
                        "from": tx.get("from", ""),
                        "to": tx.get("to", "") or "Contract",
                        "value": round(value, 6),
                        "block": block_num - i,
                        "direction": "OUT" if tx.get("from", "").lower() == address.lower() else "IN"
                    })
                    if len(txs) >= limit:
                        return txs
        return txs

    def get_block_number(self, chain: str) -> int:
        result = self._rpc(chain, "eth_blockNumber", [])
        if isinstance(result, str) and result.startswith("0x"):
            return int(result, 16)
        return 0

    def get_token_balances(self, chain: str, address: str) -> list:
        """Get ERC-20 token balances using Alchemy token balances endpoint."""
        info = CHAINS.get(chain)
        if not info:
            return []
        payload = {
            "jsonrpc": "2.0", "id": 1,
            "method": "alchemy_getTokenBalances",
            "params": [address, "erc20"]
        }
        try:
            resp = httpx.post(info["rpc"], json=payload, timeout=15.0)
            resp.raise_for_status()
            data = resp.json()
            result = data.get("result", {})
            balances = []
            for item in result.get("tokenBalances", []):
                if item.get("tokenBalance", "0x0") != "0x0":
                    balance = int(item["tokenBalance"], 16)
                    if balance > 0:
                        balances.append({
                            "contract": item.get("contractAddress", ""),
                            "balance_raw": balance,
                        })
            return balances[:20]
        except Exception as e:
            return []

    def get_chain_info(self) -> dict:
        return {k: {"chain_id": v["chain_id"], "symbol": v["symbol"], "name": v["name"]} for k, v in CHAINS.items()}
