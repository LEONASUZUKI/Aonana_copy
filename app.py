from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_cors import CORS
import json
import logging
from datetime import datetime
from typing import Dict, List, Any

# 自作モジュールのインポート
from app.bigquery_client import BigQueryClient
from app.gemini_client import GeminiClient
from config.gcp_config import GCPConfig

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Flaskアプリケーションの初期化
app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # 本番環境では環境変数から取得
CORS(app)

# グローバルクライアント
bigquery_client = None
gemini_client = None

def initialize_clients():
    """Google Cloudクライアントの初期化"""
    global bigquery_client, gemini_client
    
    try:
        # GCP設定の検証
        GCPConfig.validate_config()
        
        # BigQueryクライアントの初期化
        bigquery_client = BigQueryClient()
        logger.info("BigQueryクライアント初期化完了")
        
        # Geminiクライアントの初期化
        gemini_client = GeminiClient()
        logger.info("Geminiクライアント初期化完了")
        
        return True
        
    except Exception as e:
        logger.error(f"クライアント初期化エラー: {e}")
        return False

@app.route('/')
def index():
    """メインページ（インプットフォーム）"""
    try:
        return render_template('input_form.html')
    except Exception as e:
        logger.error(f"インデックスページエラー: {e}")
        return f"エラーが発生しました: {e}", 500

@app.route('/analyze', methods=['POST'])
def analyze_gacha():
    """ガチャ分析処理のメインエンドポイント"""
    try:
        # リクエストデータの取得
        if request.is_json:
            form_data = request.get_json()
        else:
            form_data = request.form.to_dict()
            # チェックボックスの配列データを処理
            form_data['columns'] = request.form.getlist('columns')
        
        logger.info(f"受信データ: {form_data}")
        
        # データの検証
        validation_result = validate_form_data(form_data)
        if not validation_result['valid']:
            return jsonify({
                'success': False,
                'error': validation_result['message']
            }), 400
        
        # BigQueryからデータを取得（Gemini類似度検索）
        query_result = query_gacha_data(form_data)
        if not query_result['success']:
            # エラー情報をセッションに保存して結果画面にリダイレクト
            session['error_info'] = {
                'type': 'data_error',
                'message': query_result['error'],
                'form_data': form_data
            }
            return jsonify({
                'success': False,
                'redirect': '/results?error=data',
                'error': query_result['error'],
                'form_data': form_data
            }), 200
        
        # Geminiで分析
        analysis_result = analyze_with_gemini(form_data, query_result['data'])
        
        # 結果をセッションに保存（または一時的なストレージに保存）
        result_data = {
            'form_data': form_data,
            'query_result': query_result['data'],
            'analysis': analysis_result,
            'generated_query': query_result.get('query_used', ''),
            'result_count': query_result.get('count', 0),
            'timestamp': datetime.now().isoformat()
        }
        
        # 成功レスポンス
        return jsonify({
            'success': True,
            'message': '分析が完了しました',
            'data': result_data
        })
        
    except Exception as e:
        logger.error(f"分析処理エラー: {e}")
        return jsonify({
            'success': False,
            'error': f'分析処理中にエラーが発生しました: {str(e)}'
        }), 500

@app.route('/results')
def show_results():
    """結果表示ページ"""
    # セッションからエラー情報を取得（削除しない）
    error_info = session.get('error_info', None)
    
    if error_info:
        # セッションをクリア
        session.pop('error_info', None)
        return render_template('results.html', 
                             error_type=error_info.get('type'),
                             error_message=error_info.get('message'),
                             form_data=error_info.get('form_data'))
    
    return render_template('results.html')

@app.route('/results/<report_id>')
def show_report_results(report_id):
    """特定のレポートIDの結果表示ページ"""
    try:
        # 保存されたレポートから該当するものを取得
        reports = session.get('saved_reports', [])
        target_report = None
        
        for report in reports:
            if report.get('id') == report_id:
                target_report = report
                break
        
        if not target_report:
            # レポートが見つからない場合はエラーページにリダイレクト
            session['error_info'] = {
                'type': 'report_not_found',
                'message': '指定されたレポートが見つかりません',
                'form_data': {}
            }
            return redirect(url_for('show_results'))
        
        # レポートの情報をセッションに保存して結果画面に渡す
        session['report_data'] = {
            'form_data': target_report.get('form_data', {}),
            'timestamp': target_report.get('timestamp'),
            'report_id': report_id,
            'report_name': target_report.get('name')
        }
        
        return render_template('results.html', 
                             report_data=session['report_data'])
        
    except Exception as e:
        logger.error(f"レポート結果表示エラー: {e}")
        session['error_info'] = {
            'type': 'system_error',
            'message': f'レポート表示中にエラーが発生しました: {str(e)}',
            'form_data': {}
        }
        return redirect(url_for('show_results'))

