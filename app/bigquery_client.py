"""
BigQueryクライアント
"""
from google.cloud import bigquery
from google.oauth2 import service_account
import pandas as pd
from typing import Optional
import logging
from config.gcp_config import GCPConfig

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class BigQueryClient:
    """BigQueryクライアントクラス"""
    
    def __init__(self):
        """初期化"""
        self.config = GCPConfig()
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """BigQueryクライアントの初期化"""
        try:
            if self.config.CREDENTIALS_PATH:
                # サービスアカウントキーを使用
                credentials = service_account.Credentials.from_service_account_file(
                    self.config.CREDENTIALS_PATH
                )
                self.client = bigquery.Client(
                    project=self.config.PROJECT_ID,
                    credentials=credentials,
                    location=self.config.BIGQUERY_LOCATION
                )
            else:
                # デフォルト認証を使用
                self.client = bigquery.Client(
                    project=self.config.PROJECT_ID,
                    location=self.config.BIGQUERY_LOCATION
                )
            
            logger.info(f"BigQueryクライアントが初期化されました。プロジェクト: {self.config.PROJECT_ID}")
            
        except Exception as e:
            logger.error(f"BigQueryクライアントの初期化に失敗しました: {e}")
            raise
    
    def execute_query(self, query: str) -> pd.DataFrame:
        """
        SQLクエリを実行してDataFrameを返す
        
        Args:
            query: 実行するSQLクエリ
            
        Returns:
            pd.DataFrame: クエリ結果
        """
        try:
            logger.info(f"クエリ実行: {query[:100]}...")
            
            # クエリ実行
            query_job = self.client.query(query)
            results = query_job.result()
            
            # DataFrameに変換
            df = results.to_dataframe()
            logger.info(f"取得件数: {len(df)}")
            
            return df
            
        except Exception as e:
            logger.error(f"クエリの実行に失敗しました: {e}")
            raise
    
    def test_connection(self) -> bool:
        """
        接続テスト
        
        Returns:
            bool: 接続成功かどうか
        """
        try:
            # 簡単なクエリでテスト
            query = "SELECT 1 as test_value"
            
            query_job = self.client.query(query)
            results = query_job.result()
            
            for row in results:
                logger.info(f"BigQuery接続テスト成功。テスト値: {row.test_value}")
                return True
                
        except Exception as e:
            logger.error(f"BigQuery接続テストに失敗しました: {e}")
            return False
    
    def get_project_info(self) -> dict:
        """
        プロジェクト情報を取得
        
        Returns:
            dict: プロジェクト情報
        """
        return {
            "project_id": self.config.PROJECT_ID,
            "location": self.config.BIGQUERY_LOCATION,
            "dataset_id": self.config.BIGQUERY_DATASET_ID,
            "table_id": self.config.BIGQUERY_TABLE_ID
        } 