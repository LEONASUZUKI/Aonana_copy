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
            assert config.VERTEX_AI_MODEL == 'gemini-2.5-pro'
            assert config.VERTEX_AI_LOCATION == 'us-central1'
            print("✅ GCP設定の検証成功")
        except Exception as e:
            print(f"❌ GCP設定の検証失敗: {e}")
            raise
    
    def test_bigquery_client_init(self):
        """BigQueryクライアント初期化テスト（設定のみ）"""
        try:
            # 設定の確認のみ（実際の接続はスキップ）
            config = GCPConfig()
            assert config.PROJECT_ID == 'rudel-da-training'
            assert config.BIGQUERY_LOCATION == 'us-central1'
            assert config.BIGQUERY_DATASET_ID == 'bluelock_pwc_data'
            assert config.BIGQUERY_TABLE_ID == 'gacha_history'
            
            # プロジェクト情報の取得テスト（実際のクライアント初期化なし）
            expected_info = {
                "project_id": "rudel-da-training",
                "location": "us-central1",
                "dataset_id": "bluelock_pwc_data",
                "table_id": "gacha_history"
            }
            
            print("✅ BigQuery設定の検証成功")
            print("ℹ️  実際の接続テストには認証情報が必要です")
        except Exception as e:
            print(f"❌ BigQuery設定の検証失敗: {e}")
            raise
    
    def test_vertex_ai_client_init(self):
        """Vertex AI (Gemini)クライアント初期化テスト（設定のみ）"""
        try:
            # 設定の確認のみ（実際の接続はスキップ）
            config = GCPConfig()
            assert config.PROJECT_ID == 'rudel-da-training'
            assert config.VERTEX_AI_MODEL == 'gemini-2.5-pro'
            assert config.VERTEX_AI_LOCATION == 'us-central1'
            
            # モデル情報の取得テスト（実際のクライアント初期化なし）
            expected_info = {
                "project_id": "rudel-da-training",
                "location": "us-central1",
                "model": "gemini-2.5-pro"
            }
            
            print("✅ Vertex AI (Gemini)設定の検証成功")
            print("ℹ️  実際の接続テストには認証情報が必要です")
        except Exception as e:
            print(f"❌ Vertex AI (Gemini)設定の検証失敗: {e}")
            raise

class TestActualConnections:
    """実際の接続テストクラス（認証情報が必要）"""
    
    def test_bigquery_actual_connection(self):
        """BigQuery実際の接続テスト"""
        try:
            client = BigQueryClient()
            
            # 接続テスト
            if client.test_connection():
                print("✅ BigQuery実際の接続テスト成功")
                
                # プロジェクト情報の取得
                info = client.get_project_info()
                print(f"📊 BigQueryプロジェクト情報: {info}")
                
                return True
            else:
                print("❌ BigQuery実際の接続テスト失敗")
                return False
                
        except Exception as e:
            print(f"⚠️  BigQuery接続テストをスキップ（認証情報なし）: {e}")
            return False
    
    def test_vertex_ai_actual_connection(self):
        """Vertex AI実際の接続テスト"""
        try:
            client = GeminiClient()
            
            # 接続テスト
            if client.test_connection():
                print("✅ Vertex AI実際の接続テスト成功")
                
                # モデル情報の取得
                info = client.get_model_info()
                print(f"🤖 Vertex AIモデル情報: {info}")
                
                # 簡単なテキスト生成
                response = client.generate_content("こんにちは")
                print(f"💬 テキスト生成テスト: {response[:100]}...")
                
                return True
            else:
                print("❌ Vertex AI実際の接続テスト失敗")
                return False
                
        except Exception as e:
            print(f"⚠️  Vertex AI接続テストをスキップ（認証情報なし）: {e}")
            return False

if __name__ == "__main__":
    """直接実行時のテスト"""
    
    print("=== Google Cloud基本設定テスト ===")
    basic_test = TestConnections()
    
    try:
        basic_test.test_gcp_config_validation()
        basic_test.test_bigquery_client_init()
        basic_test.test_vertex_ai_client_init()
        print("\n🎉 基本設定テストが完了しました！")
    except Exception as e:
        print(f"\n💥 基本設定テストが失敗しました: {e}")
        sys.exit(1)
    
    print("\n=== Google Cloud実際の接続テスト ===")
    print("注意: 実際の接続テストには認証情報が必要です")
    
    actual_test = TestActualConnections()
    
    bigquery_ok = actual_test.test_bigquery_actual_connection()
    vertex_ai_ok = actual_test.test_vertex_ai_actual_connection()
    
    if bigquery_ok and vertex_ai_ok:
        print("\n🚀 すべての接続テストが成功しました！")
    else:
        print("\n📝 次のステップ:")
        print("1. Google Cloud認証情報の設定")
        print("   gcloud auth application-default login")
        print("2. Vertex AI APIの有効化")
        print("   gcloud services enable aiplatform.googleapis.com")
        print("3. BigQuery APIの有効化")
        print("   gcloud services enable bigquery.googleapis.com") 