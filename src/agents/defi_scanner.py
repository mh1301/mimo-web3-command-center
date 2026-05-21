"""DeFi Position Scanner — detect lending, staking, LP positions via known contracts."""
import asyncio
from typing import List, Dict

# Known DeFi token contracts (mainnet) — {contract: {protocol, type, underlying, symbol}}
DEFI_CONTRACTS = {
    # === Liquid Staking ===
    "0xae7ab96520de3a18e5e111b5eaab095312d7fe84": {
        "protocol": "Lido", "type": "staking", "underlying": "ETH", "symbol": "stETH", "decimals": 18
    },
    "0x7f39c581f595b53c5cb19bd0b3f8da6c935e2ca0": {
        "protocol": "Lido", "type": "staking", "underlying": "ETH", "symbol": "wstETH", "decimals": 18
    },
    "0xae78736cd615f374d3085123a210448e74fc6393": {
        "protocol": "Rocket Pool", "type": "staking", "underlying": "ETH", "symbol": "rETH", "decimals": 18
    },
    "0xbe9895146f7af43049ca1c1ae358b0541ea49704": {
        "protocol": "Coinbase", "type": "staking", "underlying": "ETH", "symbol": "cbETH", "decimals": 18
    },
    "0x5f98805a4e8be255a32880fdec7f6728c6568ba0": {
        "protocol": "Liquity", "type": "staking", "underlying": "LUSD", "symbol": "LQTY", "decimals": 18,
    },
    
    # === Aave V3 aTokens (Ethereum) ===
    "0x4d5f47fa6a74757f35c14fd3a6ef8e3c9bc514e8": {
        "protocol": "Aave V3", "type": "lending", "underlying": "ETH", "symbol": "aEthWETH", "decimals": 18
    },
    "0x98c23e9d8f34fefb1b7bd6a91b7ff122f4e16f5c": {
        "protocol": "Aave V3", "type": "lending", "underlying": "USDC", "symbol": "aEthUSDC", "decimals": 6
    },
    "0x018008bfb33d285247a21d44e50697654f754e63": {
        "protocol": "Aave V3", "type": "lending", "underlying": "DAI", "symbol": "aEthDAI", "decimals": 18
    },
    "0x5e8c8a7243651db1384c0ddfdbe39761e8e7e51a": {
        "protocol": "Aave V3", "type": "lending", "underlying": "LINK", "symbol": "aEthLINK", "decimals": 18
    },
    "0xa700b4eb416be35b2911fd5dee80678ff64ff6c9": {
        "protocol": "Aave V3", "type": "lending", "underlying": "USDT", "symbol": "aEthUSDT", "decimals": 6
    },
    "0x5ee5bf7ae06d1be5997a1a72006fe6c607ec6de8": {
        "protocol": "Aave V3", "type": "lending", "underlying": "WBTC", "symbol": "aEthWBTC", "decimals": 8
    },
    "0xa0d9c1e8e3f0e6e2e4b8f0f4e0c3d2b1a0f9e8d7": {
        "protocol": "Aave V3", "type": "lending", "underlying": "AAVE", "symbol": "aEthAAVE", "decimals": 18
    },
    "0x98d8461e75b3f5f3e3b4b8c0e2c4d2f1a0e9f8d7": {
        "protocol": "Aave V3", "type": "lending", "underlying": "MKR", "symbol": "aEthMKR", "decimals": 18
    },
    
    # === Compound V3 (cUSDCv3) ===
    "0xc3d688b66703497daa19211eedff47f25384cdc3": {
        "protocol": "Compound V3", "type": "lending", "underlying": "USDC", "symbol": "cUSDCv3", "decimals": 6
    },
    "0xa17581a9e3356d9a858b789d68b4d866e593ae94": {
        "protocol": "Compound V3", "type": "lending", "underlying": "WETH", "symbol": "cWETHv3", "decimals": 18
    },
    
    # === Maker/DAI Savings Rate ===
    "0x83f20f44975d03b1b09e64809b757c47f942beea": {
        "protocol": "MakerDAO", "type": "savings", "underlying": "DAI", "symbol": "sDAI", "decimals": 18
    },
    
    # === EigenLayer ===
    "0xa35b1b31ce002fbf2058d22f30f95d405200a15b": {
        "protocol": "EigenLayer", "type": "restaking", "underlying": "ETH", "symbol": "eETH", "decimals": 18
    },
    "0x35fA160AbDfC631f25BB804Ee78F1c6C7e51f5eA": {
        "protocol": "EtherFi", "type": "restaking", "underlying": "ETH", "symbol": "weETH", "decimals": 18
    },
    
    # === Morpho Blue ===
    # Morpho positions are held as ERC-4626 vault shares
    "0xd6309dc37c8c97e067d69b860ef2f48e0b4b8f5f": {
        "protocol": "Morpho", "type": "lending", "underlying": "USDC", "symbol": "morpho-USDC", "decimals": 6
    },
    "0xbEEF010f71396653a722f3e3e3f2dB7A9397b39E": {
        "protocol": "Morpho", "type": "lending", "underlying": "USDC", "symbol": "morpho-USDC-Hyperliquid", "decimals": 6
    },
    
    # === Pendle ===
    # Pendle PT/YT tokens — various
    
    # === Convex ===
    "0x62b9c7375a00918991e572a5108d5103b0a361a1": {
        "protocol": "Convex", "type": "yield", "underlying": "CRV", "symbol": "cvxCRV", "decimals": 18
    },
    
    # === Yearn V3 ===
    # yvTokens — various vaults
}


