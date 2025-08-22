from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_cors import CORS
import json
import logging
import numpy as np
from datetime import datetime
from typing import Dict, List, Any, Optional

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
            'data': result_data,
            'redirect': '/results',
            'analysis_data': result_data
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

@app.route('/test_connection')
def test_connection():
    """BigQuery接続とテーブル接続をテスト"""
    try:
        if not bigquery_client:
            return jsonify({
                'success': False,
                'error': 'BigQueryクライアントが初期化されていません'
            }), 500
        
        # 基本接続テスト
        basic_test = bigquery_client.test_connection()
        
        # 全テーブルの接続テスト
        tables_test = bigquery_client.test_tables_connection()
        
        # プロジェクト情報
        project_info = bigquery_client.get_project_info()
        
        return jsonify({
            'success': True,
            'basic_connection': basic_test,
            'tables_connection': tables_test,
            'project_info': project_info
        })
        
    except Exception as e:
        logger.error(f"接続テストエラー: {e}")
        return jsonify({
            'success': False,
            'error': f'接続テスト中にエラーが発生しました: {str(e)}'
        }), 500

@app.route('/get_table_schema/<table_name>')
def get_table_schema(table_name):
    """指定されたテーブルのスキーマ情報を取得"""
    try:
        if not bigquery_client:
            return jsonify({
                'success': False,
                'error': 'BigQueryクライアントが初期化されていません'
            }), 500
        
        # テーブルスキーマを取得
        schema_info = bigquery_client.get_table_schema(table_name)
        
        return jsonify({
            'success': True,
            'table_name': table_name,
            'schema': schema_info
        })
        
    except Exception as e:
        logger.error(f"スキーマ取得エラー: {e}")
        return jsonify({
            'success': False,
            'error': f'スキーマ取得中にエラーが発生しました: {str(e)}'
        }), 500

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
                    'columns': ['GachaName', 'NonPaidPlayCount']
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

