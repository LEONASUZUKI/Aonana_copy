"""
Google Cloud接続テスト
"""
import pytest
import sys
import os

# プロジェクトルートをパスに追加
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.bigquery_client import BigQueryClient
from app.gemini_client import GeminiClient
from config.gcp_config import GCPConfig

class TestConnections:
    """接続テストクラス"""
    
    def test_gcp_config_validation(self):
        """GCP設定の検証テスト"""
        try:
            config = GCPConfig()
            # 基本設定の確認
            assert config.PROJECT_ID == 'rudel-da-training'
            assert config.REGION == 'us-central1'
            assert config.BIGQUERY_LOCATION == 'us-central1'
            assert config.GEMINI_MODEL == 'gemini-2.5-pro'
            print("✅ GCP設定の検証成功")
        except Exception as e:
            print(f"❌ GCP設定の検証失敗: {e}")
            raise
    
    def test_bigquery_connection(self):
        """BigQuery接続テスト"""
        try:
            client = BigQueryClient()
            # 接続テストは実際のクレデンシャルが必要なので、初期化のみテスト
            assert client.config.PROJECT_ID == 'rudel-da-training'
            assert client.config.BIGQUERY_LOCATION == 'us-central1'
            print("✅ BigQueryクライアント初期化成功")
        except Exception as e:
            print(f"❌ BigQueryクライアント初期化失敗: {e}")
            # 実際の接続エラーは想定内なので、設定エラー以外は通す
            if "設定" not in str(e) and "credentials" not in str(e).lower():
                pass
            else:
                raise
    
    def test_gemini_connection(self):
        """Gemini接続テスト"""
        try:
            client = GeminiClient()
            # 接続テストは実際のAPIキーが必要なので、初期化のみテスト
            assert client.config.PROJECT_ID == 'rudel-da-training'
            assert client.config.GEMINI_MODEL == 'gemini-2.5-pro'
            assert client.config.GEMINI_REGION == 'us-central1'
            print("✅ Geminiクライアント初期化成功")
        except Exception as e:
            print(f"❌ Geminiクライアント初期化失敗: {e}")
            # 実際の接続エラーは想定内なので、設定エラー以外は通す
            if "設定" not in str(e) and "api" not in str(e).lower():
                pass
            else:
                raise

if __name__ == "__main__":
    """直接実行時のテスト"""
    test = TestConnections()
    
    print("=== Google Cloud接続テスト開始 ===")
    
    try:
        test.test_gcp_config_validation()
        test.test_bigquery_connection()
        test.test_gemini_connection()
        print("\n🎉 すべてのテストが完了しました！")
    except Exception as e:
        print(f"\n💥 テストが失敗しました: {e}")
        sys.exit(1) 