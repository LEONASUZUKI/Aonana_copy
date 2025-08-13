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
        """BigQuery接続テスト（設定のみ）"""
        try:
            # 設定の確認のみ（実際の接続はスキップ）
            config = GCPConfig()
            assert config.PROJECT_ID == 'rudel-da-training'
            assert config.BIGQUERY_LOCATION == 'us-central1'
            assert config.BIGQUERY_DATASET_ID == 'bluelock_pwc_data'
            assert config.BIGQUERY_TABLE_ID == 'gacha_history'
            print("✅ BigQuery設定の検証成功")
            print("ℹ️  実際の接続テストには認証情報が必要です")
        except Exception as e:
            print(f"❌ BigQuery設定の検証失敗: {e}")
            raise
    
    def test_gemini_connection(self):
        """Gemini接続テスト（設定のみ）"""
        try:
            # 設定の確認のみ（実際の接続はスキップ）
            config = GCPConfig()
            assert config.PROJECT_ID == 'rudel-da-training'
            assert config.GEMINI_MODEL == 'gemini-2.5-pro'
            assert config.GEMINI_REGION == 'us-central1'
            print("✅ Gemini設定の検証成功")
            print("ℹ️  実際の接続テストにはAPIキーが必要です")
        except Exception as e:
            print(f"❌ Gemini設定の検証失敗: {e}")
            raise

if __name__ == "__main__":
    """直接実行時のテスト"""
    test = TestConnections()
    
    print("=== Google Cloud接続テスト開始 ===")
    print("注意: 実際の接続テストには認証情報とAPIキーが必要です")
    print("現在は設定ファイルの検証のみを実行します\n")
    
    try:
        test.test_gcp_config_validation()
        test.test_bigquery_connection()
        test.test_gemini_connection()
        print("\n🎉 すべての設定テストが完了しました！")
        print("\n次のステップ:")
        print("1. Google Cloud認証情報の設定")
        print("2. Gemini APIキーの取得と設定")
        print("3. 実際の接続テストの実行")
    except Exception as e:
        print(f"\n💥 テストが失敗しました: {e}")
        sys.exit(1) 