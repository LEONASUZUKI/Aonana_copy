"""
Google Cloud Platform設定
"""
import os
from dotenv import load_dotenv

# 環境変数を読み込み
load_dotenv()

class GCPConfig:
    """Google Cloud Platform設定クラス"""
    
    # プロジェクト設定
    PROJECT_ID = os.getenv('GOOGLE_CLOUD_PROJECT_ID', 'rudel-da-training')
    REGION = os.getenv('GOOGLE_CLOUD_REGION', 'us-central1')
    CREDENTIALS_PATH = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    
    # BigQuery設定
    BIGQUERY_DATASET_ID = os.getenv('BIGQUERY_DATASET_ID', 'kensyu_dm')
    BIGQUERY_LOCATION = os.getenv('BIGQUERY_LOCATION', 'US')
    
    # テーブル設定
    BIGQUERY_TABLE_BASIC_INFO = os.getenv('BIGQUERY_TABLE_BASIC_INFO', 'gacha_basic_info')
    BIGQUERY_TABLE_GEM_PLAY_COUNT = os.getenv('BIGQUERY_TABLE_GEM_PLAY_COUNT', 'gacha_gem_play_count')
    BIGQUERY_TABLE_GROUP_RATE = os.getenv('BIGQUERY_TABLE_GROUP_RATE', 'gacha_group_rate')
    
    # Vertex AI (Gemini)設定
    VERTEX_AI_MODEL = os.getenv('VERTEX_AI_MODEL', 'gemini-2.5-pro')
    VERTEX_AI_LOCATION = os.getenv('VERTEX_AI_LOCATION', 'us-central1')
    
    @classmethod
    def validate_config(cls):
        """設定の検証"""
        # PROJECT_IDは必須
        if not cls.PROJECT_ID:
            raise ValueError("必要な環境変数が設定されていません: PROJECT_ID")
        
        # CREDENTIALS_PATHは任意（ADC使用時は不要）
        if cls.CREDENTIALS_PATH:
            import os
            if not os.path.exists(cls.CREDENTIALS_PATH):
                raise ValueError(f"認証情報ファイルが見つかりません: {cls.CREDENTIALS_PATH}")
        
        return True 