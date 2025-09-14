#!/bin/bash

# EC2デプロイメントスクリプト
# MetaMask MCPサーバーをEC2にデプロイ

set -e

echo "🚀 MetaMask MCPサーバーのデプロイを開始します..."

# 環境変数の設定
export HOST="0.0.0.0"
export PORT="8080"

# システムの更新
echo "📦 システムを更新中..."
sudo apt update
sudo apt upgrade -y

# Python3とpipのインストール
echo "🐍 Python3とpipをインストール中..."
sudo apt install -y python3 python3-pip python3-venv

# プロジェクトディレクトリの作成
echo "📁 プロジェクトディレクトリを作成中..."
sudo mkdir -p /opt/metamask-mcp
sudo chown $USER:$USER /opt/metamask-mcp

# ファイルのコピー
echo "📋 ファイルをコピー中..."
cp production_metamask_server.py /opt/metamask-mcp/
cp production_client.html /opt/metamask-mcp/
cp requirements.txt /opt/metamask-mcp/

# 仮想環境の作成
echo "🔧 仮想環境を作成中..."
cd /opt/metamask-mcp
python3 -m venv venv
source venv/bin/activate

# 依存関係のインストール
echo "📦 依存関係をインストール中..."
pip install -r requirements.txt

# systemdサービスの作成
echo "⚙️ systemdサービスを作成中..."
sudo tee /etc/systemd/system/metamask-mcp.service > /dev/null <<EOF
[Unit]
Description=MetaMask MCP Server
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=/opt/metamask-mcp
Environment=HOST=0.0.0.0
Environment=PORT=8080
ExecStart=/opt/metamask-mcp/venv/bin/python production_metamask_server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# サービスの有効化と開始
echo "🔄 サービスを開始中..."
sudo systemctl daemon-reload
sudo systemctl enable metamask-mcp
sudo systemctl start metamask-mcp

# ファイアウォールの設定
echo "🔥 ファイアウォールを設定中..."
sudo ufw allow 8080/tcp
sudo ufw allow 22/tcp
sudo ufw --force enable

# サービスの状態確認
echo "✅ サービスの状態を確認中..."
sudo systemctl status metamask-mcp --no-pager

echo "🎉 デプロイが完了しました！"
echo "📡 サーバーURL: http://$(curl -s ifconfig.me):8080"
echo "🌐 クライアントURL: http://$(curl -s ifconfig.me):8080/production_client.html"
echo "📊 ログ確認: sudo journalctl -u metamask-mcp -f"
