# 保育園連絡帳 自動読み取りツール

撮影した写真から連絡帳の一番外側の枠を検知し、そこから余白（設定値で変更可能）を残しつつ、台形の歪みや回転などを補正して外枠部分を切り出します。
その上で、切り出した画像をGoogleのGemini（LLM）に送信し、画像認識（OCR）で文字起こしをします。連絡事項や食事内容などの項目を抽出し、最終的に1データ1JSON形式で出力するツールです。

![連絡帳のサンプル画像](./images/IMG_2731.JPG)

## 主な機能

- **連絡帳の自動検出・切り出し**: 写真の中から連絡帳のページだけを自動で検出し、歪みを補正して切り出します。
- **縦長画像の自動回転**: スマートフォンで撮影した縦長の画像も、自動で正しい向きに回転させてから処理します。
- **AIによる文字起こし**: GoogleのGemini APIを利用して、手書きの文字を高精度でテキストデータに変換します。
- **JSON形式での出力**: 抽出した「日付」「食事内容」「連絡事項」などを構造化されたJSONデータとして保存します。
- **バッチ処理**: 複数枚の画像を一括で処理できます。
- **柔軟な設定**: 切り出し時の余白や、使用するAIモデルなどを設定・変更できます。

## 主要スクリプトと設定

このツールは、以下の主要なPythonスクリプトで構成されています。

### `sec_cutout.py`
**役割**: 画像の切り出しを一括で行うメインスクリプト。
**設定**: 実行時に、切り出す外枠の周囲に設ける余白（マージン）の割合をパーセントで指定できます。
- **コマンド**: `python sec_cutout.py [入力フォルダ] [出力フォルダ] [マージン割合]`
- **例**: `python sec_cutout.py raw_photos processed_photos 15` （15%の余白を設定）
- **デフォルト値**: マージン割合の指定を省略した場合、デフォルトで**20%**が設定されます。

### `batch_daycare.py`
**役割**: 切り出された画像から文字起こしとJSON化を一括で行うメインスクリプト。
**設定**: 実行時の引数で入力・出力フォルダを指定できます。
- **コマンド**: `python batch_daycare.py --input [入力フォルダ] --output [出力フォルダ]`
- `--output`を省略した場合、入力フォルダ名に`_json`を付けた名前のフォルダが自動で作成されます。

### `geminiapi.py`
**役割**: `batch_daycare.py`から呼び出される、Gemini APIとの連携モジュール。
**設定**: 使用する言語モデル（LLM）を変更できます。コストと性能のバランスに応じてモデルを切り替えてください。
- **修正箇所**: `geminiapi.py`ファイル内の以下の行を修正します。
  ```python
  # 例: 'gemini-2.5-pro' から 'gemini-2.5-flash' へ変更
  model = genai.GenerativeModel('gemini-2.5-flash')
  ```

### `outline_detection.py`
**役割**: `sec_cutout.py`から呼び出される、画像検出・回転のコアモジュール。直接実行する必要はありません。

## セットアップ

1.  **必要なライブラリのインストール**:
    `requirements.txt`を使用して、必要なライブラリをインストールします。
    ```bash
    pip install -r requirements.txt
    ```

2.  **APIキーの設定**:
    - Google AI Studio等でGemini APIのAPIキーを取得します。
    - プロジェクトのルートディレクトリに `gemini_key.txt` というファイルを作成し、取得したAPIキーをそのファイルに貼り付けて保存します。

## 使い方

処理は大きく分けて2つのステップで行います。

### ステップ1: 画像の前処理（回転・切り出し）

```bash
# 使い方: python sec_cutout.py [元画像フォルダ] [切り出し画像の保存先フォルダ]
python sec_cutout.py raw_photos processed_photos
```

### ステップ2: 文字起こしとJSON化

```bash
# 使い方: python batch_daycare.py --input [切り出し画像フォルダ]
python batch_daycare.py --input processed_photos
```

## ライセンス

This project is licensed under the MIT License.