# MetaMask MCP Server

MetaMask連携機能をMCP（Model Context Protocol）サーバーとして提供し、他のアプリケーションからも利用できるようにするプロジェクトです。

## 🚀 機能

### 提供されるMCP関数

1. **connect_metamask** - MetaMaskに接続し、アカウント情報を取得
2. **get_accounts** - 接続されたアカウント一覧を取得
3. **get_balance** - 指定されたアドレスのETH残高を取得
4. **get_network_info** - 現在のネットワーク情報を取得
5. **send_transaction** - ETHを送金するトランザクションを作成
6. **sign_message** - メッセージに署名
7. **switch_network** - ネットワークを切り替え
8. **get_transaction_history** - トランザクション履歴を取得

## 📁 ファイル構成

```
metamask-mcp-server/
├── metamask_mcp_server.py      # MCPサーバーの実装
├── mcp_client_demo.html        # MCPクライアントのデモ
├── mcp_config.json            # MCPサーバーの設定
├── production_metamask_server.py  # 本番用サーバー
├── production_client.html         # 本番用クライアント
├── simple_metamask_server.py     # 簡易版サーバー
├── simple_client_demo.html       # 簡易版クライアント
├── requirements.txt              # Python依存関係
├── deploy.sh                     # EC2デプロイスクリプト
├── Dockerfile                    # Docker設定
├── docker-compose.yml            # Docker Compose設定
├── nginx.conf                    # Nginx設定
└── MCP_README.md                # このファイル
```

## 🛠️ セットアップ

### 1. 依存関係のインストール

```bash
pip install mcp
```

### 2. MCPサーバーの起動

```bash
python3 metamask_mcp_server.py
```

### 3. デモの実行

```bash
# HTTPサーバーを起動
python3 -m http.server 8080

# ブラウザでアクセス
# http://localhost:8080/mcp_client_demo.html
```

## 🔧 使用方法

### MCP関数の呼び出し例

```python
# connect_metamask
{
  "name": "connect_metamask",
  "arguments": {}
}

# get_balance
{
  "name": "get_balance",
  "arguments": {
    "address": "0xa6a6e76b399eb8f5e38a4c50215c221b69e3bc77"
  }
}

# send_transaction
{
  "name": "send_transaction",
  "arguments": {
    "to": "0x7947325cc67d82ff08149d5624b1f303d944d64f",
    "value": "0.001",
    "gas_limit": "21000"
  }
}
```

## 🌐 ネットワーク対応

- **Ethereum Mainnet** (0x1)
- **Holesky Testnet** (0x4268)
- **Sepolia Testnet** (0xaa36a7)

## 📊 レスポンス形式

すべてのMCP関数は以下の形式でレスポンスを返します：

```json
{
  "content": [
    {
      "type": "text",
      "text": "{\n  \"status\": \"success\",\n  \"data\": {...}\n}"
    }
  ]
}
```

## 🔒 セキュリティ

- レート制限
- CORS設定
- 入力検証
- ログ記録

## 🚀 デプロイ

### EC2でのデプロイ

```bash
chmod +x deploy.sh
./deploy.sh
```

### Dockerでのデプロイ

```bash
docker-compose up -d
```

## 📝 ログ

サーバーのログは以下の場所に出力されます：

- **本番環境**: `/var/log/metamask-mcp/`
- **Docker**: `./logs/`

## 🤝 貢献

プルリクエストやイシューの報告を歓迎します！

## 📄 ライセンス

MIT License

## 🙏 謝辞

このプロジェクトは、MetaMask連携とMCPサーバー開発の学習を通じて作成されました。
