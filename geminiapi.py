def read_api_key(filepath="gemini_key.txt"):
    with open(filepath, "r") as f:
        return f.read().strip()

def generate_summary_from_image(image_path, prompt):
    """
    画像を分析してJSON形式で結果を返す
    
    Parameters:
    image_path (str): 分析する画像のパス
    prompt (str): 画像分析のためのプロンプト
    
    Returns:
    str: 分析結果のテキスト
    """
    import google.generativeai as genai
    from pathlib import Path

    api_key = read_api_key()
    genai.configure(api_key=api_key)
    
    model = genai.GenerativeModel('gemini-2.5-flash')
    image_bytes = Path(image_path).read_bytes()
    
    response = model.generate_content(
        contents=[
            prompt,
            {"mime_type": "image/jpeg", "data": image_bytes}
        ]
    )
    
    return response.text

def clean_json_data(json_data):
    """
    JSONデータをクリーンアップする関数
    
    Parameters:
    json_data (list): JSONデータのリスト
    
    Returns:
    list: クリーンアップされたJSONデータ
    """
    for item in json_data:
        # 各キーの値をクリーンアップ
        for key in list(item.keys()):
            # 値が存在しないか「未記入」の場合は項目を削除
            if not item[key] or item[key] == "未記入":
                del item[key]
                continue
            
            # 文字列型のデータのみ処理
            if isinstance(item[key], str):
                # 不明確な文字の置換（例：「豆腐人」→「豆腐」）
                item[key] = item[key].replace("豆腐人", "豆腐")
                
                # 記入欄の改行を削除
                if "記入欄" in key:
                    item[key] = item[key].replace("\n", " ")
                
                # 食事の改行を維持し、表示を整える
                if "夕食" in key or "朝食" in key:
                    # 改行を維持
                    items = [i.strip() for i in item[key].split("\n") if i.strip()]
                    item[key] = "、".join(items)
    
    return json_data

def extract_json_from_text(text):
    """
    テキストからJSON部分を抽出する
    
    Parameters:
    text (str): 入力テキスト
    
    Returns:
    str: 抽出されたJSON文字列
    """
    import re
    
    # ```json ... ``` パターン
    if '```json' in text:
        match = re.search(r'```json(.*?)```', text, re.DOTALL)
        if match:
            return match.group(1).strip()
    
    # その他のマークダウンブロック
    if '```' in text:
        match = re.search(r'```(.*?)```', text, re.DOTALL)
        if match:
            return match.group(1).strip()
    
    # JSONのような部分を抽出（最初の [ から最後の ] まで）
    match = re.search(r'\[(.*)\]', text, re.DOTALL)
    if match:
        return f"[{match.group(1)}]"
    
    # それ以外はそのまま返す
    return text

def validate_and_fix_json(json_str):
    """
    JSON文字列を検証し、問題があれば修正を試みる
    
    Parameters:
    json_str (str): 検証するJSON文字列
    
    Returns:
    tuple: (成功したかどうか, パース済みJSONまたはエラーメッセージ)
    """
    import json
    
    try:
        # そのままパース
        parsed_json = json.loads(json_str)
        return True, parsed_json
    except json.JSONDecodeError as e:
        print(f"JSONパースに失敗しました: {e}")
        print("修正を試みます...")
        
        # よくある問題を修正
        # 1. 末尾のカンマを削除
        fixed_str = json_str.replace(",\n}", "\n}")
        fixed_str = fixed_str.replace(",\n]", "\n]")
        
        # 2. 引用符の修正
        fixed_str = fixed_str.replace("'", '"')
        
        try:
            parsed_json = json.loads(fixed_str)
            print("JSONの修正に成功しました")
            return True, parsed_json
        except json.JSONDecodeError:
            # それでも失敗した場合
            return False, "JSONとして解析できませんでした"

