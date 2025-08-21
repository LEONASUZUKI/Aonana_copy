"""
BigQueryクライアント
"""
from google.cloud import bigquery
from google.oauth2 import service_account
import pandas as pd
import numpy as np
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
            
            # ndarray型を通常のPython型に変換
            df = self._convert_ndarray_to_python_types(df)
            
            return df
            
        except Exception as e:
            logger.error(f"クエリの実行に失敗しました: {e}")
            raise
    
    def _convert_ndarray_to_python_types(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        DataFrame内のndarray型を通常のPython型に変換
        
        Args:
            df: 変換対象のDataFrame
            
        Returns:
            pd.DataFrame: 変換後のDataFrame
        """
        try:
            # 各カラムのデータ型をチェック
            for column in df.columns:
                # データ型に基づく変換
                if df[column].dtype == 'object':
                    # オブジェクト型のカラムでndarrayが含まれているかチェック
                    for idx, value in enumerate(df[column]):
                        if isinstance(value, np.ndarray):
                            # ndarrayをリストに変換
                            df.at[idx, column] = value.tolist()
                        elif hasattr(value, '__array__'):
                            # numpy互換のオブジェクトをリストに変換
                            df.at[idx, column] = value.tolist()
                        elif hasattr(value, 'to_pydict'):
                            # BigQueryのRowオブジェクトを辞書に変換
                            df.at[idx, column] = value.to_pydict()
                        elif hasattr(value, 'to_dict'):
                            # 辞書変換可能なオブジェクトを辞書に変換
                            df.at[idx, column] = value.to_dict()
                        elif hasattr(value, 'timestamp'):
                            # Timestamp型をISO形式の文字列に変換
                            df.at[idx, column] = value.isoformat()
                        elif hasattr(value, 'date'):
                            # Date型をISO形式の文字列に変換
                            df.at[idx, column] = value.isoformat()
                
                # データ型がdatetime64[ns]の場合（PandasのTimestamp型）
                elif 'datetime64' in str(df[column].dtype):
                    df[column] = df[column].dt.strftime('%Y-%m-%d %H:%M:%S')
                
                # データ型がtimedelta64の場合
                elif 'timedelta64' in str(df[column].dtype):
                    df[column] = df[column].astype(str)
            
            logger.info("データ型変換が完了しました")
            return df
            
        except Exception as e:
            logger.error(f"データ型変換中にエラーが発生しました: {e}")
            return df
    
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

            tables=list(self.client.list_tables(self.config.BIGQUERY_DATASET_ID))
            print(tables)
            for table in tables:
                print(table.table_id)
                table_full_id=f"{self.config.PROJECT_ID}.{self.config.BIGQUERY_DATASET_ID}.{table.table_id}"
                try:
                    table_full_info = self.client.get_table(table_full_id)
                    print(table_full_info)
                    print(table_full_info.table_type)

                    dataset_info = self.client.get_dataset(self.config.BIGQUERY_DATASET_ID)
                    dataset_location = dataset_info.location
                    print(f"データセットの場所: {dataset_location}")

                    query=f"SELECT * FROM `{table_full_id}` LIMIT 1"
                    print(query)
                    df=self.execute_query(query)
                    print(df)
                except Exception as e:
                    print(f"テーブル接続テストに失敗しました: {e}")
                    return False
            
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
            "tables": {
                "basic_info": self.config.BIGQUERY_TABLE_BASIC_INFO,
                "gem_play_count": self.config.BIGQUERY_TABLE_GEM_PLAY_COUNT,
                "group_rate": self.config.BIGQUERY_TABLE_GROUP_RATE
            }
        }
    
    def get_table_schema(self, table_name: str) -> dict:
        """
        指定されたテーブルのスキーマ情報を取得
        
        Args:
            table_name: テーブル名
            
        Returns:
            dict: スキーマ情報
        """
        try:
            table_id = f"{self.config.PROJECT_ID}.{self.config.BIGQUERY_DATASET_ID}.{table_name}"
            table = self.client.get_table(table_id)
            
            schema_info = {
                "table_id": table_id,
                "num_rows": table.num_rows,
                "created": table.created,
                "modified": table.modified,
                "columns": []
            }
            
            for field in table.schema:
                schema_info["columns"].append({
                    "name": field.name,
                    "type": field.field_type,
                    "mode": field.mode,
                    "description": field.description or ""
                })
            
            return schema_info
            
        except Exception as e:
            logger.error(f"テーブルスキーマの取得に失敗しました: {e}")
            return {}
    
    def test_tables_connection(self) -> dict:
        """
        全テーブルの接続テスト
        
        Returns:
            dict: 各テーブルの接続結果
        """
        tables = [
            self.config.BIGQUERY_TABLE_BASIC_INFO,
            self.config.BIGQUERY_TABLE_GEM_PLAY_COUNT,
            self.config.BIGQUERY_TABLE_GROUP_RATE
        ]
        
        results = {}
        
        for table in tables:
            try:
                # 各テーブルから1件取得してテスト
                query = f"SELECT * FROM `{self.config.PROJECT_ID}.{self.config.BIGQUERY_DATASET_ID}.{table}` LIMIT 1"
                df = self.execute_query(query)
                results[table] = {
                    "status": "success",
                    "row_count": len(df),
                    "columns": list(df.columns) if len(df) > 0 else []
                }
            except Exception as e:
                results[table] = {
                    "status": "error",
                    "error": str(e)
                }
        
        return results 