@app.route('/history')
def show_history():
    """履歴表示ページ"""
    return render_template('history.html')

@app.route('/get_reports')
def get_reports():
    """保存されたレポート一覧を取得"""
    try:
        reports = session.get('saved_reports', [])
        # 日付順でソート（新しい順）
        reports.sort(key=lambda x: x.get('saved_at', ''), reverse=True)
        
        return jsonify({
            'success': True,
            'reports': reports,
            'count': len(reports)
        })
        
    except Exception as e:
        logger.error(f"レポート取得エラー: {e}")
        return jsonify({
            'success': False,
            'error': f'レポート取得中にエラーが発生しました: {str(e)}'
        }), 500

@app.route('/delete_report/<report_id>', methods=['DELETE'])
def delete_report(report_id):
    """レポートを削除"""
    try:
        reports = session.get('saved_reports', [])
        
        # 指定されたIDのレポートを削除
        updated_reports = [r for r in reports if r.get('id') != report_id]
        
        if len(updated_reports) == len(reports):
            return jsonify({
                'success': False,
                'error': '指定されたレポートが見つかりません'
            }), 404
        
        session['saved_reports'] = updated_reports
        session.modified = True
        
        logger.info(f"レポート削除完了: ID {report_id}")
        
        return jsonify({
            'success': True,
            'message': 'レポートを削除しました'
        })
        
    except Exception as e:
        logger.error(f"レポート削除エラー: {e}")
        return jsonify({
            'success': False,
            'error': f'削除中にエラーが発生しました: {str(e)}'
        }), 500

@app.route('/save_report', methods=['POST'])
def save_report():
    """レポート保存エンドポイント（テスト用）"""
    try:
        import uuid
        # リクエストデータの取得
        report_data = request.get_json()
        
        if not report_data or not report_data.get('name'):
            return jsonify({
                'success': False,
                'error': 'レポート名が指定されていません'
            }), 400
        
        # 保存データの検証
        validated_data = {
            'id': generate_report_id(),
            'name': report_data['name'][:50],  # 最大50文字
            'timestamp': report_data.get('timestamp', datetime.now().isoformat()),
            'form_data': report_data.get('formData'),
            'error_info': report_data.get('errorInfo', {}),
            'saved_at': datetime.now().isoformat()
        }
        
        # レポートを保存（ここでは簡単にセッションに保存）
        if 'saved_reports' not in session:
            session['saved_reports'] = []
        
        session['saved_reports'].append(validated_data)
        session.modified = True
        
        logger.info(f"レポート保存完了: {validated_data['name']} (ID: {validated_data['id']})")
        
        return jsonify({
            'success': True,
            'message': 'レポートを保存しました',
            'report_id': validated_data['id']
        })
        
    except Exception as e:
        logger.error(f"レポート保存エラー: {e}")
        return jsonify({
            'success': False,
            'error': f'保存中にエラーが発生しました: {str(e)}'
        }), 500

def generate_report_id():
    """レポートIDを生成"""
    import uuid
    return str(uuid.uuid4())[:8]