def parse_date_to_yyyymmdd(date_str, year=None):
    """
    日付文字列から年月日を抽出してyyyymmdd形式に変換する
    
    Parameters:
    date_str (str): 日付文字列 (例: "4月15日(月)")
    year (int): 使用する年（指定がない場合はデフォルト値）
    
    Returns:
    str: yyyymmdd形式の文字列 (例: "20240415")
    """
    import re
    
    # デフォルトの年（指定がない場合）
    if year is None:
        year = 2024
    
    # 月と日を抽出
    match = re.search(r'(\d+)月(\d+)日', date_str)
    if match:
        month = int(match.group(1))
        day = int(match.group(2))
        
        # yyyymmdd形式に変換
        return f"{year}{month:02d}{day:02d}"
    
    # マッチしない場合は元の文字列を返す
    return date_str

def save_split_json_files(json_data, output_dir, year=None):
    """
    JSONデータを日付ごとに分割して個別のファイルに保存する
    
    Parameters:
    json_data (list): JSONデータのリスト
    output_dir (str): 出力ディレクトリ
    year (int): 使用する年（指定がない場合はデフォルト値）
    
    Returns:
    list: 保存したファイルのパスのリスト
    """
    import json
    import os
    
    # 出力ディレクトリが存在しない場合は作成
    os.makedirs(output_dir, exist_ok=True)
    
    saved_files = []
    
    for item in json_data:
        # 日付が含まれていることを確認
        if "日付" in item:
            # 日付を解析して保存用のファイル名を生成
            date_code = parse_date_to_yyyymmdd(item["日付"], year)
            filename = f"{year}_{date_code}_DayCareCard.json"
            file_path = os.path.join(output_dir, filename)
            
            # JSONデータを個別ファイルに保存
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(item, f, ensure_ascii=False, indent=2)
            
            saved_files.append(file_path)
            print(f"保存しました: {file_path}")
    
    return saved_files

