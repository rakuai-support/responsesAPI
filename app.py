"""
OpenAI Responses API Demo Application

このFlaskアプリケーションは、OpenAIのResponses APIを使用して以下の機能を提供します：
1. Web検索機能 (web_search_preview tool)
2. ファイル検索機能 (file_search tool with vector stores)  
3. 会話履歴機能 (previous_response_id)

技術的な詳細はCLAUDE.mdを参照してください。
"""

import os
import requests
from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
import openai
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# OpenAI client setup - initialize only when needed
client = None

def get_openai_client():
    """OpenAIクライアントを取得（遅延初期化）"""
    global client
    if client is None:
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            raise Exception("OPENAI_API_KEY not found in environment variables")
        client = openai.OpenAI(api_key=api_key)
    return client

# アップロードディレクトリを作成
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/')
def index():
    """メインページを表示"""
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """
    チャット機能のAPIエンドポイント
    
    リクエスト:
    - prompt: 質問テキスト
    - vector_store_id: ファイル検索用のベクターストアID（オプション）
    - previous_response_id: 会話履歴用の前回レスポンスID（オプション）
    
    レスポンス:
    - response: AIの回答テキスト
    - response_id: 今回のレスポンスID（次回の会話継続に使用）
    - success: 成功フラグ
    """
    try:
        data = request.json
        prompt = data.get('prompt', '')
        file_id = data.get('file_id', None)  # 未使用だが下位互換性のため保持
        vector_store_id = data.get('vector_store_id', None)
        previous_response_id = data.get('previous_response_id', None)
        
        if not prompt:
            return jsonify({'error': 'Prompt is required'}), 400
        
        # OpenAI Responses APIを呼び出し
        response_data = call_responses_api(prompt, vector_store_id, previous_response_id)
        
        return jsonify({
            'response': response_data['output_text'],
            'response_id': response_data['id'],
            'success': True
        })
    
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500

# OpenAI file_searchでサポートされているファイル形式
SUPPORTED_FILE_EXTENSIONS = {
    '.txt', '.md', '.pdf', '.docx', '.doc', 
    '.py', '.js', '.html', '.css', '.json',
    '.c', '.cpp', '.cs', '.go', '.java', 
    '.php', '.rb', '.sh', '.ts', '.tex'
}

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """
    ファイルアップロード機能のAPIエンドポイント
    
    処理フロー:
    1. ファイル形式をチェック
    2. ローカルに一時保存
    3. OpenAIにファイルをアップロード
    4. ベクターストアを作成
    5. ファイルをベクターストアに登録
    
    レスポンス:
    - file_id: OpenAIのファイルID
    - vector_store_id: ベクターストアID（file_searchで使用）
    - filename: アップロードしたファイル名
    - success: 成功フラグ
    """
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if file:
            filename = secure_filename(file.filename)
            
            # ファイル拡張子をチェック
            file_ext = os.path.splitext(filename)[1].lower()
            if file_ext not in SUPPORTED_FILE_EXTENSIONS:
                return jsonify({
                    'error': f'Unsupported file type: {file_ext}. Supported types: {", ".join(sorted(SUPPORTED_FILE_EXTENSIONS))}',
                    'success': False
                }), 400
            
            file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(file_path)
            
            # OpenAIにアップロードしてベクターストアを作成
            upload_result = upload_file_to_openai(file_path)
            
            return jsonify({
                'file_id': upload_result['file_id'],
                'vector_store_id': upload_result['vector_store_id'],
                'filename': filename,
                'success': True
            })
    
    except Exception as e:
        return jsonify({
            'error': str(e),
            'success': False
        }), 500