@app.route('/add_sample_reports')
def add_sample_reports():
    """サンプルレポートを追加（テスト用）"""
    try:
        import uuid
        from datetime import datetime, timedelta
        
        sample_reports = [
            {
                'id': str(uuid.uuid4())[:8],
                'name': '2024年8月新キャラガチャ分析',
                'timestamp': (datetime.now() - timedelta(days=1)).isoformat(),
                'saved_at': (datetime.now() - timedelta(days=1)).isoformat(),
                'form_data': {
                    'pickup_gacha': '1',
                    'new_character': '1',
                    'free_gacha': 'paid',
                    'gem_consumption': '300',
                    'ticket_consumption': '0',
                    'play_limit': '0',
                    'reference_count': '5',
                    'columns': ['GachaName', 'PickUpFlag', 'GemValue', 'PaidPlayCount']
                },
                'error_info': {'hasError': False}
            },
            {
                'id': str(uuid.uuid4())[:8],
                'name': 'ピックアップなしガチャ検証',
                'timestamp': (datetime.now() - timedelta(days=3)).isoformat(),
                'saved_at': (datetime.now() - timedelta(days=3)).isoformat(),
                'form_data': {
                    'pickup_gacha': '0',
                    'new_character': '0',
                    'free_gacha': 'free',
                    'gem_consumption': '0',
                    'ticket_consumption': '1',
                    'play_limit': '10',
                    'reference_count': '3',
                    'columns': ['GachaName', 'PlayLimit', 'FrameRate']
                },
                'error_info': {'hasError': False}
            },
            {
                'id': str(uuid.uuid4())[:8],
                'name': '無料ガチャ効果分析',
                'timestamp': (datetime.now() - timedelta(days=7)).isoformat(),
                'saved_at': (datetime.now() - timedelta(days=7)).isoformat(),
                'form_data': {
                    'pickup_gacha': '-1',
                    'new_character': '1',
                    'free_gacha': 'free',
                    'gem_consumption': '0',
                    'ticket_consumption': '0',
                    'play_limit': '0',
                    'reference_count': '10',
                    'columns': ['GachaName', 'FrameJasonPrize', 'NonPaidPlayCount']
                },
                'error_info': {'hasError': False}
            }
        ]
        
        if 'saved_reports' not in session:
            session['saved_reports'] = []
        
        session['saved_reports'].extend(sample_reports)
        session.modified = True
        
        return jsonify({
            'success': True,
            'message': f'{len(sample_reports)}件のサンプルレポートを追加しました',
            'count': len(sample_reports)
        })
        
    except Exception as e:
        logger.error(f"サンプルレポート追加エラー: {e}")
        return jsonify({
            'success': False,
            'error': f'サンプルレポート追加中にエラーが発生しました: {str(e)}'
        }), 500

def validate_form_data(data: Dict[str, Any]) -> Dict[str, Any]:
    """フォームデータのバリデーション"""
    try:
        errors = []
        
        # 必須項目のチェック
        required_fields = [
            'pickup_gacha', 'new_character', 'free_gacha', 
            'reference_count', 'columns'
        ]
        
        for field in required_fields:
            if field not in data or not data[field]:
                errors.append(f'{field}は必須項目です')
        
        # 数値項目のチェック
        numeric_fields = {
            'reference_count': {'min': 1, 'max': 50},
            'gem_consumption': {'min': 0},
            'ticket_consumption': {'min': 0},
            'play_limit': {'min': 0}
        }
        
        for field, constraints in numeric_fields.items():
            if field in data and data[field]:
                try:
                    value = int(data[field])
                    if 'min' in constraints and value < constraints['min']:
                        errors.append(f'{field}は{constraints["min"]}以上である必要があります')
                    if 'max' in constraints and value > constraints['max']:
                        errors.append(f'{field}は{constraints["max"]}以下である必要があります')
                except ValueError:
                    errors.append(f'{field}は数値である必要があります')
        
        # カラム選択のチェック
        if 'columns' in data:
            if isinstance(data['columns'], list):
                if len(data['columns']) == 0:
                    errors.append('表示カラムを少なくとも1つ選択してください')
            else:
                errors.append('カラム選択の形式が正しくありません')
        
        return {
            'valid': len(errors) == 0,
            'message': '; '.join(errors) if errors else 'バリデーション成功'
        }
        
    except Exception as e:
        logger.error(f"バリデーションエラー: {e}")
        return {
            'valid': False,
            'message': f'バリデーション処理エラー: {str(e)}'
        }

def query_gacha_data(form_data: Dict[str, Any]) -> Dict[str, Any]:
    """BigQueryからガチャデータを取得（Gemini類似度検索）"""
    try:
        if not bigquery_client or not gemini_client:
            return {
                'success': False,
                'error': 'BigQueryまたはGeminiクライアントが初期化されていません'
            }
        
        # Geminiで類似度検索クエリを生成
        query = generate_similarity_query_with_gemini(form_data)
        if not query:
            return {
                'success': False,
                'error': 'クエリ生成に失敗しました'
            }
        
        logger.info(f"Gemini生成クエリ: {query}")
        
        # クエリ実行
        df = bigquery_client.execute_query(query)
        
        # DataFrameを辞書形式に変換
        result_data = df.to_dict('records')
        
        return {
            'success': True,
            'data': result_data,
            'count': len(result_data),
            'query_used': query
        }
        
    except Exception as e:
        logger.error(f"BigQueryクエリエラー: {e}")
        return {
            'success': False,
            'error': f'データ取得エラー: {str(e)}'
        }

