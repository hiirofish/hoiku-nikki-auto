import os
import sys
import cv2
import numpy as np
import shutil
from pathlib import Path

# 表の外枠検出モジュールをインポート
# 同じディレクトリに保存されていることを前提としています
import outline_detection

def process_images_in_directory(input_dir, output_dir, margin_percent=20):
    """
    指定ディレクトリ内のすべての画像ファイルを処理する関数
    
    Parameters:
    input_dir (str): 入力画像が格納されているディレクトリのパス
    output_dir (str): 処理結果を保存するディレクトリのパス
    margin_percent (float): 追加するマージンの割合（%）
    """
    # 出力ディレクトリが存在しない場合は作成
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"出力ディレクトリを作成しました: {output_dir}")
    
    # 対応する画像形式
    img_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff']
    
    # 入力ディレクトリ内のファイルを取得
    files = os.listdir(input_dir)
    
    # 画像ファイルをフィルタリング
    image_files = [f for f in files if os.path.splitext(f.lower())[1] in img_extensions]
    
    if not image_files:
        print(f"警告: {input_dir} に画像ファイルが見つかりませんでした")
        return
    
    print(f"{len(image_files)}個の画像ファイルを処理します...")
    
    # カウンター初期化
    success_count = 0
    fail_count = 0
    
    # 各画像を処理
    for i, img_file in enumerate(image_files):
        print(f"[{i+1}/{len(image_files)}] {img_file} を処理中...")
        
        input_path = os.path.join(input_dir, img_file)
        
        # 外枠検出処理を実行
        try:
            # 一時的な出力先
            temp_output = outline_detection.detect_outer_table(input_path, margin_percent)
            
            if temp_output:
                # 出力ファイル名を生成（cutout_元のファイル名.拡張子）
                file_name, file_ext = os.path.splitext(img_file)
                output_file = f"cutout_{file_name}{file_ext}"
                final_output_path = os.path.join(output_dir, output_file)
                
                # 生成された一時ファイルを最終出力先に移動・リネーム
                if os.path.exists(temp_output):
                    shutil.move(temp_output, final_output_path)
                    print(f"✓ {output_file} として保存しました")
                    success_count += 1
                else:
                    print(f"× {img_file} の処理結果が見つかりません")
                    fail_count += 1
            else:
                print(f"× {img_file} の処理に失敗しました")
                fail_count += 1
                
        except Exception as e:
            print(f"× エラー: {img_file} の処理中に例外が発生しました: {str(e)}")
            fail_count += 1
    
    # 処理結果サマリー
    print("\n処理完了:")
    print(f"- 総ファイル数: {len(image_files)}")
    print(f"- 成功: {success_count}")
    print(f"- 失敗: {fail_count}")
    
    return success_count, fail_count

if __name__ == "__main__":
    # デフォルトの入出力ディレクトリ
    default_input_dir = "input2404"
    default_output_dir = "input2404_outline"
    
    # コマンドライン引数から入出力ディレクトリを取得するか、デフォルトを使用
    input_dir = default_input_dir
    output_dir = default_output_dir
    margin_percent = 20
    
    # コマンドライン引数の解析
    if len(sys.argv) > 1:
        input_dir = sys.argv[1]
    
    if len(sys.argv) > 2:
        output_dir = sys.argv[2]
    
    if len(sys.argv) > 3:
        try:
            margin_percent = float(sys.argv[3])
        except ValueError:
            print(f"マージンの値が不正です: {sys.argv[3]}")
            print(f"デフォルト値 {margin_percent}% を使用します")
    
    print(f"入力ディレクトリ: {input_dir}")
    print(f"出力ディレクトリ: {output_dir}")
    print(f"マージン設定: {margin_percent}%")
    
    # ディレクトリの存在を確認
    if not os.path.exists(input_dir):
        print(f"エラー: 入力ディレクトリ {input_dir} が存在しません")
        sys.exit(1)
    
    # 処理実行
    process_images_in_directory(input_dir, output_dir, margin_percent)