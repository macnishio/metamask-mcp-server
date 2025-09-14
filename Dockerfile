FROM python:3.11-slim

# 作業ディレクトリの設定
WORKDIR /app

# システムの更新と必要なパッケージのインストール
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 依存関係のコピーとインストール
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# アプリケーションファイルのコピー
COPY production_metamask_server.py .
COPY production_client.html .

# ポートの公開
EXPOSE 8080

# 環境変数の設定
ENV HOST=0.0.0.0
ENV PORT=8080

# ヘルスチェック
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8080/api/health || exit 1

# アプリケーションの実行
CMD ["python", "production_metamask_server.py"]