def generate_similarity_query_with_gemini(form_data: Dict[str, Any]) -> str:
    """Geminiを使用して類似度検索クエリを生成"""
    try:
        # 新キャラ含有の判定
        new_char_condition = "新キャラが含まれている" if form_data['new_character'] == '1' else "新キャラが含まれていない"
        
        # ピックアップガチャの判定
        pickup_labels = {'1': 'ピックアップガチャあり', '0': 'ピックアップガチャなし', '-1': 'ピックアップガチャ未定'}
        pickup_condition = pickup_labels.get(form_data['pickup_gacha'], 'ピックアップガチャ未定')
        
        # 無料ガチャの判定
        free_gacha_condition = form_data['free_gacha']
        
        # 消費ジェム数の取得
        gem_consumption = int(form_data.get('gem_consumption', 0))
        
        # 回数制限の取得
        play_limit = int(form_data.get('play_limit', 0))
        
        # 選択カラムの処理
        selected_columns = ', '.join(form_data['columns'])
        
        prompt = f"""
ブルーロック PWC ガチャデータベースから類似ガチャを検索するBigQueryのSELECT文を生成してください。

## 企画中のガチャ条件
- 新キャラ含有: {new_char_condition}
- 消費ジェム数: {gem_consumption}ジェム
- {pickup_condition}
- 回数制限: {play_limit}回（0は制限なし）
- 無料ガチャ有無: {free_gacha_condition}

## 重み付け（重要度順）
1. **優先度1（最重要）**: 新キャラ含有の一致 - FrameJasonPrizeカラムに新キャラ情報が含まれているかで判定
2. **優先度2**: ジェム数の近似値 - GemValueカラムで±30%の範囲で類似度計算
3. **優先度3**: ピックアップフラグの一致 - PickUpFlagカラムで判定
4. **優先度4**: 回数制限の近似値 - PlayLimitカラムで±50%の範囲で類似度計算

## 類似度スコア計算ルール
- 新キャラ含有一致: +100ポイント
- ジェム数近似度: +50ポイント（完全一致）〜+20ポイント（30%差）
- ピックアップフラグ一致: +30ポイント
- 回数制限近似度: +20ポイント（完全一致）〜+5ポイント（50%差）

## 無料ガチャフィルター
- free: GemValue = 0 AND PointValue = 0
- paid: GemValue > 0 OR PointValue > 0
- undecided: 制限なし

## テーブル情報
- テーブル: `{GCPConfig.PROJECT_ID}.{GCPConfig.BIGQUERY_DATASET_ID}.{GCPConfig.BIGQUERY_TABLE_ID}`
- 選択カラム: {selected_columns}

## 要求事項
1. similarity_scoreカラムを追加して類似度を数値で表示
2. similarity_score DESC, GachaStartAt DESC の順でソート
3. 最大{form_data['reference_count']}件取得
4. 新キャラ判定はFrameJasonPrizeカラムのJSON内容を解析（新キャラの場合は通常"new"や"新"などの文字が含まれる）

**SQLクエリのみを出力してください。説明文は不要です。**
        """
        
        logger.info("Geminiにクエリ生成を依頼中...")
        generated_query = gemini_client.generate_content(prompt)
        
        # クエリの前後の不要な文字を除去
        cleaned_query = clean_generated_query(generated_query)
        
        # 基本的なバリデーション
        if not validate_generated_query(cleaned_query):
            logger.error("生成されたクエリが無効です")
            return None
        
        return cleaned_query
        
    except Exception as e:
        logger.error(f"Geminiクエリ生成エラー: {e}")
        return None

def clean_generated_query(query: str) -> str:
    """生成されたクエリをクリーンアップ"""
    if not query:
        return ""
    
    # 前後の空白を除去
    query = query.strip()
    
    # マークダウンのコードブロックを除去
    if query.startswith('```sql'):
        query = query[6:]
    elif query.startswith('```'):
        query = query[3:]
    
    if query.endswith('```'):
        query = query[:-3]
    
    # 前後の空白を再度除去
    query = query.strip()
    
    return query

