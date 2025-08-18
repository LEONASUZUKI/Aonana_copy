# ブルーロック PWC ガチャ分析アプリ

## 概要
運営の新規ガチャ開発時に、予定している排出率や使用ジェム数を入力すると、過去の類似ガチャのデータが表示されるアプリです。

## 技術スタック
- **Google Cloud Platform**
  - Project ID: `rudel-da-training`
  - Location: `us-central1` (アイオワ)
- **Vertex AI (Gemini)**
  - モデル: `gemini-1.5-pro`
  - リージョン: `us-central1`
- **BigQuery**
  - データセット: `bluelock_pwc_data`
  - テーブル: `gacha_history`
  - ロケーション: `us-central1`

## 開発環境
- ブランチ: `dis_aoi_setup`
- Python 3.8+
- Flask (Webフレームワーク)

## セットアップ

### 1. 環境変数の設定
```bash
cp env.example .env
```

`.env`ファイルを編集して以下を設定：
```
GOOGLE_CLOUD_PROJECT_ID=rudel-da-training
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account-key.json
VERTEX_AI_MODEL=gemini-1.5-pro
VERTEX_AI_LOCATION=us-central1
```

### 2. 依存関係のインストール
```bash
pip install -r requirements.txt
```

### 3. Google Cloud認証
```bash
# Google Cloudにログイン
gcloud auth login

# プロジェクトを設定
gcloud config set project rudel-da-training

# アプリケーションデフォルト認証
gcloud auth application-default login

# Vertex AI APIを有効化
gcloud services enable aiplatform.googleapis.com
```

### 4. 接続テスト
```bash
python tests/test_connections.py
```

## プロジェクト構造
```
├── app/                    # アプリケーションコード
│   ├── bigquery_client.py  # BigQueryクライアント
│   └── gemini_client.py    # Vertex AI Geminiクライアント
├── config/                 # 設定ファイル
│   └── gcp_config.py      # GCP設定
├── tests/                  # テストファイル
├── static/                 # 静的ファイル
├── templates/              # HTMLテンプレート
└── requirements.txt        # 依存関係
```

## 接続方式
- **BigQuery**: Google Cloudプロジェクト経由でデータに直接アクセス
- **Vertex AI (Gemini)**: Google Cloudプロジェクト経由でVertex AI APIを使用 