@app.route('/test_gemini_connection')
def test_gemini_connection():
    """Gemini APIの接続テスト"""
    try:
        # Gemini接続テスト
        test_result = gemini_client.test_connection()
        
        if test_result:
            return jsonify({
                'success': True,
                'message': 'Gemini API接続テストが成功しました',
                'model_info': gemini_client.get_model_info()
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Gemini API接続テストが失敗しました'
            }), 500
            
    except Exception as e:
        logger.error(f"Gemini接続テストエラー: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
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

def call_gemini_with_retry(prompt: str, max_retries: int = 3) -> Optional[str]:
    """
    Gemini APIをリトライ機能付きで呼び出し
    
    Args:
        prompt: プロンプト
        max_retries: 最大リトライ回数
        
    Returns:
        Optional[str]: 生成されたSQLクエリ、失敗時はNone
    """
    for attempt in range(max_retries):
        try:
            logger.info(f"Gemini API呼び出し試行 {attempt + 1}/{max_retries}")
            
            # Gemini API呼び出し
            generated_query = gemini_client.generate_content(prompt)
            
            if generated_query:
                logger.info("Gemini API呼び出しが成功しました")
                return generated_query
            else:
                logger.warning(f"試行 {attempt + 1} でレスポンスが空でした")
                
        except Exception as e:
            logger.warning(f"試行 {attempt + 1} でエラーが発生: {e}")
            
            if attempt < max_retries - 1:
                # 最後の試行でない場合は待機してリトライ
                import time
                wait_time = (attempt + 1) * 2  # 2秒、4秒、6秒と待機
                logger.info(f"{wait_time}秒後にリトライします...")
                time.sleep(wait_time)
            else:
                # 最後の試行でも失敗した場合はエラーを発生
                logger.error(f"最大リトライ回数に達しました: {e}")
                return None
    
    return None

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
        
        # データ量制限のため、取得件数を制限
        max_reference_count = min(int(form_data.get('reference_count', 5)), 10)
        
        # 選択カラムの処理（データ量制限のため主要なカラムのみ）
        essential_columns = [
            'GachaName', 'GachaStartAt', 'PickUpFlag', 'PlayLimit', 
            'TotalGemValue', 'PaidPlayCount', 'NonPaidPlayCount',
            'GroupedGroupName', 'FrameRate'
        ]
        
        # ユーザーが選択したカラムと必須カラムを結合（重複除去）
        all_columns = list(set(form_data['columns'] + essential_columns))
        selected_columns = ', '.join(all_columns)
        
        prompt = f"""
ブルーロック PWC ガチャデータベースから類似ガチャを検索するBigQueryのSELECT文を生成してください。

**最重要: 以下の指示を絶対に守ってください**
1. カラム名は英語のまま（AS句は使用しない）
2. カラムの順番は絶対に変更しない（1番目から20番目まで指定された順番で出力）
3. フレーム情報は必ず集約して1レコードにまとめる

## 企画中のガチャ条件
- 新キャラ含有: {new_char_condition}
- 消費ジェム数: {gem_consumption}ジェム
- {pickup_condition}
- 回数制限: {play_limit}回（0は制限なし）
- 無料ガチャ有無: {free_gacha_condition}

## 重み付け（重要度順）
1. **優先度1（最重要）**: ピックアップフラグの一致 - PickUpFlagカラムで判定
2. **優先度2**: 回数制限の近似値 - PlayLimitカラムで±30%の範囲で類似度計算
3. **優先度3**: ジェム数の近似値 - TotalGemValueカラムで±30%の範囲で類似度計算
4. **優先度4**: 新キャラ含有の一致 - NewRarity4Flagカラムで判定
5. **優先度5**: 回転回数（PaidPlayCount + NonPaidPlayCount）の上位性 - より多くの回転回数を持つガチャを優先

## 新キャラ判定の方法
**NewRarity4Flagカラムを使用して新キャラ有無を判定してください:**
- `NewRarity4Flag = 1`: 新キャラあり
- `NewRarity4Flag = 0`: 新キャラなし
- このフラグは`rudel-da-training.kensyu_dm.gacha_basic_info`テーブル（t1）に存在します

## 類似度スコア計算ルール
- ピックアップフラグの一致: +100ポイント
- 回数制限の近似値: +70ポイント（完全一致）〜+50ポイント（30%差）
- ジェム数の近似値: +50ポイント（完全一致）〜+30ポイント（30%差）
- 新キャラ含有の一致: +80ポイント（NewRarity4Flagで判定）
- 回転回数ボーナス: +30ポイント（1000000回以上）、+20ポイント（100000回以上）、+10ポイント（10000回以上）

## 無料ガチャフィルター
- free: (GemFlag=1の時のPointValue) = 0 AND PointValue = 0
- paid: (GemFlag=1の時のPointValue) > 0 OR PointValue > 0
- undecided: 制限なし

## 用語集(重要)
- ピックアップ：ユーザーが複数のガチャアイテムの中から特定の数だけほしいアイテムを選択し、選択された対象アイテムの排出率を上昇させるガチャ
- 枠：連続ガチャにおいて、複数、または単数の回転数をまとめて一つのグループとしたもの。複数ある回転数の特性を段階に分けて分類する上での最初の分類。
- フレーム：連続ガチャにおける枠の次の段階の分類。一つのフレームごとにフレーム内の総合排出率、また、排出するアイテムが割り振られている。

## テーブル構造（重要）
### 基本情報テーブル: `{GCPConfig.BIGQUERY_TABLE_BASIC_INFO}` (t1)
- mGachaCategoryId (int): ガチャID （t2とt3の結合キー）
- GachaName (str): ガチャ名
- GachaStartAt (date): ガチャ開始日
- GachaEndAt (date): ガチャ終了日
- PlayLimit (int): ガチャを回す回数制限（0は制限なし）
- PickUpFlag (int): ピックアップフラグ（1: ピックアップあり, 0: ピックアップなし, -1: ピックアップ未定）
- NewRarity4Flag (int): 新キャラ含有フラグ（1: 新キャラあり, 0: 新キャラなし）
- GachaRenzokuCount (int): ガチャ連続数（1: 連続なしの単発ガチャ, 連続アリの場合は、連続数が格納されている）

### ジェム・プレイ回数テーブル: `{GCPConfig.BIGQUERY_TABLE_GEM_PLAY_COUNT}` (t2)
- mGachaCategoryId (int): ガチャID（t1とt2の結合キー）
- GemFlag (int): ジェムフラグ（1: ジェムあり, 0: ジェム以外の素材）
- PointName (str): その他消費素材（ジェム以外のゲーム内通貨の名前）
- PointValue (int): 消費ポイント数（ジェム以外のゲーム内通貨の値段）
- PaidPlayCount (float): 1日の平均回転数（課金者）
- NonPaidPlayCount (float): 1日の平均回転数（無課金者）
- TotalGemValue (int): 日平均ジェム売上数（GemFlag=1の時にPointValueから取得）
- TotalPlayHigh (float): 課金者層割合（上位10%以上）
- TotalPlayMiddle (float): 中課金者層割合（上位10%未満20%以上）
- TotalPlayLow (float): 低課金者層割合（上位60%未満）
- TotalPlayZero (float): 無課金者層割合（課金額0）
- GachaRenzokuCount (int): ガチャ連続数（1: 連続なしの単発ガチャ, 連続アリの場合は、連続数が格納されている）

### グループ・排出率テーブル: `{GCPConfig.BIGQUERY_TABLE_GROUP_RATE}` (t3)
- mGachaCategoryId (int): ガチャID（t1とt3の結合キー）
- GroupedGroupName (str): 表記がばらついているGroupNameを、枠の特性に基づいて15種類にグルーピングされたグループの名前
- GroupName (str): ユーザーに表示される通常枠、特別枠等の名前（実際の表示用）
- FrameId (int): フレームID
- FrameRate (int): フレームの総合排出率
- FrameCount (int): フレームに入っているアイテム・キャラの数
- FramePickUpLimit (int): ピックアップガチャにおいて、ユーザーが選択できる上限数

## テーブル結合ルール
- t1 (基本情報) ←→ t2 (ジェム・プレイ回数): mGachaCategoryId
- t1 (基本情報) ←→ t3 (グループ・排出率): mGachaCategoryId
- 必ず3つのテーブルを結合すること
- t1,t2に関しては、連続ガチャは一つのレコードとして扱われているが（例：11連ガチャの場合は、1レコード分ある）、t3のみ連続ガチャは複数のレコードとして扱われている（例：11連ガチャの場合は、フレームごとにカテゴライズされたレコードがある）

## テーブル名の指定ルール（重要）
**必ず完全修飾名を使用してください：**
- 基本情報テーブル: `rudel-da-training.kensyu_dm.gacha_basic_info`
- ジェム・プレイ回数テーブル: `rudel-da-training.kensyu_dm.gacha_gem_play_count`
- グループ・排出率テーブル: `rudel-da-training.kensyu_dm.gacha_group_rate`

**短縮名（gacha_basic_info等）は使用しないでください。**

## カラム参照ルール
- GachaName, GachaStartAt, GachaEndAt, PlayLimit, PickUpFlag, NewRarity4Flag, GachaRenzokuCount → t1テーブル
- GemFlag, PointName, PointValue, TotalGemValue, PaidPlayCount, NonPaidPlayCount, TotalPlayHigh, TotalPlayMiddle, TotalPlayLow, TotalPlayZero → t2テーブル
- FrameId, FrameRate, FrameCount, FramePickUpLimit → t3テーブル（集約して使用）

## 重要: 「枠名」選択時の処理
**ユーザーが「枠名」を選択した場合:**
- クエリ内では`GroupedGroupName`を参照してデータを取得
- 出力では`GroupName`を表示（より分かりやすい枠名）
- これにより、標準化された枠分類で検索しつつ、ユーザーには分かりやすい枠名を表示
- **クエリ例**: `STRING_AGG(t3.GroupedGroupName, ', ') as all_grouped_frames, STRING_AGG(t3.GroupName, ', ') as all_frames`

## 重要: フレーム情報の型変換
**フレーム情報を集約する際は、必ず文字列型に変換してください:**
- `FrameId` (INT64) → `CAST(t3.FrameId AS STRING)`
- `FrameRate` (INT64) → `CAST(t3.FrameRate AS STRING)`
- `FrameCount` (INT64) → `CAST(t3.FrameCount AS STRING)`
- `FramePickUpLimit` (INT64) → `CAST(t3.FramePickUpLimit AS STRING)`

**理由**: `STRING_AGG`関数は文字列型の引数のみを受け付けます

## 重要: カラム名の注意点
- 結合キー: `mGachaCategoryId` (大文字のI、小文字のdではない)
- ジェム消費数: `GemFlag = 1`の時の`PointValue` (t2テーブル)
- **注意**: `GemValue`カラムは存在しないため、`GemFlag`と`PointValue`の組み合わせでジェム消費数を判定

```

## 重要: フレーム情報の集約（最重要）
**t3テーブル（グループ・排出率）は連続ガチャでフレームごとにレコードが分かれているため、以下の集約処理が必要です：**

### 集約処理の方法
1. **GROUP BY**: `mGachaCategoryId`でグループ化
2. **フレーム情報の集約**:
   - `STRING_AGG(t3.GroupName, ', ')` - フレーム名をカンマ区切りで結合
   - `ARRAY_AGG(t3.FrameRate)` - フレーム排出率を配列で集約
   - `AVG(t3.FrameRate)` - 平均排出率
   - `SUM(t3.FrameCount)` - 総フレーム数
3. **回転回数での並び替え**: `(PaidPlayCount + NonPaidPlayCount) DESC`で上位のガチャを優先（固定閾値：10000000回以上、100000回以上、80000回以上）

### 相関サブクエリの制約
**BigQueryでは相関サブクエリが使用できません。以下の方法を使用してください：**
1. **CASE文**: 直接的な条件判定
2. **LEFT JOIN + UNNEST**: 配列を展開してJOIN
3. **ARRAY関数**: 配列内の要素を直接アクセス

## 要求事項
1. similarity_scoreカラムを追加して類似度を数値で表示
2. **回転回数（PaidPlayCount + NonPaidPlayCount）で上位のガチャを優先**して類似度スコアを計算
3. similarity_score DESC, (t2.PaidPlayCount + t2.NonPaidPlayCount) DESC, t1.GachaStartAt DESC の順でソート
4. 最大{max_reference_count}件取得
5. **指定された順番とカラム名で出力すること**（以下の順番で固定）
6. テーブルエイリアスを正しく使用すること
7. **t3テーブルのフレーム情報は必ず集約して1レコードにまとめること**

### 出力カラムの順番と名前（固定・絶対に守ること）
**以下の順番とカラム名でSELECT文を作成してください。順番を変更してはいけません。**

1. GachaName
2. GachaStartAt
3. GachaEndAt
4. PlayLimit
5. PickUpFlag
6. NewRarity4Flag
7. GachaRenzokuCount
8. GemFlag
9. PointName
10. PointValue
11. PaidPlayCount
12. NonPaidPlayCount
13. TotalGemValue
14. TotalPlayHigh
15. TotalPlayMiddle
16. TotalPlayLow
17. TotalPlayZero
18. STRING_AGG(CAST(t3.FrameId AS STRING), ', ') AS FrameId
19. STRING_AGG(CAST(t3.FrameRate AS STRING), ', ') AS FrameRate
20. STRING_AGG(CAST(t3.FrameCount AS STRING), ', ') AS FrameCount
21. STRING_AGG(CAST(t3.FramePickUpLimit AS STRING), ', ') AS FramePickUpLimit

## クエリ構造の制約（重要）
**以下の構造を使用してください（フレーム情報の集約と回転回数での並び替えを含む）：**
```sql
-- 正しい構造例（フレーム情報集約版・指定順番・英語カラム名）
SELECT 
    t1.GachaName,
    t1.GachaStartAt,
    t1.GachaEndAt,
    t1.PlayLimit,
    t1.PickUpFlag,
    t1.NewRarity4Flag,
    t1.GachaRenzokuCount,
    t2.GemFlag,
    t2.PointName,
    t2.PointValue,
    t2.PaidPlayCount,
    t2.NonPaidPlayCount,
    t2.TotalGemValue,
    t2.TotalPlayHigh,
    t2.TotalPlayMiddle,
    t2.TotalPlayLow,
    t2.TotalPlayZero,
    STRING_AGG(CAST(t3.FrameId AS STRING), ', ') AS FrameId,
    STRING_AGG(CAST(t3.FrameRate AS STRING), ', ') AS FrameRate,
    STRING_AGG(CAST(t3.FrameCount AS STRING), ', ') AS FrameCount,
    STRING_AGG(CAST(t3.FramePickUpLimit AS STRING), ', ') AS FramePickUpLimit,
    CASE 
        WHEN t1.PickUpFlag = {form_data['pickup_gacha']} THEN 100
        ELSE 0 
    END +
    CASE 
        WHEN ABS(t1.PlayLimit - {form_data['play_limit']}) / GREATEST({form_data['play_limit']}, 1) <= 0.3
        THEN 70 - ABS(t1.PlayLimit - {form_data['play_limit']}) / GREATEST({form_data['play_limit']}, 1) * 20
        ELSE 0 
    END +
    CASE 
        WHEN ABS(CASE WHEN t2.GemFlag = 1 THEN t2.PointValue ELSE 0 END - {form_data['gem_consumption']}) / GREATEST({form_data['gem_consumption']}, 1) <= 0.3
        THEN 50 - ABS(CASE WHEN t2.GemFlag = 1 THEN t2.PointValue ELSE 0 END - {form_data['gem_consumption']}) / GREATEST({form_data['gem_consumption']}, 1) * 20
        ELSE 0 
    END +
    CASE 
        WHEN t1.NewRarity4Flag = {form_data['new_character']} THEN 80
        ELSE 0 
    END +
    CASE 
        WHEN (t2.PaidPlayCount + t2.NonPaidPlayCount) >= 1000 THEN 30
        WHEN (t2.PaidPlayCount + t2.NonPaidPlayCount) >= 500 THEN 20
        WHEN (t2.PaidPlayCount + t2.NonPaidPlayCount) >= 100 THEN 10
        ELSE 0 
    END AS similarity_score
FROM `{GCPConfig.BIGQUERY_TABLE_BASIC_INFO}` AS t1
INNER JOIN `{GCPConfig.BIGQUERY_TABLE_GEM_PLAY_COUNT}` AS t2 
    ON t1.mGachaCategoryId = t2.mGachaCategoryId
INNER JOIN `{GCPConfig.BIGQUERY_TABLE_GROUP_RATE}` AS t3 
    ON t1.mGachaCategoryId = t3.mGachaCategoryId
WHERE 
    CASE 
        WHEN '{form_data['free_gacha']}' = 'free' THEN (CASE WHEN t2.GemFlag = 1 THEN t2.PointValue ELSE 0 END = 0 AND t2.PointValue = 0)
        WHEN '{form_data['free_gacha']}' = 'paid' THEN (CASE WHEN t2.GemFlag = 1 THEN t2.PointValue ELSE 0 END > 0 OR t2.PointValue > 0)
        ELSE TRUE
    END
GROUP BY 
    t1.mGachaCategoryId, t1.GachaName, t1.GachaStartAt, t1.GachaEndAt, t1.PlayLimit, t1.PickUpFlag, t1.NewRarity4Flag, t1.GachaRenzokuCount,
    t2.GemFlag, t2.PointName, t2.PointValue, t2.TotalGemValue, t2.PaidPlayCount, t2.NonPaidPlayCount,
    t2.TotalPlayHigh, t2.TotalPlayMiddle, t2.TotalPlayLow, t2.TotalPlayZero
ORDER BY 
    similarity_score DESC, 
    (t2.PaidPlayCount + t2.NonPaidPlayCount) DESC, 
    t1.GachaStartAt DESC
LIMIT {form_data['reference_count']}
```

## BigQuery関数制約（重要）
**使用可能な関数のみを使用してください：**
- **論理演算**: `AND`, `OR`, `NOT` (演算子)
- **集計関数**: `MAX`, `MIN`, `SUM`, `AVG`, `COUNT`, `STRING_AGG`, `ARRAY_AGG`
- **条件分岐**: `CASE WHEN ... THEN ... ELSE ... END`
- **配列関数**: `ARRAY_LENGTH`, `UNNEST`, `OFFSET`
- **文字列関数**: `LIKE`, `CONCAT`, `SUBSTR`
- **数値関数**: `ABS`, `ROUND`, `CAST`
- **集約関数**: `GROUP BY`を使用した集約処理

**使用不可の関数:**
- `BOOL_OR` ❌ (存在しない)
- `BOOL_AND` ❌ (存在しない)
- `JSON_EXTRACT_SCALAR` ❌ (ARRAY<STRUCT>型には使用不可)

**重要: SQLクエリのみを出力してください。説明文、コメント、マークダウン記号は一切含めないでください。**

**特に重要な点:**
- テーブル名は必ず完全修飾名（`rudel-da-training.kensyu_dm.テーブル名`）を使用
- 短縮名（`テーブル名`のみ）は使用しない
- プロジェクトID、データセットID、テーブルIDを全て含める
- **t3テーブルのフレーム情報は必ずGROUP BYで集約して1レコードにまとめること**
- **回転回数（PaidPlayCount + NonPaidPlayCount）を考慮した類似度計算と並び替えを行うこと**
- **カラム名は英語のまま（AS句は使用しない）**
- **カラムの順番は絶対に変更しないこと（1番目から20番目まで指定された順番で出力）**
        """
        
        logger.info("Geminiにクエリ生成を依頼中...")
        
        # リトライ機能付きでGemini APIを呼び出し
        generated_query = call_gemini_with_retry(prompt)
        
        if generated_query is None:
            logger.error("Gemini APIの呼び出しに失敗しました")
            return None
        
        # 生成されたクエリの内容をログ出力
        logger.info(f"Gemini生成クエリ（生）: {generated_query}")
        
        # クエリの前後の不要な文字を除去
        cleaned_query = clean_generated_query(generated_query)
        logger.info(f"Gemini生成クエリ（クリーン後）: {cleaned_query}")
        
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
    
    # 存在しない関数の確認
    invalid_functions = ['BOOL_OR', 'BOOL_AND', 'JSON_EXTRACT_SCALAR']
    for func in invalid_functions:
        if func in query_upper:
            logger.error(f"使用不可の関数 '{func}' が検出されました")
            logger.error(f"この関数はBigQueryに存在しません")
            return False
    
    # 相関サブクエリの確認
    correlated_patterns = ['EXISTS(', 'IN (', 'NOT IN (', '> ANY(', '< ALL(']
    for pattern in correlated_patterns:
        if pattern in query_upper:
            logger.error(f"相関サブクエリの可能性: '{pattern}' が検出されました")
            logger.error(f"BigQueryでは相関サブクエリが使用できません")
            return False
    
    # テーブル名の確認（いずれかのテーブルが含まれているかチェック）
    expected_tables = [
        f"{GCPConfig.PROJECT_ID}.{GCPConfig.BIGQUERY_DATASET_ID}.{GCPConfig.BIGQUERY_TABLE_BASIC_INFO}",
        f"{GCPConfig.PROJECT_ID}.{GCPConfig.BIGQUERY_DATASET_ID}.{GCPConfig.BIGQUERY_TABLE_GEM_PLAY_COUNT}",
        f"{GCPConfig.PROJECT_ID}.{GCPConfig.BIGQUERY_DATASET_ID}.{GCPConfig.BIGQUERY_TABLE_GROUP_RATE}"
    ]
    
    # 各テーブルの存在確認
    found_tables = []
    for table in expected_tables:
        if table in query:
            found_tables.append(table)
    
    if not found_tables:
        logger.error("期待されるテーブル名が見つかりません")
        logger.error(f"期待されるテーブル: {expected_tables}")
        logger.error(f"実際のクエリ: {query[:200]}...")  # 最初の200文字を表示
        return False
    
    logger.info(f"見つかったテーブル: {found_tables}")
    return True

def analyze_with_gemini(form_data: Dict[str, Any], query_data: List[Dict]) -> str:
    """Geminiを使用してデータ分析"""
    try:
        if not gemini_client:
            return "Geminiクライアントが利用できません"
        
        # データの事前処理（JSONシリアライゼーション可能な形式に変換）
        processed_data = preprocess_data_for_analysis(query_data)
        
        # 分析用プロンプトの構築
        prompt = build_analysis_prompt(form_data, processed_data)
        
        # Geminiで分析実行
        analysis_result = gemini_client.generate_content(prompt)
        
        return analysis_result
        
    except Exception as e:
        logger.error(f"Gemini分析エラー: {e}")
        return f"AI分析中にエラーが発生しました: {str(e)}"

def preprocess_data_for_analysis(data: List[Dict]) -> List[Dict]:
    """分析用データの事前処理（JSONシリアライゼーション可能な形式に変換）"""
    try:
        processed_data = []
        
        # データ量制限のため、最大10件まで
        max_items = min(len(data), 10)
        limited_data = data[:max_items]
        
        logger.info(f"データ量制限: {len(data)}件 → {max_items}件")
        
        for item in limited_data:
            processed_item = {}
            for key, value in item.items():
                # 各値の型をチェックして適切に変換
                if hasattr(value, 'isoformat'):
                    # Timestamp型やDate型の場合
                    processed_item[key] = value.isoformat()
                elif isinstance(value, (np.integer, np.floating)):
                    # NumPyの数値型の場合
                    processed_item[key] = value.item()
                elif isinstance(value, np.ndarray):
                    # NumPy配列の場合
                    processed_item[key] = value.tolist()
                else:
                    # その他の場合はそのまま
                    processed_item[key] = value
            
            processed_data.append(processed_item)
        
        logger.info("データの事前処理が完了しました")
        return processed_data
        
    except Exception as e:
        logger.error(f"データの事前処理中にエラーが発生しました: {e}")
        return data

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
    1. ピックアップフラグの一致（最重要）
    2. 回数制限の近似値
    3. ジェム数の近似値
    4. 新キャラ含有の一致

    **データ概要（詳細は省略）:**
    - 最高類似度スコア: {max([item.get('similarity_score', 0) for item in query_data])}
    - 平均類似度スコア: {sum([item.get('similarity_score', 0) for item in query_data]) / len(query_data):.1f}
    - 類似度分布: {len([item for item in query_data if item.get('similarity_score', 0) >= 100])}件（高類似度）

    ## 分析依頼
上記の計画中のガチャ情報と類似度検索結果を基に、以下の形式で分析してください。

**最重要**: 説明文や挨拶文は一切含めず必ず以下のJSON形式で出力してください。説明文、挨拶文、マークダウン記号は一切含めないでください。

```json
{{
    "ai_analysis_summary": "計画中のガチャの全体像と主要な洞察を簡潔にまとめた500字以内のサマリー。類似度の高い過去データとの比較、全体的な傾向、主要な成功要因や注意点を含める",
    "similarity_analysis": "最も類似度の高いガチャとの比較、計画中のガチャの特徴と過去データの傾向分析、類似度スコアの分布から見る計画の妥当性を150字以内で説明",
    "performance_prediction": "類似ガチャの課金回転数から予想される収益性、ジェム消費パターンの分析、プレイヤー層別の反応予測を150字以内で説明",
    "risk_factors": "類似ガチャで見られた問題点や低パフォーマンス要因、新キャラ含有による影響度分析、回数制限設定による収益への影響を150字以内で説明",
    "recommendations": "類似度の高いガチャの成功要因を踏まえた具体的提案、ジェム数や回数制限の最適化案、想定される課題への対策を150字以内で説明"
}}
```

**重要**: 
- 必ず上記のJSON形式で出力してください
- マークダウンのコードブロック記号（```json```）は含めないでください（重要）
- 各セクションは指定された文字数制限を厳守してください
- 説明文、挨拶文、マークダウン記号（---）は一切含めないでください
- 分析結果は日本語で、運営チームが意思決定に活用できる具体的で実用的な内容で回答してください
- 数値データがある場合は具体的に言及してください
- JSONの構文エラーがないよう、適切にエスケープしてください
- 純粋なJSONオブジェクトのみを出力してください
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