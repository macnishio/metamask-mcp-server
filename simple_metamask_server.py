#!/usr/bin/env python3
"""
Simple MetaMask Server
MCPを使わない簡易版のMetaMask連携サーバー
"""

import json
import asyncio
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading
import time

class MetaMaskHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        """GETリクエストを処理"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/api/status':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                "status": "running",
                "server": "Simple MetaMask Server",
                "version": "1.0.0"
            }
            self.wfile.write(json.dumps(response).encode())
            
        elif parsed_path.path == '/api/connect':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                "status": "connected",
                "accounts": ["0xa6a6e76b399eb8f5e38a4c50215c221b69e3bc77"],
                "network": "Holesky Testnet",
                "chain_id": "0x4268"
            }
            self.wfile.write(json.dumps(response).encode())
            
        elif parsed_path.path == '/api/accounts':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                "accounts": ["0xa6a6e76b399eb8f5e38a4c50215c221b69e3bc77"],
                "count": 1
            }
            self.wfile.write(json.dumps(response).encode())
            
        elif parsed_path.path == '/api/balance':
            query_params = parse_qs(parsed_path.query)
            address = query_params.get('address', ['0xa6a6e76b399eb8f5e38a4c50215c221b69e3bc77'])[0]
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                "address": address,
                "balance_eth": "0.098957999999853",
                "balance_wei": "98957999999853000"
            }
            self.wfile.write(json.dumps(response).encode())
            
        elif parsed_path.path == '/api/network':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                "network": "Holesky Testnet",
                "chain_id": "0x4268",
                "rpc_url": "https://ethereum-holesky-rpc.publicnode.com",
                "block_explorer": "https://holesky.etherscan.io/"
            }
            self.wfile.write(json.dumps(response).encode())
            
        else:
            self.send_response(404)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {"error": "Not found"}
            self.wfile.write(json.dumps(response).encode())
    
    def do_POST(self):
        """POSTリクエストを処理"""
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length)
        
        try:
            data = json.loads(post_data.decode('utf-8'))
        except:
            data = {}
        
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/api/send_transaction':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                "transaction": {
                    "from": "0xa6a6e76b399eb8f5e38a4c50215c221b69e3bc77",
                    "to": data.get('to', ''),
                    "value_eth": data.get('value', '0'),
                    "value_wei": str(int(float(data.get('value', 0)) * 1e18)),
                    "gas_limit": data.get('gas_limit', '21000'),
                    "status": "pending_approval"
                },
                "message": "Transaction created. Please approve in MetaMask."
            }
            self.wfile.write(json.dumps(response).encode())
            
        elif parsed_path.path == '/api/sign_message':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {
                "message": data.get('message', ''),
                "signer": "0xa6a6e76b399eb8f5e38a4c50215c221b69e3bc77",
                "status": "pending_signature",
                "message": "Please sign the message in MetaMask."
            }
            self.wfile.write(json.dumps(response).encode())
            
        elif parsed_path.path == '/api/switch_network':
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            chain_id = data.get('chain_id', '0x4268')
            network_names = {
                '0x1': 'Ethereum Mainnet',
                '0x4268': 'Holesky Testnet',
                '0xaa36a7': 'Sepolia Testnet'
            }
            network_name = network_names.get(chain_id, f'Unknown Network ({chain_id})')
            
            response = {
                "chain_id": chain_id,
                "network_name": network_name,
                "status": "switching",
                "message": f"Switching to {network_name}. Please approve in MetaMask."
            }
            self.wfile.write(json.dumps(response).encode())
            
        else:
            self.send_response(404)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            
            response = {"error": "Not found"}
            self.wfile.write(json.dumps(response).encode())
    
    def do_OPTIONS(self):
        """CORSプリフライトリクエストを処理"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

def run_server(port=9000):
    """サーバーを起動"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, MetaMaskHandler)
    print(f"Simple MetaMask Server running on port {port}")
    print(f"API endpoints:")
    print(f"  GET  /api/status")
    print(f"  GET  /api/connect")
    print(f"  GET  /api/accounts")
    print(f"  GET  /api/balance?address=0x...")
    print(f"  GET  /api/network")
    print(f"  POST /api/send_transaction")
    print(f"  POST /api/sign_message")
    print(f"  POST /api/switch_network")
    print(f"\nAccess the server at: http://localhost:{port}")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        httpd.shutdown()

if __name__ == "__main__":
    import sys
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9000
    run_server(port)