def call_responses_api(prompt, vector_store_id=None, previous_response_id=None):
    """
    OpenAI Responses APIを呼び出す主要な関数
    
    Args:
        prompt: ユーザーからの質問テキスト
        vector_store_id: ファイル検索用のベクターストアID（オプション）
        previous_response_id: 会話履歴用の前回レスポンスID（オプション）
    
    Returns:
        dict: output_text（回答テキスト）とid（レスポンスID）を含む辞書
    
    機能:
    - Web検索ツール (web_search_preview) を常に有効化
    - ファイル検索ツール (file_search) をベクターストアがある場合に有効化
    - 会話履歴機能 (previous_response_id) をサポート
    """
    try:
        client = get_openai_client()
        
        # ツールの設定（Web検索は常に有効）
        tools = [{"type": "web_search_preview"}]
        
        # ベクターストアがある場合はファイル検索ツールを追加
        if vector_store_id:
            tools.append({
                "type": "file_search",
                "vector_store_ids": [vector_store_id],
                "max_num_results": 5  # 検索結果の最大数
            })
        
        # リクエストパラメータを準備
        request_params = {
            "model": "gpt-5",
            "input": prompt,
            "tools": tools
        }
        
        # ファイル検索の詳細結果を含める（デバッグ用）
        if vector_store_id:
            request_params["include"] = ["output[*].file_search_call.search_results"]
        
        # 会話履歴機能：前回のレスポンスIDを指定
        if previous_response_id:
            request_params["previous_response_id"] = previous_response_id
        
        # Responses APIを呼び出し
        response = client.responses.create(**request_params)
        
        # デバッグ用：ファイル検索結果をコンソールに出力
        if vector_store_id:
            print("\n=== Response Output Details ===")
            for i, output in enumerate(response.output):
                print(f"Output {i}: {output.type}")
                if output.type == "file_search_call":
                    print(f"File search status: {output.status}")
                    if hasattr(output, 'search_results') and output.search_results:
                        print(f"Search results found: {len(output.search_results)}")
                    else:
                        print("No search results found")
        
        return {
            'output_text': response.output_text,
            'id': response.id
        }
    
    except Exception as e:
        raise Exception(f"Error calling Responses API: {str(e)}")

def create_vector_store(store_name):
    """
    requestsライブラリを使ってベクターストアを作成
    
    Note: OpenAIのPythonライブラリでは client.beta.vector_stores が利用できないため、
          直接REST APIを呼び出している
    
    Args:
        store_name: ベクターストアの名前
    
    Returns:
        str: 作成されたベクターストアのID
    """
    api_key = os.getenv('OPENAI_API_KEY')
    base_url = "https://api.openai.com/v1"
    
    url = f"{base_url}/vector_stores"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"name": store_name}
    
    response = requests.post(url, headers=headers, json=payload)
    if response.status_code == 200:
        vector_store_id = response.json()["id"]
        print(f"ベクトルストア作成完了: {vector_store_id}")
        return vector_store_id
    else:
        print(f"ベクトルストア作成失敗: {response.status_code}, {response.text}")
        raise Exception(f"Failed to create vector store: {response.text}")

def add_file_to_vector_store(vector_store_id, file_id):
    """
    requestsライブラリを使ってファイルをベクターストアに追加
    
    Args:
        vector_store_id: ベクターストアのID
        file_id: OpenAIにアップロード済みのファイルID
    
    Returns:
        bool: 追加が成功した場合True
    """
    api_key = os.getenv('OPENAI_API_KEY')
    base_url = "https://api.openai.com/v1"
    
    url = f"{base_url}/vector_stores/{vector_store_id}/files"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {"file_id": file_id}
    
    response = requests.post(url, headers=headers, json=payload)
    if response.status_code == 200:
        print("ファイルをベクトルストアに追加しました:")
        print(response.json())
        return True
    else:
        print(f"ファイル追加失敗: {response.status_code}, {response.text}")
        raise Exception(f"Failed to add file to vector store: {response.text}")

def upload_file_to_openai(file_path):
    """
    ファイルをOpenAIにアップロードし、ベクターストアに登録する完全な処理
    
    処理フロー:
    1. OpenAI Files APIにファイルをアップロード
    2. ベクターストアを新規作成
    3. アップロードしたファイルをベクターストアに登録
    
    Args:
        file_path: アップロードするファイルのローカルパス
    
    Returns:
        dict: file_id（ファイルID）とvector_store_id（ベクターストアID）を含む辞書
    """
    try:
        client = get_openai_client()
        
        # 1. OpenAIにファイルをアップロード
        with open(file_path, 'rb') as file:
            openai_file = client.files.create(
                file=file,
                purpose='assistants'  # file_search用途
            )
        
        # 2. ベクターストアを作成（requestsを使用）
        vector_store_id = create_vector_store(f"store_for_{openai_file.filename}")
        
        # 3. ファイルをベクターストアに追加（requestsを使用）
        add_file_to_vector_store(vector_store_id, openai_file.id)
        
        # 両方のIDを返す
        return {
            'file_id': openai_file.id,
            'vector_store_id': vector_store_id
        }
    
    except Exception as e:
        raise Exception(f"Error uploading file to OpenAI: {str(e)}")

if __name__ == '__main__':
    app.run(debug=True, port=5000)