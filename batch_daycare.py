#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import json
import glob
import argparse
import re

# オリジナルのgeminiapi.pyを修正せずインポート
from geminiapi import generate_summary_from_image, extract_json_from_text, validate_and_fix_json, clean_json_data

def parse_date_to_yyyymmdd(date_str, year=None):
    """
    日付文字列から年月日を抽出してyyyymmdd形式に変換する
    """
    if year is None:
        year = 2024
    
    match = re.search(r'(\d+)月(\d+)日', date_str)
    if match:
        month = int(match.group(1))
        day = int(match.group(2))
        return f"{month:02d}{day:02d}"
    
    return date_str

def save_split_json_files(json_data, output_dir, year=None):
    """
    JSONデータを日付ごとに分割して個別のファイルに保存する
    """
    os.makedirs(output_dir, exist_ok=True)
    saved_files = []
    
    for item in json_data:
        if "日付" in item:
            date_code = parse_date_to_yyyymmdd(item["日付"], year)
            filename = f"{year}_{date_code}_DayCareCard.json"
            file_path = os.path.join(output_dir, filename)
            
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(item, f, ensure_ascii=False, indent=2)
            
            saved_files.append(file_path)
            print(f"保存しました: {file_path}")
    
    return saved_files

def process_image(image_path, output_dir, year=None, debug=False):
    """
    1つの画像を処理してJSONを生成し、日付ごとに分割して保存する
    """
    print(f"処理中: {image_path}")
    
    try:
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
        
        result = generate_summary_from_image(image_path, prompt)
        json_str = extract_json_from_text(result)
        success, data = validate_and_fix_json(json_str)
        
        if success:
            cleaned_data = clean_json_data(data)
            
            if debug:
                print("\n=== 分析結果 ===")
                print(json.dumps(cleaned_data, ensure_ascii=False, indent=2))
            
            saved_files = save_split_json_files(cleaned_data, output_dir, year)
            print(f"{image_path}: {len(saved_files)}件のデータを保存しました")
            return True
        else:
            print(f"{image_path}: JSONパースに失敗しました")
            if debug:
                base_name = os.path.splitext(os.path.basename(image_path))[0]
                output_path = os.path.join(output_dir, f"{base_name}_analysis.txt")
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(result)
                print(f"テキスト形式で {output_path} に保存しました")
            return False
    
    except Exception as e:
        print(f"{image_path}: 処理エラー: {e}")
        return False

def batch_process_images(input_dir, output_dir, year=None, debug=False): # <--- 修正点: input_patternをinput_dirに変更
    """
    複数の画像をバッチ処理する
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # <--- 修正点: 指定フォルダから大文字・小文字を問わず画像ファイルを見つけるロジックに変更
    image_files = []
    supported_extensions = ['*.jpg', '*.jpeg', '*.png', '*.JPG', '*.JPEG', '*.PNG']
    for ext_pattern in supported_extensions:
        search_path = os.path.join(input_dir, ext_pattern)
        image_files.extend(glob.glob(search_path))
    
    # 重複を除外
    image_files = sorted(list(set(image_files)))
    
    if not image_files:
        print(f"エラー: フォルダ '{input_dir}' に処理対象の画像ファイルが見つかりません") # <--- 修正点: エラーメッセージを分かりやすく
        return 0, 0
    
    print(f"{len(image_files)}個の画像ファイルが見つかりました")
    
    success_count = 0
    failure_count = 0
    
    for image_path in image_files:
        if process_image(image_path, output_dir, year, debug):
            success_count += 1
        else:
            failure_count += 1
    
    return success_count, failure_count

def main():
    parser = argparse.ArgumentParser(description='保育園手帳の画像をバッチ処理するプログラム')
    # <--- 修正点: ヘルプメッセージとデフォルト値を修正
    parser.add_argument('--input', required=True, help='入力画像が格納されているフォルダ')
    parser.add_argument('--output', help='出力ディレクトリ（任意。指定しない場合は入力フォルダ名に"_json"が付きます）')
    parser.add_argument('--year', type=int, default=2024, help='保存するデータの年')
    parser.add_argument('--debug', action='store_true', help='デバッグモードを有効にする')
    
    args = parser.parse_args()

    # <--- 修正点: 出力ディレクトリが指定されなかった場合のデフォルト設定を追加
    if args.output:
        output_dir = args.output
    else:
        # 入力フォルダ名の末尾のスラッシュを削除し、"_json"を付与
        normalized_input_path = os.path.normpath(args.input)
        output_dir = f"{normalized_input_path}_json"

    print("バッチ処理を開始します...")
    print(f"入力フォルダ: {args.input}")
    print(f"出力ディレクトリ: {output_dir}")
    print(f"年: {args.year}")
    
    # <--- 修正点: input_dirを渡すように変更
    success_count, failure_count = batch_process_images(
        args.input, output_dir, args.year, args.debug
    )
    
    total_count = success_count + failure_count
    if total_count > 0:
        success_rate = (success_count / total_count) * 100
        print(f"\n処理完了: {success_count}/{total_count} 成功 ({success_rate:.1f}%)")
    else:
        print("\n処理するファイルがありませんでした")

if __name__ == "__main__":
    main()