"""Alchemy RPC Client — real blockchain data from Alchemy."""
import httpx
import os
import concurrent.futures

# Thread pool for parallel RPC calls
_executor = concurrent.futures.ThreadPoolExecutor(max_workers=20)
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
    "monad": {"rpc": "https://rpc.monad.xyz", "chain_id": 143, "symbol": "MON", "explorer": "monadscan.io", "name": "Monad"},
    "cronos": {"rpc": "https://evm.cronos.org", "chain_id": 25, "symbol": "CRO", "explorer": "explorer.cronos.org", "name": "Cronos"},
    "fantom": {"rpc": "https://rpcapi.fantom.network", "chain_id": 250, "symbol": "FTM", "explorer": "ftmscan.com", "name": "Fantom"},
    "gnosis": {"rpc": "https://rpc.gnosischain.com", "chain_id": 100, "symbol": "XDAI", "explorer": "gnosisscan.io", "name": "Gnosis"},
    "celo": {"rpc": "https://forno.celo.org", "chain_id": 42220, "symbol": "CELO", "explorer": "celoscan.io", "name": "Celo"},
    "moonbeam": {"rpc": "https://rpc.api.moonbeam.network", "chain_id": 1284, "symbol": "GLMR", "explorer": "moonbeam.moonscan.io", "name": "Moonbeam"},
    "moonriver": {"rpc": "https://rpc.api.moonriver.moonbeam.network", "chain_id": 1285, "symbol": "MOVR", "explorer": "moonriver.moonscan.io", "name": "Moonriver"},
    "metis": {"rpc": "https://andromeda.metis.io/?owner=1088", "chain_id": 1088, "symbol": "METIS", "explorer": "andromeda-explorer.metis.io", "name": "Metis"},
    "aurora": {"rpc": "https://mainnet.aurora.dev", "chain_id": 1313161554, "symbol": "ETH", "explorer": "explorer.aurora.dev", "name": "Aurora"},
    "kava": {"rpc": "https://evm.kava.io", "chain_id": 2222, "symbol": "KAVA", "explorer": "kavascan.com", "name": "Kava"},
    "mantle": {"rpc": "https://rpc.mantle.xyz", "chain_id": 5000, "symbol": "MNT", "explorer": "mantlescan.xyz", "name": "Mantle"},
    "blast": {"rpc": "https://rpc.blast.io", "chain_id": 81457, "symbol": "ETH", "explorer": "blastscan.io", "name": "Blast"},
    "manta": {"rpc": "https://pacific-rpc.manta.network/http", "chain_id": 169, "symbol": "ETH", "explorer": "pacific-explorer.manta.network", "name": "Manta"},
    "zora": {"rpc": "https://rpc.zora.energy", "chain_id": 7777777, "symbol": "ETH", "explorer": "explorer.zora.energy", "name": "Zora"},
    "mode": {"rpc": "https://mainnet.mode.network", "chain_id": 34443, "symbol": "ETH", "explorer": "explorer.mode.network", "name": "Mode"},
    "opbnb": {"rpc": "https://opbnb-mainnet-rpc.bnbchain.org", "chain_id": 204, "symbol": "BNB", "explorer": "mainnet.opbnbscan.com", "name": "opBNB"},
    "sei": {"rpc": "https://evm-rpc.sei-apis.com", "chain_id": 1329, "symbol": "SEI", "explorer": "seiscan.io", "name": "Sei"},
    "taiko": {"rpc": "https://rpc.taiko.xyz", "chain_id": 167000, "symbol": "ETH", "explorer": "taikoscan.io", "name": "Taiko"},
    "sonic": {"rpc": "https://rpc.soniclabs.com", "chain_id": 146, "symbol": "S", "explorer": "sonicscan.org", "name": "Sonic"},
    "berachain": {"rpc": "https://rpc.berachain.com", "chain_id": 80094, "symbol": "BERA", "explorer": "berascan.com", "name": "Berachain"},
    "gravity": {"rpc": "https://rpc.ankr.com/gravity", "chain_id": 1625, "symbol": "G", "explorer": "explorer.gravity.xyz", "name": "Gravity"},
    "ink": {"rpc": "https://rpc-gel.inkonchain.com", "chain_id": 57073, "symbol": "ETH", "explorer": "explorer.inkonchain.com", "name": "Ink"},
    "abstract": {"rpc": "https://api.mainnet.abs.xyz", "chain_id": 2741, "symbol": "ETH", "explorer": "abscan.org", "name": "Abstract"},
    "plume": {"rpc": "https://plume.drpc.org", "chain_id": 98866, "symbol": "PLUME", "explorer": "explorer.plume.org", "name": "Plume"},
    "worldchain": {"rpc": "https://worldchain-mainnet.g.alchemy.com/public", "chain_id": 480, "symbol": "ETH", "explorer": "worldscan.org", "name": "World Chain"},
    "harmony": {"rpc": "https://api.harmony.one", "chain_id": 1666600000, "symbol": "ONE", "explorer": "explorer.harmony.one", "name": "Harmony"},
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
        """Get balances across multiple chains in parallel."""
        results = self.get_all_balances_parallel(address)
        balances = {}
        for r in results:
            chain = r.get("chain", "")
            if chain:
                balances[chain] = r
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


    def get_token_metadata(self, chain: str, contract: str) -> dict:
        """Get ERC-20 token metadata (name, symbol, decimals)."""
        result = self._rpc(chain, "alchemy_getTokenMetadata", [contract])
        if isinstance(result, dict) and "decimals" in result:
            return {
                "name": result.get("name") or "Unknown",
                "symbol": result.get("symbol") or "???",
                "decimals": result.get("decimals") or 18,
                "logo": result.get("logo") or "",
            }
        return {"name": "Unknown", "symbol": "???", "decimals": 18, "logo": ""}

    def get_token_balances_with_metadata(self, chain: str, address: str) -> list:
        """Get ERC-20 token balances with metadata."""
        info = CHAINS.get(chain)
        if not info:
            return []
        payload = {
            "jsonrpc": "2.0", "id": 1,
            "method": "alchemy_getTokenBalances",
            "params": [address, "erc20"]
        }
        
        # Known token metadata (avoid per-token RPC)
        KNOWN_TOKENS = {
            "0xdac17f958d2ee523a2206206994597c13d831ec7": {"name":"Tether","symbol":"USDT","decimals":6},
            "0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48": {"name":"USD Coin","symbol":"USDC","decimals":6},
            "0x6b175474e89094c44da98b954eedeac495271d0f": {"name":"Dai","symbol":"DAI","decimals":18},
            "0x2260fac5e5542a773aa44fbcfedf7c193bc2c599": {"name":"Wrapped Bitcoin","symbol":"WBTC","decimals":8},
            "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2": {"name":"Wrapped Ether","symbol":"WETH","decimals":18},
            "0x7fc66500c84a76ad7e9c93437bfc5ac33e2ddae9": {"name":"Aave","symbol":"AAVE","decimals":18},
            "0x1f9840a85d5af5bf1d1762f925bdaddc4201f984": {"name":"Uniswap","symbol":"UNI","decimals":18},
            "0x514910771af9ca656af840dff83e8264ecf986ca": {"name":"Chainlink","symbol":"LINK","decimals":18},
            "0xae78736cd615f374d3085123a210448e74fc6393": {"name":"Rocket Pool ETH","symbol":"rETH","decimals":18},
            "0x7d1afa7b718fb893db30a3abc0cfc608aacfebb0": {"name":"Polygon","symbol":"MATIC","decimals":18},
            "0x5a98fcbea516cf06857215779fd812ca3bef1b32": {"name":"Lido DAO","symbol":"LDO","decimals":18},
            "0xd533a949740bb3306d119cc777fa900ba034cd52": {"name":"Curve DAO","symbol":"CRV","decimals":18},
            "0x9f8f72aa9304c8b593d555f12ef6589cc3a579a2": {"name":"Maker","symbol":"MKR","decimals":18},
            "0x4d224452801aced8b2f0aebe155379bb5d594381": {"name":"ApeCoin","symbol":"APE","decimals":18},
            "0x7f39c581f595b53c5cb19bd0b3f8da6c935e2ca0": {"name":"Wrapped stETH","symbol":"wstETH","decimals":18},
            "0xae7ab96520de3a18e5e111b5eaab095312d7fe84": {"name":"Lido Staked Ether","symbol":"stETH","decimals":18},
            "0x853d955acef822db058eb8505911ed77f175b99e": {"name":"Frax","symbol":"FRAX","decimals":18},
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
                        contract = item.get("contractAddress", "")
                        known = KNOWN_TOKENS.get(contract.lower(), {})
                        meta = known or self.get_token_metadata(chain, contract)
                        balances.append({
                            "contract": contract,
                            "balance_raw": balance,
                            "decimals": meta.get("decimals") or 18,
                            "name": meta.get("name") or "Unknown",
                            "symbol": meta.get("symbol") or "???",
                            "logo": meta.get("logo", ""),
                            "chain": chain,
                        })
            return balances[:30]
        except Exception as e:
            return []


    def _get_gas_single(self, chain: str) -> dict:
        """Get gas price for a single chain."""
        info = CHAINS.get(chain)
        if not info:
            return {"chain": chain, "error": "Unknown chain"}
        payload = {"jsonrpc": "2.0", "id": 1, "method": "eth_gasPrice", "params": []}
        try:
            resp = httpx.post(info["rpc"], json=payload, timeout=8.0)
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                return {"chain": chain, "chain_name": info["name"], "error": data["error"].get("message", "RPC error")}
            hex_price = data.get("result", "0x0")
            wei = int(hex_price, 16)
            gwei = wei / 1e9
            if gwei < 1: status = "LOW"
            elif gwei < 50: status = "MEDIUM"
            else: status = "HIGH"
            return {"chain": chain, "chain_name": info["name"], "chain_id": info["chain_id"], "wei": wei, "gwei": round(gwei, 4), "status": status, "explorer": info.get("explorer", "")}
        except Exception as e:
            return {"chain": chain, "chain_name": info["name"], "error": str(e)[:50]}

    def get_all_gas_parallel(self) -> list:
        """Get gas prices for ALL chains in parallel."""
        futures = {_executor.submit(self._get_gas_single, chain): chain for chain in CHAINS}
        results = []
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
        results.sort(key=lambda x: x.get("gwei", 999999))
        return results

    def _get_balance_single(self, chain: str, address: str) -> dict:
        """Get balance for a single chain."""
        info = CHAINS.get(chain)
        if not info:
            return {"chain": chain, "error": "Unknown chain"}
        payload = {"jsonrpc": "2.0", "id": 1, "method": "eth_getBalance", "params": [address, "latest"]}
        try:
            resp = httpx.post(info["rpc"], json=payload, timeout=8.0)
            resp.raise_for_status()
            data = resp.json()
            if "error" in data:
                return {"chain": chain, "chain_name": info["name"], "symbol": info["symbol"], "balance": 0, "error": data["error"].get("message","")}
            hex_balance = data.get("result", "0x0")
            wei = int(hex_balance, 16)
            balance = wei / (10 ** 18)
            return {"chain": chain, "chain_name": info["name"], "chain_id": info["chain_id"], "symbol": info["symbol"], "balance": balance, "balance_wei": wei}
        except Exception as e:
            return {"chain": chain, "chain_name": info["name"], "symbol": info["symbol"], "balance": 0, "error": str(e)[:50]}

    def get_all_balances_parallel(self, address: str) -> list:
        """Get balances across ALL chains in parallel."""
        futures = {_executor.submit(self._get_balance_single, chain, address): chain for chain in CHAINS}
        results = []
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())
        results.sort(key=lambda x: x.get("balance", 0), reverse=True)
        return results

    def get_chain_info(self) -> dict:
        return {k: {"chain_id": v["chain_id"], "symbol": v["symbol"], "name": v["name"]} for k, v in CHAINS.items()}
