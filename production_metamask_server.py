#!/usr/bin/env python3
"""
本番用MetaMask MCPサーバー
EC2で稼働し、実際のMetaMaskと連携する
"""

import asyncio
import json
import logging
import os
import ssl
from datetime import datetime
from typing import Dict, List, Optional, Any
from urllib.parse import urlparse, parse_qs

import aiohttp
from aiohttp import web, WSMsgType
from aiohttp.web import Request, Response, WebSocketResponse
from aiohttp_cors import setup as cors_setup, ResourceOptions

# ログ設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('metamask_server.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MetaMaskMCPServer:
    def __init__(self):
        self.app = web.Application()
        self.setup_cors()
        self.setup_routes()
        self.websocket_clients = set()
        self.connected_accounts = {}
        self.transaction_history = []
        
        # 設定
        self.config = {
            'rpc_urls': {
                'mainnet': 'https://ethereum-rpc.publicnode.com',
                'holesky': 'https://ethereum-holesky-rpc.publicnode.com',
                'sepolia': 'https://ethereum-sepolia-rpc.publicnode.com'
            },
            'max_connections': 100,
            'rate_limit_per_minute': 60
        }
        
        # レート制限
        self.rate_limiter = {}
        
    def setup_cors(self):
        """CORS設定"""
        cors = cors_setup(self.app, defaults={
            "*": ResourceOptions(
                allow_credentials=True,
                expose_headers="*",
                allow_headers="*",
                allow_methods="*"
            )
        })
        
        # 全てのルートにCORSを適用
        for route in list(self.app.router.routes()):
            cors.add(route)
    
    def setup_routes(self):
        """ルート設定"""
        # API エンドポイント
        self.app.router.add_get('/api/status', self.get_status)
        self.app.router.add_get('/api/health', self.health_check)
        self.app.router.add_post('/api/connect', self.connect_metamask)
        self.app.router.add_get('/api/accounts', self.get_accounts)
        self.app.router.add_get('/api/balance', self.get_balance)
        self.app.router.add_get('/api/network', self.get_network_info)
        self.app.router.add_post('/api/switch_network', self.switch_network)
        self.app.router.add_post('/api/send_transaction', self.send_transaction)
        self.app.router.add_post('/api/sign_message', self.sign_message)
        self.app.router.add_get('/api/transaction_history', self.get_transaction_history)
        
        # WebSocket エンドポイント
        self.app.router.add_get('/ws', self.websocket_handler)
        
        # 静的ファイル
        self.app.router.add_static('/', path='.', name='static')
    
    async def get_status(self, request: Request) -> Response:
        """サーバー状態を取得"""
        try:
            status = {
                "status": "running",
                "server": "Production MetaMask MCP Server",
                "version": "2.0.0",
                "timestamp": datetime.now().isoformat(),
                "connected_clients": len(self.websocket_clients),
                "active_accounts": len(self.connected_accounts)
            }
            return web.json_response(status)
        except Exception as e:
            logger.error(f"Status check failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def health_check(self, request: Request) -> Response:
        """ヘルスチェック"""
        return web.json_response({"status": "healthy"})
    
    async def connect_metamask(self, request: Request) -> Response:
        """MetaMask接続（クライアント側で実行）"""
        try:
            data = await request.json()
            client_id = data.get('client_id', 'unknown')
            
            # クライアント情報を記録
            self.connected_accounts[client_id] = {
                'connected_at': datetime.now().isoformat(),
                'last_activity': datetime.now().isoformat()
            }
            
            # WebSocketクライアントに通知
            await self.broadcast_to_websockets({
                'type': 'metamask_connection',
                'client_id': client_id,
                'status': 'connected',
                'timestamp': datetime.now().isoformat()
            })
            
            response = {
                "status": "connected",
                "message": "MetaMask connection initiated. Please connect from your browser.",
                "client_id": client_id,
                "websocket_url": f"ws://{request.host}/ws"
            }
            
            return web.json_response(response)
            
        except Exception as e:
            logger.error(f"MetaMask connection failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def get_accounts(self, request: Request) -> Response:
        """接続されたアカウント一覧を取得"""
        try:
            client_id = request.query.get('client_id', 'unknown')
            
            if client_id in self.connected_accounts:
                # 実際のアカウント情報はクライアント側から送信される
                accounts = self.connected_accounts[client_id].get('accounts', [])
            else:
                accounts = []
            
            response = {
                "accounts": accounts,
                "count": len(accounts),
                "client_id": client_id
            }
            
            return web.json_response(response)
            
        except Exception as e:
            logger.error(f"Get accounts failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def get_balance(self, request: Request) -> Response:
        """残高を取得"""
        try:
            address = request.query.get('address')
            network = request.query.get('network', 'holesky')
            
            if not address:
                return web.json_response({"error": "Address is required"}, status=400)
            
            # RPC URLを取得
            rpc_url = self.config['rpc_urls'].get(network)
            if not rpc_url:
                return web.json_response({"error": "Invalid network"}, status=400)
            
            # 残高を取得
            balance = await self.get_balance_from_rpc(rpc_url, address)
            
            response = {
                "address": address,
                "balance_wei": str(balance),
                "balance_eth": self.wei_to_eth(balance),
                "network": network
            }
            
            return web.json_response(response)
            
        except Exception as e:
            logger.error(f"Get balance failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def get_network_info(self, request: Request) -> Response:
        """ネットワーク情報を取得"""
        try:
            network = request.query.get('network', 'holesky')
            rpc_url = self.config['rpc_urls'].get(network)
            
            if not rpc_url:
                return web.json_response({"error": "Invalid network"}, status=400)
            
            # ネットワーク情報を取得
            network_info = await self.get_network_info_from_rpc(rpc_url)
            
            response = {
                "network": network,
                "chain_id": network_info.get('chainId'),
                "name": network_info.get('name'),
                "rpc_url": rpc_url
            }
            
            return web.json_response(response)
            
        except Exception as e:
            logger.error(f"Get network info failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def switch_network(self, request: Request) -> Response:
        """ネットワークを切り替え"""
        try:
            data = await request.json()
            chain_id = data.get('chain_id')
            client_id = data.get('client_id', 'unknown')
            
            if not chain_id:
                return web.json_response({"error": "Chain ID is required"}, status=400)
            
            # ネットワーク名を取得
            network_names = {
                '0x1': 'Ethereum Mainnet',
                '0x4268': 'Holesky Testnet',
                '0xaa36a7': 'Sepolia Testnet'
            }
            
            network_name = network_names.get(chain_id, f'Unknown Network ({chain_id})')
            
            # WebSocketクライアントに通知
            await self.broadcast_to_websockets({
                'type': 'network_switch',
                'client_id': client_id,
                'chain_id': chain_id,
                'network_name': network_name,
                'timestamp': datetime.now().isoformat()
            })
            
            response = {
                "chain_id": chain_id,
                "network_name": network_name,
                "status": "switching",
                "message": f"Switching to {network_name}. Please approve in MetaMask."
            }
            
            return web.json_response(response)
            
        except Exception as e:
            logger.error(f"Switch network failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def send_transaction(self, request: Request) -> Response:
        """トランザクションを送信"""
        try:
            data = await request.json()
            client_id = data.get('client_id', 'unknown')
            
            # トランザクション情報を記録
            transaction = {
                'id': len(self.transaction_history) + 1,
                'client_id': client_id,
                'from': data.get('from'),
                'to': data.get('to'),
                'value': data.get('value'),
                'gas_limit': data.get('gas_limit', '21000'),
                'status': 'pending',
                'created_at': datetime.now().isoformat()
            }
            
            self.transaction_history.append(transaction)
            
            # WebSocketクライアントに通知
            await self.broadcast_to_websockets({
                'type': 'transaction_created',
                'transaction': transaction,
                'timestamp': datetime.now().isoformat()
            })
            
            response = {
                "transaction_id": transaction['id'],
                "status": "pending",
                "message": "Transaction created. Please approve in MetaMask.",
                "transaction": transaction
            }
            
            return web.json_response(response)
            
        except Exception as e:
            logger.error(f"Send transaction failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def sign_message(self, request: Request) -> Response:
        """メッセージに署名"""
        try:
            data = await request.json()
            message = data.get('message')
            client_id = data.get('client_id', 'unknown')
            
            if not message:
                return web.json_response({"error": "Message is required"}, status=400)
            
            # WebSocketクライアントに通知
            await self.broadcast_to_websockets({
                'type': 'sign_message',
                'client_id': client_id,
                'message': message,
                'timestamp': datetime.now().isoformat()
            })
            
            response = {
                "message": message,
                "status": "pending",
                "message_text": "Please sign the message in MetaMask."
            }
            
            return web.json_response(response)
            
        except Exception as e:
            logger.error(f"Sign message failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def get_transaction_history(self, request: Request) -> Response:
        """トランザクション履歴を取得"""
        try:
            client_id = request.query.get('client_id', 'unknown')
            limit = int(request.query.get('limit', 50))
            
            # クライアントのトランザクション履歴を取得
            client_transactions = [
                tx for tx in self.transaction_history 
                if tx.get('client_id') == client_id
            ]
            
            # 最新のトランザクションを返す
            recent_transactions = client_transactions[-limit:]
            
            response = {
                "transactions": recent_transactions,
                "count": len(recent_transactions),
                "client_id": client_id
            }
            
            return web.json_response(response)
            
        except Exception as e:
            logger.error(f"Get transaction history failed: {e}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def websocket_handler(self, request: Request) -> WebSocketResponse:
        """WebSocket接続を処理"""
        ws = WebSocketResponse()
        await ws.prepare(request)
        
        self.websocket_clients.add(ws)
        logger.info(f"WebSocket client connected. Total clients: {len(self.websocket_clients)}")
        
        try:
            async for msg in ws:
                if msg.type == WSMsgType.TEXT:
                    try:
                        data = json.loads(msg.data)
                        await self.handle_websocket_message(ws, data)
                    except json.JSONDecodeError:
                        await ws.send_str(json.dumps({"error": "Invalid JSON"}))
                elif msg.type == WSMsgType.ERROR:
                    logger.error(f"WebSocket error: {ws.exception()}")
        finally:
            self.websocket_clients.discard(ws)
            logger.info(f"WebSocket client disconnected. Total clients: {len(self.websocket_clients)}")
        
        return ws
    
    async def handle_websocket_message(self, ws: WebSocketResponse, data: Dict[str, Any]):
        """WebSocketメッセージを処理"""
        message_type = data.get('type')
        
        if message_type == 'metamask_data':
            # MetaMaskからのデータを受信
            client_id = data.get('client_id')
            accounts = data.get('accounts', [])
            network = data.get('network', {})
            
            if client_id in self.connected_accounts:
                self.connected_accounts[client_id].update({
                    'accounts': accounts,
                    'network': network,
                    'last_activity': datetime.now().isoformat()
                })
            
            # 他のクライアントに通知
            await self.broadcast_to_websockets({
                'type': 'metamask_data_updated',
                'client_id': client_id,
                'accounts': accounts,
                'network': network,
                'timestamp': datetime.now().isoformat()
            })
        
        elif message_type == 'transaction_result':
            # トランザクション結果を受信
            transaction_id = data.get('transaction_id')
            status = data.get('status')
            tx_hash = data.get('tx_hash')
            
            # トランザクション履歴を更新
            for tx in self.transaction_history:
                if tx['id'] == transaction_id:
                    tx.update({
                        'status': status,
                        'tx_hash': tx_hash,
                        'completed_at': datetime.now().isoformat()
                    })
                    break
            
            # 全クライアントに通知
            await self.broadcast_to_websockets({
                'type': 'transaction_result',
                'transaction_id': transaction_id,
                'status': status,
                'tx_hash': tx_hash,
                'timestamp': datetime.now().isoformat()
            })
    
    async def broadcast_to_websockets(self, message: Dict[str, Any]):
        """WebSocketクライアントにメッセージを送信"""
        if self.websocket_clients:
            message_str = json.dumps(message)
            disconnected_clients = set()
            
            for ws in self.websocket_clients:
                try:
                    await ws.send_str(message_str)
                except ConnectionResetError:
                    disconnected_clients.add(ws)
            
            # 切断されたクライアントを削除
            self.websocket_clients -= disconnected_clients
    
    async def get_balance_from_rpc(self, rpc_url: str, address: str) -> int:
        """RPCから残高を取得"""
        payload = {
            "jsonrpc": "2.0",
            "method": "eth_getBalance",
            "params": [address, "latest"],
            "id": 1
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(rpc_url, json=payload) as response:
                data = await response.json()
                return int(data['result'], 16)
    
    async def get_network_info_from_rpc(self, rpc_url: str) -> Dict[str, Any]:
        """RPCからネットワーク情報を取得"""
        payload = {
            "jsonrpc": "2.0",
            "method": "eth_chainId",
            "params": [],
            "id": 1
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(rpc_url, json=payload) as response:
                data = await response.json()
                chain_id = data['result']
                
                network_names = {
                    '0x1': 'Ethereum Mainnet',
                    '0x4268': 'Holesky Testnet',
                    '0xaa36a7': 'Sepolia Testnet'
                }
                
                return {
                    'chainId': chain_id,
                    'name': network_names.get(chain_id, f'Unknown Network ({chain_id})')
                }
    
    def wei_to_eth(self, wei: int) -> str:
        """WeiをETHに変換"""
        return str(wei / 10**18)
    
    def check_rate_limit(self, client_id: str) -> bool:
        """レート制限をチェック"""
        now = datetime.now()
        minute_ago = now.timestamp() - 60
        
        if client_id not in self.rate_limiter:
            self.rate_limiter[client_id] = []
        
        # 1分前より古いリクエストを削除
        self.rate_limiter[client_id] = [
            timestamp for timestamp in self.rate_limiter[client_id]
            if timestamp > minute_ago
        ]
        
        # レート制限をチェック
        if len(self.rate_limiter[client_id]) >= self.config['rate_limit_per_minute']:
            return False
        
        # リクエストを記録
        self.rate_limiter[client_id].append(now.timestamp())
        return True

async def main():
    """メイン関数"""
    server = MetaMaskMCPServer()
    
    # サーバー設定
    host = os.getenv('HOST', '0.0.0.0')
    port = int(os.getenv('PORT', 8080))
    
    logger.info(f"Starting MetaMask MCP Server on {host}:{port}")
    
    # サーバーを起動
    runner = web.AppRunner(server.app)
    await runner.setup()
    
    site = web.TCPSite(runner, host, port)
    await site.start()
    
    logger.info(f"Server started successfully on http://{host}:{port}")
    logger.info(f"WebSocket endpoint: ws://{host}:{port}/ws")
    
    # サーバーを継続実行
    try:
        await asyncio.Future()  # 永久に実行
    except KeyboardInterrupt:
        logger.info("Shutting down server...")
    finally:
        await runner.cleanup()

if __name__ == '__main__':
    asyncio.run(main())
