#!/usr/bin/env python3
"""
MetaMask MCP Server
MetaMask連携機能をMCPサーバーとして提供
"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import (
    Resource, Tool, TextContent, ImageContent, EmbeddedResource,
    CallToolRequest, CallToolResult, ListResourcesRequest, ListResourcesResult,
    ListToolsRequest, ListToolsResult, ReadResourceRequest, ReadResourceResult
)

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MetaMaskMCPServer:
    def __init__(self):
        self.server = Server("metamask-mcp")
        self.web3 = None
        self.accounts = []
        self.connected = False
        self.current_network = None
        
        # MCPサーバーの設定
        self.setup_server()
    
    def setup_server(self):
        """MCPサーバーの設定"""
        
        @self.server.list_tools()
        async def handle_list_tools() -> ListToolsResult:
            """利用可能なツール一覧を返す"""
            return ListToolsResult(
                tools=[
                    Tool(
                        name="connect_metamask",
                        description="MetaMaskに接続し、アカウント情報を取得",
                        inputSchema={
                            "type": "object",
                            "properties": {},
                            "required": []
                        }
                    ),
                    Tool(
                        name="get_accounts",
                        description="接続されたアカウント一覧を取得",
                        inputSchema={
                            "type": "object",
                            "properties": {},
                            "required": []
                        }
                    ),
                    Tool(
                        name="get_balance",
                        description="指定されたアドレスのETH残高を取得",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "address": {
                                    "type": "string",
                                    "description": "残高を取得するアドレス"
                                }
                            },
                            "required": ["address"]
                        }
                    ),
                    Tool(
                        name="get_network_info",
                        description="現在のネットワーク情報を取得",
                        inputSchema={
                            "type": "object",
                            "properties": {},
                            "required": []
                        }
                    ),
                    Tool(
                        name="send_transaction",
                        description="ETHを送金するトランザクションを作成",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "to": {
                                    "type": "string",
                                    "description": "送金先アドレス"
                                },
                                "value": {
                                    "type": "string",
                                    "description": "送金額（ETH単位）"
                                },
                                "gas_limit": {
                                    "type": "string",
                                    "description": "ガス制限（オプション）",
                                    "default": "21000"
                                }
                            },
                            "required": ["to", "value"]
                        }
                    ),
                    Tool(
                        name="sign_message",
                        description="メッセージに署名",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "message": {
                                    "type": "string",
                                    "description": "署名するメッセージ"
                                }
                            },
                            "required": ["message"]
                        }
                    ),
                    Tool(
                        name="switch_network",
                        description="ネットワークを切り替え",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "chain_id": {
                                    "type": "string",
                                    "description": "チェーンID（例: 0x4268 for Holesky）"
                                }
                            },
                            "required": ["chain_id"]
                        }
                    ),
                    Tool(
                        name="get_transaction_history",
                        description="指定されたアドレスのトランザクション履歴を取得",
                        inputSchema={
                            "type": "object",
                            "properties": {
                                "address": {
                                    "type": "string",
                                    "description": "履歴を取得するアドレス"
                                },
                                "limit": {
                                    "type": "integer",
                                    "description": "取得件数（デフォルト: 10）",
                                    "default": 10
                                }
                            },
                            "required": ["address"]
                        }
                    )
                ]
            )
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> CallToolResult:
            """ツール呼び出しを処理"""
            try:
                if name == "connect_metamask":
                    return await self.connect_metamask()
                elif name == "get_accounts":
                    return await self.get_accounts()
                elif name == "get_balance":
                    return await self.get_balance(arguments.get("address"))
                elif name == "get_network_info":
                    return await self.get_network_info()
                elif name == "send_transaction":
                    return await self.send_transaction(
                        arguments.get("to"),
                        arguments.get("value"),
                        arguments.get("gas_limit", "21000")
                    )
                elif name == "sign_message":
                    return await self.sign_message(arguments.get("message"))
                elif name == "switch_network":
                    return await self.switch_network(arguments.get("chain_id"))
                elif name == "get_transaction_history":
                    return await self.get_transaction_history(
                        arguments.get("address"),
                        arguments.get("limit", 10)
                    )
                else:
                    return CallToolResult(
                        content=[TextContent(type="text", text=f"Unknown tool: {name}")]
                    )
            except Exception as e:
                logger.error(f"Error executing tool {name}: {e}")
                return CallToolResult(
                    content=[TextContent(type="text", text=f"Error: {str(e)}")]
                )
    
    async def connect_metamask(self) -> CallToolResult:
        """MetaMaskに接続"""
        try:
            # 実際の実装では、ブラウザとの通信が必要
            # ここではデモ用のレスポンスを返す
            self.connected = True
            self.accounts = ["0xa6a6e76b399eb8f5e38a4c50215c221b69e3bc77"]
            
            result = {
                "status": "connected",
                "accounts": self.accounts,
                "network": "Holesky Testnet",
                "chain_id": "0x4268"
            }
            
            return CallToolResult(
                content=[TextContent(type="text", text=json.dumps(result, indent=2))]
            )
        except Exception as e:
            return CallToolResult(
                content=[TextContent(type="text", text=f"Connection failed: {str(e)}")]
            )
    
    async def get_accounts(self) -> CallToolResult:
        """接続されたアカウント一覧を取得"""
        if not self.connected:
            return CallToolResult(
                content=[TextContent(type="text", text="Not connected to MetaMask")]
            )
        
        result = {
            "accounts": self.accounts,
            "count": len(self.accounts)
        }
        
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, indent=2))]
        )
    
    async def get_balance(self, address: str) -> CallToolResult:
        """指定されたアドレスのETH残高を取得"""
        if not self.connected:
            return CallToolResult(
                content=[TextContent(type="text", text="Not connected to MetaMask")]
            )
        
        # デモ用の残高（実際の実装ではWeb3.jsで取得）
        balance = "0.098957999999853"
        
        result = {
            "address": address,
            "balance_eth": balance,
            "balance_wei": str(int(float(balance) * 10**18))
        }
        
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, indent=2))]
        )
    
    async def get_network_info(self) -> CallToolResult:
        """現在のネットワーク情報を取得"""
        if not self.connected:
            return CallToolResult(
                content=[TextContent(type="text", text="Not connected to MetaMask")]
            )
        
        result = {
            "network": "Holesky Testnet",
            "chain_id": "0x4268",
            "rpc_url": "https://ethereum-holesky-rpc.publicnode.com",
            "block_explorer": "https://holesky.etherscan.io/"
        }
        
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, indent=2))]
        )
    
    async def send_transaction(self, to: str, value: str, gas_limit: str) -> CallToolResult:
        """ETHを送金するトランザクションを作成"""
        if not self.connected:
            return CallToolResult(
                content=[TextContent(type="text", text="Not connected to MetaMask")]
            )
        
        # デモ用のトランザクション情報
        result = {
            "transaction": {
                "from": self.accounts[0] if self.accounts else "unknown",
                "to": to,
                "value_eth": value,
                "value_wei": str(int(float(value) * 10**18)),
                "gas_limit": gas_limit,
                "status": "pending_approval"
            },
            "message": "Transaction created. Please approve in MetaMask."
        }
        
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, indent=2))]
        )
    
    async def sign_message(self, message: str) -> CallToolResult:
        """メッセージに署名"""
        if not self.connected:
            return CallToolResult(
                content=[TextContent(type="text", text="Not connected to MetaMask")]
            )
        
        result = {
            "message": message,
            "signer": self.accounts[0] if self.accounts else "unknown",
            "status": "pending_signature",
            "message": "Please sign the message in MetaMask."
        }
        
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, indent=2))]
        )
    
    async def switch_network(self, chain_id: str) -> CallToolResult:
        """ネットワークを切り替え"""
        network_names = {
            "0x1": "Ethereum Mainnet",
            "0x4268": "Holesky Testnet",
            "0xaa36a7": "Sepolia Testnet"
        }
        
        network_name = network_names.get(chain_id, f"Unknown Network ({chain_id})")
        
        result = {
            "chain_id": chain_id,
            "network_name": network_name,
            "status": "switching",
            "message": f"Switching to {network_name}. Please approve in MetaMask."
        }
        
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, indent=2))]
        )
    
    async def get_transaction_history(self, address: str, limit: int) -> CallToolResult:
        """指定されたアドレスのトランザクション履歴を取得"""
        # デモ用の履歴データ
        history = [
            {
                "hash": "0x1234567890abcdef...",
                "from": address,
                "to": "0x7947325cc67d82ff08149d5624b1f303d944d64f",
                "value": "0.001",
                "timestamp": "2025-09-14T17:18:28Z",
                "status": "confirmed"
            }
        ]
        
        result = {
            "address": address,
            "transactions": history[:limit],
            "count": len(history[:limit])
        }
        
        return CallToolResult(
            content=[TextContent(type="text", text=json.dumps(result, indent=2))]
        )
    
    async def run(self):
        """MCPサーバーを実行"""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="metamask-mcp",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=None,
                        experimental_capabilities={}
                    )
                )
            )

async def main():
    """メイン関数"""
    server = MetaMaskMCPServer()
    await server.run()

if __name__ == "__main__":
    asyncio.run(main())
