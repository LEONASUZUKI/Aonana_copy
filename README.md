# ブルーロック PWC ガチャ分析アプリ

## 概要
ブルーロック PWC ゲームの運営業務効率化を目的としたデータ分析アプリです。運営が新規ガチャを開発する際に、計画中のガチャ情報を入力すると、過去の類似ガチャデータを表示し、データに基づいた意思決定をサポートします。

## 主な機能

### 📝 **インプット機能**
運営者が以下の情報を入力：
- **ピックアップガチャ**: あり / なし / 未定
- **新キャラ含有**: 新キャラクターが排出アイテムに含まれているか（あり、なし）
- **無料ガチャ有無**: ガチャを無料で回すことができるか（無料、有料、未定）
- **消費ジェム数**: ガチャに必要なジェム数（なしの場合は0）
- **チケット消費数**: ガチャに必要なチケット数（なしの場合は0）
- **回数制限**: ガチャの回数制限（なしの場合は0）
- **参考ガチャ個数**: 作成レポートに含めたい過去ガチャの件数
- **表示カラム**: 作成レポートに含めたい情報の内容を選択。BigQueryテーブルの全カラムから選択可能

### 📊 **アウトプット機能**
- ユーザーが選択した個数分の過去ガチャデータを表示
- ユーザーが選択したカラムの情報のみを提供
- 類似ガチャの傾向分析とAI推奨事項（Vertex AI Gemini 2.5 Pro活用）

## 技術スタック
- **Google Cloud Platform**
  - Project ID: `rudel-da-training`
  - Location: `us-central1` (アイオワ)
- **Vertex AI (Gemini)**
  - モデル: `gemini-2.5-pro`
  - リージョン: `us-central1`
- **BigQuery**
  - データセット: `bluelock_pwc_data`
  - テーブル: `gacha_history`
  - ロケーション: `us-central1`

## 開発環境
- **メインブランチ**: `main`
- **開発ブランチ**: 
  - `dis_aoi_setup` (Google Cloud連携完成)
  - `dis-aoi-input` (ユーザーインプット画面開発中) ⭐
- Python 3.8+
- Flask (Webフレームワーク)

## セットアップ

### 1. リポジトリのクローン
```bash
git clone <repository-url>
cd DIS25-Aonana
git checkout dis-aoi-input
```

### 2. 環境変数の設定
```bash
cp env.example .env
```

`.env`ファイルを編集して以下を設定：
```
GOOGLE_CLOUD_PROJECT_ID=rudel-da-training
GOOGLE_APPLICATION_CREDENTIALS=path/to/service-account-key.json
GOOGLE_CLOUD_REGION=us-central1
VERTEX_AI_MODEL=gemini-2.5-pro
VERTEX_AI_LOCATION=us-central1
BIGQUERY_DATASET_ID=bluelock_pwc_data
BIGQUERY_TABLE_ID=gacha_history
BIGQUERY_LOCATION=us-central1
```

### 3. 依存関係のインストール
```bash
pip3 install -r requirements.txt
```

### 4. Google Cloud認証
```bash
# Google Cloudにログイン
gcloud auth login

# プロジェクトを設定
gcloud config set project rudel-da-training

# アプリケーションデフォルト認証
gcloud auth application-default login

# 必要なAPIを有効化
gcloud services enable aiplatform.googleapis.com
gcloud services enable bigquery.googleapis.com
```

### 5. 接続テスト
```bash
python3 tests/test_connections.py
```

成功時の出力例：
```
✅ BigQuery実際の接続テスト成功
✅ Vertex AI実際の接続テスト成功
🚀 すべての接続テストが成功しました！
```

## プロジェクト構造
```
├── app/                    # アプリケーションコード
│   ├── __init__.py
│   ├── bigquery_client.py  # BigQueryクライアント
│   └── gemini_client.py    # Vertex AI Geminiクライアント
├── config/                 # 設定ファイル
│   ├── __init__.py
│   └── gcp_config.py      # GCP設定
├── tests/                  # テストファイル
│   └── test_connections.py # 接続テスト
├── static/                 # 静的ファイル（予定）
├── templates/              # HTMLテンプレート（予定）
├── .env.example           # 環境変数テンプレート
├── .gitignore
├── requirements.txt       # 依存関係
└── README.md
```

## 接続方式
- **BigQuery**: Google Cloudプロジェクト経由でデータに直接アクセス
- **Vertex AI (Gemini)**: Google Cloudプロジェクト経由でVertex AI APIを使用
- **認証**: Application Default Credentials (ADC) を使用

## 開発ステータス
- ✅ **フェーズ1**: Google Cloud連携 (BigQuery & Vertex AI)
- 🔄 **フェーズ2**: ユーザーインプット画面開発 (進行中)
- ⏳ **フェーズ3**: データ処理ロジック実装 (予定)
- ⏳ **フェーズ4**: アウトプット画面・AI分析機能 (予定)

## トラブルシューティング
### 認証エラーが発生した場合
```bash
# 認証情報をリセット
gcloud auth revoke --all
gcloud auth login
gcloud auth application-default login
```

### BigQuery接続エラーが発生した場合
```bash
# BigQuery APIが有効になっているか確認
gcloud services list --enabled | grep bigquery
```

### Vertex AI接続エラーが発生した場合
```bash
# Vertex AI APIが有効になっているか確認
gcloud services list --enabled | grep aiplatform
``` 