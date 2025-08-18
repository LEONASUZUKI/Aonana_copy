"""
Vertex AI Gemini クライアント
"""
from google.cloud import aiplatform
from google.oauth2 import service_account
from typing import Optional
import logging
from config.gcp_config import GCPConfig

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GeminiClient:
    """Vertex AI Gemini クライアントクラス"""
    
    def __init__(self):
        """初期化"""
        self.config = GCPConfig()
        self.model = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Vertex AI クライアントの初期化"""
        try:
            if self.config.CREDENTIALS_PATH:
                # サービスアカウントキーを使用
                credentials = service_account.Credentials.from_service_account_file(
                    self.config.CREDENTIALS_PATH
                )
                aiplatform.init(
                    project=self.config.PROJECT_ID,
                    location=self.config.VERTEX_AI_LOCATION,
                    credentials=credentials
                )
            else:
                # デフォルト認証を使用
                aiplatform.init(
                    project=self.config.PROJECT_ID,
                    location=self.config.VERTEX_AI_LOCATION
                )
            
            # Vertex AI Generative Modelを初期化
            from vertexai.generative_models import GenerativeModel
            self.model = GenerativeModel(self.config.VERTEX_AI_MODEL)
            
            logger.info(f"Vertex AI Geminiクライアントが初期化されました。プロジェクト: {self.config.PROJECT_ID}, モデル: {self.config.VERTEX_AI_MODEL}")
            
        except Exception as e:
            logger.error(f"Vertex AI Geminiクライアントの初期化に失敗しました: {e}")
            raise
    
    def generate_content(self, prompt: str) -> str:
        """
        テキスト生成
        
        Args:
            prompt: 入力プロンプト
            
        Returns:
            str: 生成されたテキスト
        """
        try:
            logger.info(f"テキスト生成開始: {prompt[:50]}...")
            
            # Vertex AI Geminiでテキスト生成
            response = self.model.generate_content(prompt)
            
            if response and response.text:
                logger.info(f"テキスト生成完了。レスポンス長: {len(response.text)}")
                return response.text
            else:
                logger.warning("テキスト生成でレスポンスが空でした")
                return ""
                
        except Exception as e:
            logger.error(f"テキスト生成に失敗しました: {e}")
            raise
    
    def test_connection(self) -> bool:
        """
        接続テスト
        
        Returns:
            bool: 接続成功かどうか
        """
        try:
            # 簡単なテストプロンプト
            test_prompt = "こんにちは。これは接続テストです。'接続成功'と返答してください。"
            
            response = self.model.generate_content(test_prompt)
            
            if response and response.text:
                logger.info(f"Vertex AI Gemini接続テスト成功。レスポンス: {response.text[:50]}...")
                return True
            else:
                logger.error("Vertex AI Gemini接続テストでレスポンスが空でした")
                return False
                
        except Exception as e:
            logger.error(f"Vertex AI Gemini接続テストに失敗しました: {e}")
            return False
    
    def get_model_info(self) -> dict:
        """
        モデル情報を取得
        
        Returns:
            dict: モデル情報
        """
        return {
            "project_id": self.config.PROJECT_ID,
            "location": self.config.VERTEX_AI_LOCATION,
            "model": self.config.VERTEX_AI_MODEL
        } 