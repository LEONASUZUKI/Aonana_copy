// ブルーロック PWC ガチャ分析アプリ - フォーム制御スクリプト

document.addEventListener('DOMContentLoaded', function() {
    // DOM要素の取得
    const freeGachaRadios = document.querySelectorAll('input[name="free_gacha"]');
    const resourceConsumption = document.getElementById('resource_consumption');
    const gemConsumption = document.getElementById('gem_consumption');
    const ticketConsumption = document.getElementById('ticket_consumption');
    const selectAllBtn = document.getElementById('selectAllColumns');
    const deselectAllBtn = document.getElementById('deselectAllColumns');
    const columnCheckboxes = document.querySelectorAll('input[name="columns"]');
    const form = document.getElementById('gachaAnalysisForm');

    // 初期化
    init();

    function init() {
        // 無料ガチャ有無の初期状態を設定
        updateResourceConsumptionVisibility();
        
        // イベントリスナーの設定
        setupEventListeners();
        
        // フォームバリデーションの初期化
        initFormValidation();
        
        console.log('フォーム初期化完了');
    }

    function setupEventListeners() {
        // 無料ガチャ有無の変更イベント
        freeGachaRadios.forEach(radio => {
            radio.addEventListener('change', updateResourceConsumptionVisibility);
        });

        // カラム選択ボタンのイベント
        selectAllBtn.addEventListener('click', selectAllColumns);
        deselectAllBtn.addEventListener('click', deselectAllColumns);

        // フォーム送信イベント
        form.addEventListener('submit', handleFormSubmit);

        // リアルタイムバリデーション
        const requiredInputs = form.querySelectorAll('input[required]');
        requiredInputs.forEach(input => {
            input.addEventListener('blur', validateInput);
            input.addEventListener('input', clearValidationError);
        });
    }

    // 無料ガチャ有無に応じた消費リソース入力の表示/非表示制御
    function updateResourceConsumptionVisibility() {
        const selectedValue = document.querySelector('input[name="free_gacha"]:checked')?.value;
        
        if (selectedValue === 'free') {
            // 無料の場合：消費リソース入力を無効化
            resourceConsumption.classList.add('disabled');
            gemConsumption.disabled = true;
            ticketConsumption.disabled = true;
            gemConsumption.value = '0';
            ticketConsumption.value = '0';
            
            // 視覚的フィードバック
            resourceConsumption.style.opacity = '0.5';
            resourceConsumption.style.pointerEvents = 'none';
            
        } else {
            // 有料または未定の場合：消費リソース入力を有効化
            resourceConsumption.classList.remove('disabled');
            gemConsumption.disabled = false;
            ticketConsumption.disabled = false;
            
            // 視覚的フィードバック
            resourceConsumption.style.opacity = '1';
            resourceConsumption.style.pointerEvents = 'auto';
        }
        
        console.log(`消費リソース入力状態更新: ${selectedValue}`);
    }

    // 全カラム選択
    function selectAllColumns() {
        columnCheckboxes.forEach(checkbox => {
            checkbox.checked = true;
        });
        
        // 視覚的フィードバック
        selectAllBtn.classList.add('btn-primary');
        selectAllBtn.classList.remove('btn-outline-primary');
        
        setTimeout(() => {
            selectAllBtn.classList.remove('btn-primary');
            selectAllBtn.classList.add('btn-outline-primary');
        }, 200);
        
        console.log('全カラム選択完了');
    }

    // 全カラム選択解除
    function deselectAllColumns() {
        columnCheckboxes.forEach(checkbox => {
            checkbox.checked = false;
        });
        
        // 視覚的フィードバック
        deselectAllBtn.classList.add('btn-secondary');
        deselectAllBtn.classList.remove('btn-outline-secondary');
        
        setTimeout(() => {
            deselectAllBtn.classList.remove('btn-secondary');
            deselectAllBtn.classList.add('btn-outline-secondary');
        }, 200);
        
        console.log('全カラム選択解除完了');
    }

    // フォームバリデーションの初期化
    function initFormValidation() {
        // カスタムバリデーションメッセージの設定
        const referenceCount = document.getElementById('reference_count');
        
        referenceCount.addEventListener('invalid', function() {
            if (this.validity.valueMissing) {
                this.setCustomValidity('参考ガチャ個数を入力してください');
            } else if (this.validity.rangeUnderflow) {
                this.setCustomValidity('1以上の値を入力してください');
            } else if (this.validity.rangeOverflow) {
                this.setCustomValidity('50以下の値を入力してください');
            }
        });
        
        referenceCount.addEventListener('input', function() {
            this.setCustomValidity('');
        });
    }

    // 個別入力項目のバリデーション
    function validateInput(event) {
        const input = event.target;
        const value = input.value.trim();
        
        // エラーメッセージをクリア
        clearValidationError(event);
        
        // バリデーションチェック
        if (input.hasAttribute('required') && !value) {
            showValidationError(input, 'この項目は必須です');
            return false;
        }
        
        // 数値入力のバリデーション
        if (input.type === 'number') {
            const numValue = parseFloat(value);
            const min = parseFloat(input.min);
            const max = parseFloat(input.max);
            
            if (value && isNaN(numValue)) {
                showValidationError(input, '数値を入力してください');
                return false;
            }
            
            if (!isNaN(min) && numValue < min) {
                showValidationError(input, `${min}以上の値を入力してください`);
                return false;
            }
            
            if (!isNaN(max) && numValue > max) {
                showValidationError(input, `${max}以下の値を入力してください`);
                return false;
            }
        }
        
        return true;
    }

    // バリデーションエラーの表示
    function showValidationError(input, message) {
        input.classList.add('is-invalid');
        
        // 既存のエラーメッセージを削除
        const existingError = input.parentNode.querySelector('.invalid-feedback');
        if (existingError) {
            existingError.remove();
        }
        
        // 新しいエラーメッセージを追加
        const errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback';
        errorDiv.textContent = message;
        input.parentNode.appendChild(errorDiv);
    }

    // バリデーションエラーのクリア
    function clearValidationError(event) {
        const input = event.target;
        input.classList.remove('is-invalid');
        
        const errorDiv = input.parentNode.querySelector('.invalid-feedback');
        if (errorDiv) {
            errorDiv.remove();
        }
    }

    // フォーム送信処理
    function handleFormSubmit(event) {
        event.preventDefault();
        
        // 全体バリデーション
        if (!validateForm()) {
            return false;
        }
        
        // 送信ボタンをローディング状態に
        const submitBtn = form.querySelector('button[type="submit"]');
        submitBtn.classList.add('loading');
        submitBtn.disabled = true;
        
        // フォームデータの収集
        const formData = collectFormData();
        
        console.log('フォームデータ:', formData);
        
        // サーバーに送信
        submitFormData(formData)
            .then(response => {
                console.log('送信成功:', response);
                // 成功時の処理（結果画面へリダイレクトなど）
                window.location.href = '/results';
            })
            .catch(error => {
                console.error('送信エラー:', error);
                alert('エラーが発生しました。もう一度お試しください。');
            })
            .finally(() => {
                // ローディング状態を解除
                submitBtn.classList.remove('loading');
                submitBtn.disabled = false;
            });
    }

    // フォーム全体のバリデーション
    function validateForm() {
        let isValid = true;
        
        // 必須項目のチェック
        const requiredInputs = form.querySelectorAll('input[required]');
        requiredInputs.forEach(input => {
            if (!validateInput({ target: input })) {
                isValid = false;
            }
        });
        
        // カラム選択のチェック
        const selectedColumns = Array.from(columnCheckboxes).filter(cb => cb.checked);
        if (selectedColumns.length === 0) {
            alert('表示カラムを少なくとも1つ選択してください。');
            isValid = false;
        }
        
        // ピックアップガチャの選択チェック
        const pickupSelected = document.querySelector('input[name="pickup_gacha"]:checked');
        if (!pickupSelected) {
            alert('ピックアップガチャの選択は必須です。');
            isValid = false;
        }
        
        // 新キャラ含有の選択チェック
        const newCharSelected = document.querySelector('input[name="new_character"]:checked');
        if (!newCharSelected) {
            alert('新キャラ含有の選択は必須です。');
            isValid = false;
        }
        
        // 無料ガチャ有無の選択チェック
        const freeGachaSelected = document.querySelector('input[name="free_gacha"]:checked');
        if (!freeGachaSelected) {
            alert('無料ガチャ有無の選択は必須です。');
            isValid = false;
        }
        
        return isValid;
    }

    // フォームデータの収集
    function collectFormData() {
        const formData = new FormData(form);
        const data = {};
        
        // 基本データの収集
        for (let [key, value] of formData.entries()) {
            if (key === 'columns') {
                // カラム選択は配列として処理
                if (!data[key]) {
                    data[key] = [];
                }
                data[key].push(value);
            } else {
                data[key] = value;
            }
        }
        
        // 無料ガチャが選択されている場合、消費リソースを0に設定
        if (data.free_gacha === 'free') {
            data.gem_consumption = '0';
            data.ticket_consumption = '0';
        }
        
        return data;
    }

    // サーバーへのデータ送信
    async function submitFormData(data) {
        const response = await fetch('/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(data)
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    }

    // ユーティリティ関数：デバッグ用
    function debugFormState() {
        console.log('=== フォーム状態デバッグ ===');
        console.log('無料ガチャ選択:', document.querySelector('input[name="free_gacha"]:checked')?.value);
        console.log('消費リソース有効:', !gemConsumption.disabled);
        console.log('選択カラム数:', Array.from(columnCheckboxes).filter(cb => cb.checked).length);
        console.log('========================');
    }

    // グローバルに公開（デバッグ用）
    window.debugFormState = debugFormState;
}); 