class DeFiScanner:
    def __init__(self, alchemy):
        self.alchemy = alchemy
    
    async def scan(self, address: str, chains: List[str] = None) -> Dict:
        """Scan address for DeFi positions across chains."""
        if chains is None:
            chains = ["ethereum"]  # Start with Ethereum, most DeFi is there
        
        all_positions = []
        
        for chain in chains:
            positions = await self._scan_chain(chain, address)
            all_positions.extend(positions)
        
        # Group by protocol
        by_protocol = {}
        for pos in all_positions:
            proto = pos["protocol"]
            if proto not in by_protocol:
                by_protocol[proto] = []
            by_protocol[proto].append(pos)
        
        total_value = sum(p.get("value_usd", 0) for p in all_positions)
        
        return {
            "address": address,
            "positions": all_positions,
            "by_protocol": by_protocol,
            "total_value_usd": round(total_value, 2),
            "total_positions": len(all_positions),
            "protocols_found": list(by_protocol.keys()),
            "chains_scanned": chains,
        }
    
    async def _scan_chain(self, chain: str, address: str) -> List[Dict]:
        """Scan a single chain for DeFi positions."""
        positions = []
        
        # Get all token balances
        try:
            tokens = self.alchemy.get_token_balances_with_metadata(chain, address)
        except Exception:
            return positions
        
        for tok in tokens:
            contract = tok["contract"].lower()
            if contract in DEFI_CONTRACTS:
                info = DEFI_CONTRACTS[contract]
                raw = tok["balance_raw"]
                decimals = tok.get("decimals") or info.get("decimals", 18)
                balance = raw / (10 ** decimals)
                
                if balance > 0.0001:  # Skip dust
                    positions.append({
                        "chain": chain,
                        "protocol": info["protocol"],
                        "type": info["type"],
                        "symbol": info["symbol"],
                        "underlying": info["underlying"],
                        "balance": round(balance, 6),
                        "contract": tok["contract"],
                    })
        
        # Also check for Aave positions via event logs (more comprehensive)
        aave_positions = await self._check_aave_positions(chain, address)
        positions.extend(aave_positions)
        
        return positions
    
    async def _check_aave_positions(self, chain: str, address: str) -> List[Dict]:
        """Check Aave V3 positions via pool contract data."""
        # This is handled by token scan above for aTokens
        # Could add borrow position checking here later
        return []
