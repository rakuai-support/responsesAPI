# OpenAI Responses API Demo - 技術仕様書

## 概要

このプロジェクトは、OpenAI の最新 Responses API を使用したWebアプリケーションです。以下の3つの主要機能を提供します：

1. **Web検索機能** - リアルタイムのWeb検索とニュース取得
2. **ファイル検索機能** - アップロードしたドキュメントからの情報抽出
3. **会話履歴機能** - 前回の会話を引き継いだ連続会話

## アーキテクチャ

### フロントエンド
- **技術**: HTML5, CSS3, Vanilla JavaScript
- **機能**: 
  - ファイルアップロードUI
  - チャットインターフェース
  - 会話履歴状態表示
  - レスポンシブデザイン

### バックエンド
- **技術**: Python 3.x, Flask
- **主要ライブラリ**:
  - `openai>=1.40.0` - OpenAI Python SDK
  - `flask==2.3.3` - Webフレームワーク
  - `requests` - HTTP クライアント（ベクターストア操作用）
  - `python-dotenv` - 環境変数管理
  - `werkzeug` - ファイルアップロード処理

## OpenAI Responses API の実装詳細

### 1. Web検索機能 (web_search_preview)

```python
tools = [{"type": "web_search_preview"}]

response = client.responses.create(
    model="gpt-4o-mini",
    input=prompt,
    tools=tools
)
```

- **特徴**: リアルタイムのWeb検索を実行
- **用途**: ニュース、最新情報、一般的な質問応答

### 2. ファイル検索機能 (file_search)

#### 実装上の重要なポイント

**ベクターストア作成の問題**
OpenAI Python SDK の `client.beta.vector_stores` が利用できないため、`requests` ライブラリを使用して直接 REST API を呼び出し：

```python
def create_vector_store(store_name):
    url = "https://api.openai.com/v1/vector_stores"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"name": store_name}
    response = requests.post(url, headers=headers, json=payload)
```

**ファイル検索ツールの設定**
```python
tools.append({
    "type": "file_search",
    "vector_store_ids": [vector_store_id],
    "max_num_results": 5
})

# 検索結果の詳細を取得
request_params["include"] = ["output[*].file_search_call.search_results"]
```

**サポートファイル形式**
```python
SUPPORTED_FILE_EXTENSIONS = {
    '.txt', '.md', '.pdf', '.docx', '.doc', 
    '.py', '.js', '.html', '.css', '.json',
    '.c', '.cpp', '.cs', '.go', '.java', 
    '.php', '.rb', '.sh', '.ts', '.tex'
}
```

### 3. 会話履歴機能 (previous_response_id)

```python
if previous_response_id:
    request_params["previous_response_id"] = previous_response_id

response = client.responses.create(**request_params)

# 次回の会話用にレスポンスIDを保存
return {
    'output_text': response.output_text,
    'id': response.id  # これが次回のprevious_response_id になる
}
```

## API エンドポイント

### POST /api/chat
**チャット機能**

リクエスト:
```json
{
    "prompt": "質問テキスト",
    "vector_store_id": "vs_xxx" (オプション),
    "previous_response_id": "resp_xxx" (オプション)
}
```

レスポンス:
```json
{
    "response": "AIの回答",
    "response_id": "resp_xxx",
    "success": true
}
```

### POST /api/upload  
**ファイルアップロード**

リクエスト: `multipart/form-data` でファイルを送信

レスポンス:
```json
{
    "file_id": "file_xxx",
    "vector_store_id": "vs_xxx", 
    "filename": "example.pdf",
    "success": true
}
```

## 技術的課題と解決策

### 1. Vector Stores API の制限
**問題**: `client.beta.vector_stores` が利用不可
**解決**: `requests` ライブラリで直接 REST API 呼び出し

### 2. ファイル検索結果の取得
**問題**: デフォルトでは検索結果の詳細が取得できない
**解決**: `include` パラメータで明示的に指定

### 3. ファイル形式のバリデーション
**問題**: サポート外形式でエラーが発生
**解決**: アップロード前に拡張子をチェック

## デプロイとセットアップ

### 環境変数
```env
OPENAI_API_KEY=sk-proj-your-api-key-here
```

### セットアップコマンド
```bash
# 依存関係のインストール
py run.py setup

# アプリケーション実行  
py run.py
```

### 実行環境
- Python 3.7+
- OpenAI API キー (Tier 1以上推奨)
- 16MB以下のファイルサイズ制限

## コスト考慮事項

### Responses API
- **モデル**: gpt-4o-mini ($0.60/1M tokens)
- **Web検索**: 無料（プレビュー期間中）

### File Search
- **ファイル検索呼び出し**: $2.50/1000回
- **ベクターストレージ**: $0.10/GB/日

### 推定コスト例
- 一般的な質問（200トークン程度）: ~$0.0001
- ファイル検索付き質問: ~$0.0026 
- ファイルアップロード: ~$0.0025（1回の検索呼び出し分）

## トラブルシューティング

### よくあるエラー

1. **"Missing required parameter: 'tools[1].vector_store_ids'"**
   - ベクターストアIDの指定漏れ
   - ファイルアップロード処理の確認が必要

2. **"File type not supported"**  
   - サポート外のファイル形式
   - SUPPORTED_FILE_EXTENSIONS を確認

3. **"'Beta' object has no attribute 'vector_stores'"**
   - OpenAI SDK のバージョン問題
   - requests での直接API呼び出しで回避

## 今後の拡張可能性

1. **マルチファイル対応** - 複数ファイルの同時検索
2. **永続的な会話履歴** - データベースでの会話保存
3. **ユーザー認証** - マルチユーザー対応
4. **ストリーミング応答** - リアルタイムな回答表示
5. **ファイル管理機能** - アップロード済みファイルの一覧・削除

## 参考資料

- [OpenAI Responses API Documentation](https://platform.openai.com/docs/guides/responses-api)
- [OpenAI File Search Guide](https://platform.openai.com/docs/guides/tools-file-search)  
- [Zenn記事: OpenAI Responses API実装ガイド](https://zenn.dev/openaidevs/articles/616681c2e7dc39)

---

**作成日**: 2025年8月9日  
**更新日**: 2025年8月9日  
**バージョン**: 1.0.0