def main():
    import sys
    import json
    import os
    import argparse
    
    # コマンドライン引数の解析
    parser = argparse.ArgumentParser(description='保育園手帳の画像解析と日付ごとのJSON保存')
    parser.add_argument('--image', help='分析する画像のパス', default="sample_outline_cutout.jpg")
    parser.add_argument('--year', type=int, help='保存するデータの年', default=2024)
    parser.add_argument('--output_dir', help='出力ディレクトリ', default='json')
    parser.add_argument('--json_file', help='既存のJSONファイルパス（画像分析をスキップ）')
    
    args = parser.parse_args()
    
    # 出力ディレクトリの作成
    os.makedirs(args.output_dir, exist_ok=True)
    
    # JSONファイルが指定されている場合はそれを使用
    if args.json_file:
        if not os.path.exists(args.json_file):
            print(f"エラー: 指定されたJSONファイル {args.json_file} が見つかりません")
            return
        
        try:
            with open(args.json_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            
            # データのクリーンアップ
            cleaned_data = clean_json_data(data)
            
            # 日付ごとに分割して保存
            saved_files = save_split_json_files(cleaned_data, args.output_dir, args.year)
            
            print(f"\n{len(saved_files)}件のデータを {args.output_dir} ディレクトリに保存しました")
        
        except Exception as e:
            print(f"JSONファイル処理エラー: {e}")
        
        return
    
    # 画像分析を行う場合
    image_path = args.image
    
    # プロンプト
    prompt = (
        "これは保育園の手帳の画像です。左右でそれぞれの日のデータがあります。"
        "画像から以下の情報を抽出してください："
        "1. 日付：日付が書いてある場合のみ記載。曜日が書いていない場合は補足。"
        "2. 昨日の夕食：記載がなければ項目自体を含めないでください。"
        "3. 朝食：記載がなければ項目自体を含めないでください。"
        "4. 家庭記入欄：上側の文章部分。記載がなければ項目自体を含めないでください。"
        "5. 保育所記入欄：下側の文章部分。記載がなければ項目自体を含めないでください。"
        "\n"
        "左右のページをそれぞれ1つのJSONオブジェクトとし、配列として返してください。"
        "食事の内容は「、」で区切った自然な表記にしてください。"
        "読み取れない文字は適切な代替で置き換えてください。"
        "家庭記入欄と保育所記入欄は改行を含めず、自然な日本語の文章にしてください。"
        "JSONとして正確なフォーマットで返してください。"
    )
    
    print(f"画像 {image_path} を分析中...")
    
    try:
        # 画像を分析
        result = generate_summary_from_image(image_path, prompt)
        
        # JSON部分を抽出
        json_str = extract_json_from_text(result)
        
        # JSONの検証と修正
        success, data = validate_and_fix_json(json_str)
        
        if success:
            # JSONデータのクリーンアップ
            cleaned_data = clean_json_data(data)
            
            # 結果を表示
            print("\n=== 分析結果 ===")
            print(json.dumps(cleaned_data, ensure_ascii=False, indent=2))
            
            # 統合されたJSONも保存
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            output_path = os.path.join(args.output_dir, f"{base_name}_analysis.json")
            
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
            print(f"\n分析結果を {output_path} に保存しました")
            
            # 日付ごとに分割して保存
            saved_files = save_split_json_files(cleaned_data, args.output_dir, args.year)
            print(f"\n{len(saved_files)}件のデータを {args.output_dir} ディレクトリに保存しました")
        else:
            # JSONパースに失敗した場合、元のレスポンスを表示
            print("\n=== 元のレスポンス ===")
            print(result)
            
            # テキスト形式で保存
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            output_path = os.path.join(args.output_dir, f"{base_name}_analysis.txt")
            
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(result)
            print(f"\nテキスト形式で {output_path} に保存しました")
    
    except Exception as e:
        print(f"分析エラー: {e}")

def check_json_file(json_file_path, output_dir=None, year=None):
    """
    既存のJSONファイルを読み込み、検証と修正を行う
    
    Parameters:
    json_file_path (str): JSONファイルのパス
    output_dir (str): 出力ディレクトリ
    year (int): 使用する年（指定がない場合はデフォルト値）
    """
    import json
    import os
    
    print(f"{json_file_path} を検証しています...")
    
    # デフォルトの出力ディレクトリ
    if output_dir is None:
        output_dir = os.path.dirname(json_file_path) or '.'
    
    try:
        # ファイルを読み込む
        with open(json_file_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # JSONの検証と修正
        success, data = validate_and_fix_json(content)
        
        if success:
            # JSONデータのクリーンアップ
            cleaned_data = clean_json_data(data)
            
            # 結果を表示
            print("\n=== 修正されたデータ ===")
            print(json.dumps(cleaned_data, ensure_ascii=False, indent=2))
            
            # 新しいファイル名を生成
            base_name, ext = os.path.splitext(json_file_path)
            output_path = f"{base_name}_fixed.json"
            
            # 結果を保存
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
            print(f"\n修正データを {output_path} に保存しました")
            
            # 日付ごとに分割して保存
            saved_files = save_split_json_files(cleaned_data, output_dir, year)
            print(f"\n{len(saved_files)}件のデータを {output_dir} ディレクトリに保存しました")
        else:
            print("JSONの修正に失敗しました")
    
    except FileNotFoundError:
        print(f"ファイル {json_file_path} が見つかりません")
    except Exception as e:
        print(f"エラー: {e}")

if __name__ == "__main__":
    import sys
    import argparse
    
    # コマンドライン引数の解析
    parser = argparse.ArgumentParser(description='保育園手帳の画像解析と日付ごとのJSON保存')
    parser.add_argument('input', nargs='?', help='入力ファイル（画像またはJSON）')
    parser.add_argument('--year', type=int, help='保存するデータの年', default=2024)
    parser.add_argument('--output_dir', help='出力ディレクトリ', default='json')
    
    args = parser.parse_args()
    
    # 入力ファイルが指定されている場合
    if args.input:
        # 拡張子に基づいて処理を分岐
        if args.input.endswith('.json'):
            check_json_file(args.input, args.output_dir, args.year)
        else:
            # argparseの引数をコマンドライン引数として渡す
            sys.argv = [sys.argv[0], '--image', args.input, '--year', str(args.year), '--output_dir', args.output_dir]
            main()
    else:
        # 引数がない場合はmain関数をそのまま呼び出す
        main()