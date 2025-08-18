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
    BIGQUERY_DATASET_ID = os.getenv('BIGQUERY_DATASET_ID', 'bluelock_pwc_data')
    BIGQUERY_TABLE_ID = os.getenv('BIGQUERY_TABLE_ID', 'gacha_history')
    BIGQUERY_LOCATION = os.getenv('BIGQUERY_LOCATION', 'us-central1')
    
    # Vertex AI (Gemini)設定
    VERTEX_AI_MODEL = os.getenv('VERTEX_AI_MODEL', 'gemini-2.5-pro')
    VERTEX_AI_LOCATION = os.getenv('VERTEX_AI_LOCATION', 'us-central1')
    
    @classmethod
    def validate_config(cls):
        """設定の検証"""
        required_vars = [
            'PROJECT_ID',
            'CREDENTIALS_PATH'
        ]
        
        missing_vars = []
        for var in required_vars:
            if not getattr(cls, var):
                missing_vars.append(var)
        
        if missing_vars:
            raise ValueError(f"必要な環境変数が設定されていません: {', '.join(missing_vars)}")
        
        return True 