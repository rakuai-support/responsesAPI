# OpenAI Responses API を使ったWebアプリケーションの概要

## 1. 目的

OpenAIの新しい「Responses API」を利用して、以下の機能を持つWebアプリケーションをブラウザで動作させたい。

*   指定したプロンプトからWEB検索を行い、ニュースなどの情報を表示する。
*   ファイルをアップロードし、そのファイルの内容を検索する。

## 2. 必要なもの

*   **OpenAI APIキー:** OpenAIアカウントで取得できるAPIキー。
*   **開発環境:** Node.js と npm がインストールされた環境。

## 3. 基本的な接続方法 (JavaScript / Node.js SDK)

OpenAIの公式SDK (`openai` パッケージ) を使用して接続します。

### 3.1. SDKのインストール

Node.jsプロジェクトで、以下のコマンドを実行してSDKをインストールします。

```bash
npm install openai
```

### 3.2. Responses API の呼び出し例

バックエンド (Node.js) で、OpenAI APIキーを設定し、`client.responses.create` を呼び出します。

```javascript
// 環境変数からAPIキーを読み込む (例: dotenv パッケージを使用)
require('dotenv').config();
const OpenAI = require('openai');

const client = new OpenAI({
    apiKey: process.env.OPENAI_API_KEY,
});

async function callResponsesApi(prompt, fileId = null) {
    try {
        const tools = [
            { type: "web_search_preview" }, // WEB検索ツール
            { type: "file_search" },        // ファイル検索ツール
        ];

        let inputMessages = [{ role: "user", content: prompt }];

        // ファイルIDがある場合、プロンプトに含めてモデルにヒントを与える
        if (fileId) {
            inputMessages.push({
                role: "user",
                content: `Please consider the file with ID: ${fileId} for this query.`,
            });
        }

        const response = await client.responses.create({
            model: "gpt-4o", // または利用可能な最新モデル
            input: inputMessages,
            tools: tools,
            tool_choice: "auto", // モデルにツールの使用を任せる
        });

        console.log(response.output_text); // または response.choices[0].message.content など、APIの実際のレスポンス形式による
        return response.output_text;
    } catch (error) {
        console.error("Error calling Responses API:", error);
        // エラーハンドリング
    }
}

// 使用例:
// callResponsesApi("今日のニュースでポジティブなものは何ですか？");
// callResponsesApi("アップロードしたファイルの内容を要約してください。", "file-xxxxxxxx");
```

**重要事項:**

*   `web_search_preview` や `file_search` といった `type` を持つツールは、OpenAIの新しいAPI機能であり、SDKのバージョンや利用可能なモデル、エンドポイントによっては直接サポートされていない場合があります。もしエラーが発生する場合は、OpenAIの最新ドキュメントを確認してください。

## 4. ファイルアップロード

ファイルをOpenAIのファイルストアにアップロードするには、`client.files.create` を使用します。

```javascript
const fs = require('fs'); // Node.jsのファイルシステムモジュール

async function uploadFileToOpenAI(filePath, purpose = 'assistants') {
    try {
        const fileStream = fs.createReadStream(filePath);
        const openaiFile = await client.files.create({
            file: fileStream,
            purpose: purpose, // 'assistants' はファイル検索でよく使われる目的
        });
        console.log("File uploaded:", openaiFile.id, openaiFile.filename);
        return openaiFile.id;
    } catch (error) {
        console.error("Error uploading file:", error);
        // エラーハンドリング
    }
}

// 使用例:
// uploadFileToOpenAI('./path/to/your/document.txt');
```

## 5. Webアプリケーションの構成 (シンプル版)

*   **フロントエンド (HTML/JavaScript):**
    *   ユーザーインターフェースを提供し、ユーザーの入力（プロンプト、ファイル）をバックエンドに送信します。
    *   バックエンドからの応答を表示します。
*   **バックエンド (Node.js/Express):**
    *   フロントエンドからのリクエストを受け取るAPIエンドポイント (`/api/chat`, `/api/upload`) を提供します。
    *   OpenAI APIキーを安全に管理し、OpenAI APIへの実際の呼び出しを行います。
    *   フロントエンドからのファイルを受け取り、OpenAIにアップロードします。

---
