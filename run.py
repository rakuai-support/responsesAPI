#!/usr/bin/env python3

import subprocess
import sys
import os

def main():
    # Check if virtual environment exists
    if not os.path.exists('venv'):
        print("仮想環境が見つかりません。セットアップを実行します...")
        setup()
    
    # Activate virtual environment and run the app
    if sys.platform == 'win32':
        python_exe = 'venv\\Scripts\\python.exe'
    else:
        python_exe = 'venv/bin/python'
    
    try:
        subprocess.run([python_exe, 'app.py'], check=True)
    except subprocess.CalledProcessError as e:
        print(f"アプリケーションの実行中にエラーが発生しました: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nアプリケーションを停止します...")

def setup():
    """Initial setup: create virtual environment and install dependencies"""
    print("仮想環境を作成中...")
    subprocess.run([sys.executable, '-m', 'venv', 'venv'], check=True)
    
    if sys.platform == 'win32':
        pip_exe = 'venv\\Scripts\\pip.exe'
    else:
        pip_exe = 'venv/bin/pip'
    
    print("依存関係をインストール中...")
    subprocess.run([pip_exe, 'install', '-r', 'requirements.txt'], check=True)
    
    print("セットアップが完了しました！")
    print("次に、.env ファイルを作成してOpenAI APIキーを設定してください:")
    print("1. .env.example を .env にコピー")
    print("2. .env ファイル内のAPIキーを実際の値に変更")

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'setup':
        setup()
    else:
        main()