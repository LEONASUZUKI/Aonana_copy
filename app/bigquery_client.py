"""
BigQueryクライアント
"""
from google.cloud import bigquery
from google.oauth2 import service_account
import pandas as pd
from typing import List, Dict, Any, Optional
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
    
    def query_gacha_data(self, 
                        gem_cost_min: Optional[int] = None,
                        gem_cost_max: Optional[int] = None,
                        rarity_rates: Optional[Dict[str, float]] = None,
                        limit: int = 100) -> pd.DataFrame:
        """
        ガチャデータをクエリ
        
        Args:
            gem_cost_min: 最小ジェム数
            gem_cost_max: 最大ジェム数
            rarity_rates: レアリティ別排出率
            limit: 取得件数制限
            
        Returns:
            pd.DataFrame: クエリ結果
        """
        try:
            # ベースクエリ
            query = f"""
            SELECT 
                gacha_id,
                gacha_name,
                gem_cost,
                rarity_rates,
                total_pulls,
                revenue,
                start_date,
                end_date,
                performance_score
            FROM `{self.config.PROJECT_ID}.{self.config.BIGQUERY_DATASET_ID}.{self.config.BIGQUERY_TABLE_ID}`
            WHERE 1=1
            """
            
            # 条件追加
            if gem_cost_min is not None:
                query += f" AND gem_cost >= {gem_cost_min}"
            
            if gem_cost_max is not None:
                query += f" AND gem_cost <= {gem_cost_max}"
            
            # レアリティ条件は複雑なので、後で実装
            if rarity_rates:
                # JSON形式での条件追加（実装例）
                logger.info("レアリティ条件は今後実装予定")
            
            query += f" ORDER BY performance_score DESC LIMIT {limit}"
            
            logger.info(f"クエリ実行: {query}")
            
            # クエリ実行
            query_job = self.client.query(query)
            results = query_job.result()
            
            # DataFrameに変換
            df = results.to_dataframe()
            logger.info(f"取得件数: {len(df)}")
            
            return df
            
        except Exception as e:
            logger.error(f"ガチャデータのクエリに失敗しました: {e}")
            raise
    
    def get_similar_gachas(self, 
                          target_gem_cost: int,
                          target_rates: Dict[str, float],
                          similarity_threshold: float = 0.8) -> pd.DataFrame:
        """
        類似ガチャを取得
        
        Args:
            target_gem_cost: 目標ジェム数
            target_rates: 目標排出率
            similarity_threshold: 類似度閾値
            
        Returns:
            pd.DataFrame: 類似ガチャデータ
        """
        try:
            # ジェム数の範囲を設定（±20%）
            gem_min = int(target_gem_cost * 0.8)
            gem_max = int(target_gem_cost * 1.2)
            
            # 基本的な条件でフィルタリング
            df = self.query_gacha_data(
                gem_cost_min=gem_min,
                gem_cost_max=gem_max,
                limit=50
            )
            
            # 類似度計算は後で実装
            logger.info(f"類似ガチャ検索完了。候補数: {len(df)}")
            
            return df
            
        except Exception as e:
            logger.error(f"類似ガチャの取得に失敗しました: {e}")
            raise
    
    def test_connection(self) -> bool:
        """
        接続テスト
        
        Returns:
            bool: 接続成功かどうか
        """
        try:
            # 簡単なクエリでテスト
            query = f"""
            SELECT COUNT(*) as record_count 
            FROM `{self.config.PROJECT_ID}.{self.config.BIGQUERY_DATASET_ID}.{self.config.BIGQUERY_TABLE_ID}`
            LIMIT 1
            """
            
            query_job = self.client.query(query)
            results = query_job.result()
            
            for row in results:
                logger.info(f"BigQuery接続テスト成功。レコード数: {row.record_count}")
                return True
                
        except Exception as e:
            logger.error(f"BigQuery接続テストに失敗しました: {e}")
            return False 