"""
Gemini 2.5 Proクライアント
"""
import google.generativeai as genai
import pandas as pd
from typing import List, Dict, Any, Optional
import logging
import json
from config.gcp_config import GCPConfig

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GeminiClient:
    """Gemini 2.5 Proクライアントクラス"""
    
    def __init__(self):
        """初期化"""
        self.config = GCPConfig()
        self.model = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Geminiクライアントの初期化"""
        try:
            # API キーを設定
            genai.configure(api_key=self.config.GEMINI_API_KEY)
            
            # モデルを初期化
            self.model = genai.GenerativeModel(
                model_name=self.config.GEMINI_MODEL,
                generation_config={
                    "temperature": 0.1,
                    "top_p": 0.8,
                    "top_k": 40,
                    "max_output_tokens": 2048,
                }
            )
            
            logger.info(f"Geminiクライアントが初期化されました。モデル: {self.config.GEMINI_MODEL}")
            
        except Exception as e:
            logger.error(f"Geminiクライアントの初期化に失敗しました: {e}")
            raise
    
    def analyze_gacha_similarity(self, 
                                target_gacha: Dict[str, Any],
                                candidate_gachas: pd.DataFrame) -> List[Dict[str, Any]]:
        """
        ガチャの類似度分析
        
        Args:
            target_gacha: 目標ガチャの情報
            candidate_gachas: 候補ガチャのDataFrame
            
        Returns:
            List[Dict]: 類似度分析結果
        """
        try:
            # プロンプトを構築
            prompt = self._build_similarity_prompt(target_gacha, candidate_gachas)
            
            # Geminiに分析を依頼
            response = self.model.generate_content(prompt)
            
            # レスポンスを解析
            analysis_result = self._parse_similarity_response(response.text)
            
            logger.info(f"類似度分析完了。分析対象: {len(candidate_gachas)}件")
            
            return analysis_result
            
        except Exception as e:
            logger.error(f"ガチャ類似度分析に失敗しました: {e}")
            raise
    
    def generate_gacha_recommendations(self, 
                                     target_gacha: Dict[str, Any],
                                     similar_gachas: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        ガチャ推奨事項の生成
        
        Args:
            target_gacha: 目標ガチャの情報
            similar_gachas: 類似ガチャのリスト
            
        Returns:
            Dict: 推奨事項
        """
        try:
            # プロンプトを構築
            prompt = self._build_recommendation_prompt(target_gacha, similar_gachas)
            
            # Geminiに推奨事項生成を依頼
            response = self.model.generate_content(prompt)
            
            # レスポンスを解析
            recommendations = self._parse_recommendation_response(response.text)
            
            logger.info("ガチャ推奨事項の生成完了")
            
            return recommendations
            
        except Exception as e:
            logger.error(f"ガチャ推奨事項の生成に失敗しました: {e}")
            raise
    
    def _build_similarity_prompt(self, 
                                target_gacha: Dict[str, Any],
                                candidate_gachas: pd.DataFrame) -> str:
        """類似度分析用プロンプトを構築"""
        
        prompt = f"""
あなたはブルーロックPWCゲームのガチャ分析専門家です。

以下の目標ガチャと類似するガチャを分析してください：

【目標ガチャ】
- ジェム数: {target_gacha.get('gem_cost', 'N/A')}
- 排出率: {json.dumps(target_gacha.get('rarity_rates', {}), ensure_ascii=False)}

【候補ガチャ一覧】
"""
        
        # 候補ガチャの情報を追加
        for idx, row in candidate_gachas.head(10).iterrows():
            prompt += f"""
ガチャID: {row.get('gacha_id', 'N/A')}
名前: {row.get('gacha_name', 'N/A')}
ジェム数: {row.get('gem_cost', 'N/A')}
排出率: {row.get('rarity_rates', 'N/A')}
売上: {row.get('revenue', 'N/A')}
パフォーマンス: {row.get('performance_score', 'N/A')}
---
"""
        
        prompt += """
各候補ガチャについて、以下の観点で類似度を0-100のスコアで評価してください：
1. ジェム数の類似性
2. 排出率の類似性
3. 過去のパフォーマンス

JSON形式で結果を返してください：
{
  "similarities": [
    {
      "gacha_id": "xxx",
      "similarity_score": 85,
      "reasons": ["ジェム数が近い", "SSR排出率が類似"]
    }
  ]
}
"""
        
        return prompt
    
    def _build_recommendation_prompt(self, 
                                   target_gacha: Dict[str, Any],
                                   similar_gachas: List[Dict[str, Any]]) -> str:
        """推奨事項生成用プロンプトを構築"""
        
        prompt = f"""
あなたはブルーロックPWCゲームの運営コンサルタントです。

以下の目標ガチャの設定について、類似ガチャの実績を基に推奨事項を提供してください：

【目標ガチャ】
- ジェム数: {target_gacha.get('gem_cost', 'N/A')}
- 排出率: {json.dumps(target_gacha.get('rarity_rates', {}), ensure_ascii=False)}

【類似ガチャの実績】
"""
        
        for gacha in similar_gachas[:5]:
            prompt += f"""
- {gacha.get('gacha_name', 'N/A')}: 売上 {gacha.get('revenue', 'N/A')}, パフォーマンス {gacha.get('performance_score', 'N/A')}
"""
        
        prompt += """
以下の項目について推奨事項を提供してください：
1. 予想売上範囲
2. 最適な排出率の調整案
3. リスク要因
4. 成功のためのポイント

JSON形式で結果を返してください：
{
  "predicted_revenue": {"min": 1000000, "max": 2000000},
  "rate_recommendations": {"SSR": 3.0, "SR": 15.0},
  "risks": ["競合ガチャとの重複"],
  "success_factors": ["限定キャラクターの魅力度"]
}
"""
        
        return prompt
    
    def _parse_similarity_response(self, response_text: str) -> List[Dict[str, Any]]:
        """類似度分析レスポンスを解析"""
        try:
            # JSONの抽出を試行
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1:
                json_str = response_text[start_idx:end_idx]
                result = json.loads(json_str)
                return result.get('similarities', [])
            else:
                logger.warning("JSON形式のレスポンスが見つかりませんでした")
                return []
                
        except json.JSONDecodeError as e:
            logger.error(f"レスポンスのJSON解析に失敗しました: {e}")
            return []
    
    def _parse_recommendation_response(self, response_text: str) -> Dict[str, Any]:
        """推奨事項レスポンスを解析"""
        try:
            # JSONの抽出を試行
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1:
                json_str = response_text[start_idx:end_idx]
                result = json.loads(json_str)
                return result
            else:
                logger.warning("JSON形式のレスポンスが見つかりませんでした")
                return {}
                
        except json.JSONDecodeError as e:
            logger.error(f"レスポンスのJSON解析に失敗しました: {e}")
            return {}
    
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
                logger.info(f"Gemini接続テスト成功。レスポンス: {response.text[:50]}...")
                return True
            else:
                logger.error("Gemini接続テストでレスポンスが空でした")
                return False
                
        except Exception as e:
            logger.error(f"Gemini接続テストに失敗しました: {e}")
            return False 