def validate_generated_query(query: str) -> bool:
    """生成されたクエリの基本バリデーション"""
    if not query:
        return False
    
    # 基本的なSQLキーワードの存在確認
    query_upper = query.upper()
    
    # 必須キーワードの確認
    required_keywords = ['SELECT', 'FROM']
    for keyword in required_keywords:
        if keyword not in query_upper:
            logger.error(f"必須キーワード '{keyword}' が見つかりません")
            return False
    
    # 危険なキーワードの確認
    dangerous_keywords = ['DROP', 'DELETE', 'INSERT', 'UPDATE', 'CREATE', 'ALTER']
    for keyword in dangerous_keywords:
        if keyword in query_upper:
            logger.error(f"危険なキーワード '{keyword}' が検出されました")
            return False
    
    # テーブル名の確認
    expected_table = f"{GCPConfig.PROJECT_ID}.{GCPConfig.BIGQUERY_DATASET_ID}.{GCPConfig.BIGQUERY_TABLE_ID}"
    if expected_table not in query:
        logger.error("期待されるテーブル名が見つかりません")
        return False
    
    return True

def analyze_with_gemini(form_data: Dict[str, Any], query_data: List[Dict]) -> str:
    """Geminiを使用してデータ分析"""
    try:
        if not gemini_client:
            return "Geminiクライアントが利用できません"
        
        # 分析用プロンプトの構築
        prompt = build_analysis_prompt(form_data, query_data)
        
        # Geminiで分析実行
        analysis_result = gemini_client.generate_content(prompt)
        
        return analysis_result
        
    except Exception as e:
        logger.error(f"Gemini分析エラー: {e}")
        return f"AI分析中にエラーが発生しました: {str(e)}"

def build_analysis_prompt(form_data: Dict[str, Any], query_data: List[Dict]) -> str:
    """Gemini用の分析プロンプトを構築"""
    prompt = f"""
    ブルーロック PWC ガチャ分析レポート作成

    ## 計画中のガチャ情報
    - ピックアップガチャ: {get_pickup_label(form_data['pickup_gacha'])}
    - 新キャラ含有: {get_new_char_label(form_data['new_character'])}
    - 無料ガチャ有無: {form_data['free_gacha']}
    - 消費ジェム数: {form_data.get('gem_consumption', '0')}
    - チケット消費数: {form_data.get('ticket_consumption', '0')}
    - 回数制限: {form_data.get('play_limit', '0')}

    ## 類似度検索結果（{len(query_data)}件）
    以下のデータは類似度スコア順にソートされた過去のガチャデータです。
    similarity_scoreが高いほど、計画中のガチャとの類似度が高いことを示します。

    重み付け基準:
    1. 新キャラ含有の一致（最重要）
    2. ジェム数の近似値
    3. ピックアップフラグの一致
    4. 回数制限の近似値

    {json.dumps(query_data, ensure_ascii=False, indent=2)}

    ## 分析依頼
    上記の計画中のガチャ情報と類似度検索結果を基に、以下の観点で分析してください：

    1. **類似度分析**: 
       - 最も類似度の高いガチャ（similarity_score上位）との比較
       - 計画中のガチャの特徴と過去データの傾向分析
       - 類似度スコアの分布から見る計画の妥当性

    2. **パフォーマンス予測**: 
       - 類似ガチャの課金回転数（PaidPlayCount）から予想される収益性
       - ジェム消費パターン（GemValue, TotalGemValue）の分析
       - プレイヤー層別の反応予測（TotalPlayHigh, Middle, Low, Zero）

    3. **リスク要因**: 
       - 類似ガチャで見られた問題点や低パフォーマンス要因
       - 新キャラ含有による影響度分析
       - 回数制限設定による収益への影響

    4. **推奨事項**: 
       - 類似度の高いガチャの成功要因を踏まえた具体的提案
       - ジェム数や回数制限の最適化案
       - 想定される課題への対策

    分析結果は日本語で、運営チームが意思決定に活用できる具体的で実用的な内容で回答してください。
    数値データがある場合は具体的に言及してください。
    """
    
    return prompt

def get_pickup_label(value: str) -> str:
    """ピックアップガチャの値をラベルに変換"""
    labels = {'1': 'あり', '0': 'なし', '-1': '未定'}
    return labels.get(value, '不明')

def get_new_char_label(value: str) -> str:
    """新キャラ含有の値をラベルに変換"""
    labels = {'1': 'あり', '0': 'なし'}
    return labels.get(value, '不明')

@app.errorhandler(404)
def not_found(error):
    """404エラーハンドラー"""
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    """500エラーハンドラー"""
    logger.error(f"内部サーバーエラー: {error}")
    return render_template('500.html'), 500

if __name__ == '__main__':
    # クライアント初期化
    if initialize_clients():
        logger.info("アプリケーション開始")
        app.run(debug=True, host='0.0.0.0', port=8081)
    else:
        logger.error("クライアント初期化に失敗しました。アプリケーションを終了します。")
        exit(1) 