import cv2
import numpy as np
import os

def detect_outer_table(image_path, margin_percent=20):
    """
    表の外枠を検出し、切り出して保存する関数
    縦型の画像は自動的に横向きに回転します
    
    Parameters:
    image_path (str): 入力画像のパス
    margin_percent (float): 追加するマージンの割合（%）
    
    Returns:
    str: 切り出された画像の保存パス、または検出失敗時はNone
    """
    print(f"{image_path}を読み込み中...")
    image = cv2.imread(image_path)
    
    if image is None:
        print(f"エラー: 画像 {image_path} を読み込めませんでした")
        return None
    
    # 画像の向きを確認し、縦長の場合は90度左に回転
    height, width = image.shape[:2]
    if height > width:
        print("縦長の画像を検出しました。90度左に回転します。")
        # 90度左に回転
        image = cv2.rotate(image, cv2.ROTATE_90_COUNTERCLOCKWISE)
    
    # 元の画像をコピー
    original = image.copy()
    
    # グレースケールに変換
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
    # ノイズ除去
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    
    # エッジ検出 - Cannyを使用
    edges = cv2.Canny(blurred, 30, 100, apertureSize=3)
    
    # 線を太くする - 外枠の検出を助けるため
    kernel = np.ones((3, 3), np.uint8)
    dilated_edges = cv2.dilate(edges, kernel, iterations=1)
    
    # 輪郭検出
    contours, hierarchy = cv2.findContours(
        dilated_edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    
    # 画像サイズに対する最小面積の閾値（表の外枠は大きいはず）
    min_area_ratio = 0.3  # 画像全体の30%以上の面積を持つ輪郭を検索
    min_area = image.shape[0] * image.shape[1] * min_area_ratio
    
    # 最大の輪郭を検索
    max_area = 0
    max_contour = None
    
    for contour in contours:
        area = cv2.contourArea(contour)
        if area > max_area:
            max_area = area
            max_contour = contour
    
    output_path = None
    
    if max_contour is None or max_area < min_area:
        print("適切な大きさの外枠が検出できませんでした。ハフ変換を試みます。")
        
        # ハフ変換で長い線を検出
        lines = cv2.HoughLinesP(
            dilated_edges, 
            rho=1, 
            theta=np.pi/180, 
            threshold=100, 
            minLineLength=max(image.shape[0], image.shape[1]) // 3,
            maxLineGap=20
        )
        
        if lines is not None:
            print(f"{len(lines)}本の長い線を検出しました")
            
            # 水平線と垂直線に分類
            horizontal_lines = []
            vertical_lines = []
            
            for line in lines:
                x1, y1, x2, y2 = line[0]
                # 水平と垂直を傾きで判断
                if abs(y2 - y1) < abs(x2 - x1) * 0.1:  # ほぼ水平
                    horizontal_lines.append(line)
                elif abs(x2 - x1) < abs(y2 - y1) * 0.1:  # ほぼ垂直
                    vertical_lines.append(line)
            
            print(f"水平線: {len(horizontal_lines)}本, 垂直線: {len(vertical_lines)}本")
            
            # 線の端点から外枠の角を推定
            if len(horizontal_lines) >= 2 and len(vertical_lines) >= 2:
                # 上端と下端の水平線を見つける
                sorted_h_lines = sorted(horizontal_lines, key=lambda line: line[0][1])
                top_line = sorted_h_lines[0][0]
                bottom_line = sorted_h_lines[-1][0]
                
                # 左端と右端の垂直線を見つける
                sorted_v_lines = sorted(vertical_lines, key=lambda line: line[0][0])
                left_line = sorted_v_lines[0][0]
                right_line = sorted_v_lines[-1][0]
                
                # 四隅を推定
                corners = [
                    (left_line[0], top_line[1]),     # 左上
                    (right_line[0], top_line[1]),    # 右上
                    (right_line[0], bottom_line[1]), # 右下
                    (left_line[0], bottom_line[1])   # 左下
                ]
                
                # マージンを追加
                table_width = right_line[0] - left_line[0]
                table_height = bottom_line[1] - top_line[1]
                
                margin_x = table_width * margin_percent / 100
                margin_y = table_height * margin_percent / 100
                
                corners_with_margin = [
                    (int(corners[0][0] - margin_x), int(corners[0][1] - margin_y)),  # 左上
                    (int(corners[1][0] + margin_x), int(corners[1][1] - margin_y)),  # 右上
                    (int(corners[2][0] + margin_x), int(corners[2][1] + margin_y)),  # 右下
                    (int(corners[3][0] - margin_x), int(corners[3][1] + margin_y))   # 左下
                ]
                
                # 透視変換を適用
                corners_array = np.array(corners_with_margin, dtype=np.float32)
                
                # 変換後のサイズを計算
                width = max(
                    np.linalg.norm(np.array(corners_with_margin[1]) - np.array(corners_with_margin[0])),
                    np.linalg.norm(np.array(corners_with_margin[2]) - np.array(corners_with_margin[3]))
                )
                height = max(
                    np.linalg.norm(np.array(corners_with_margin[3]) - np.array(corners_with_margin[0])),
                    np.linalg.norm(np.array(corners_with_margin[2]) - np.array(corners_with_margin[1]))
                )
                
                dst_points = np.array([
                    [0, 0],
                    [width - 1, 0],
                    [width - 1, height - 1],
                    [0, height - 1]
                ], dtype=np.float32)
                
                M = cv2.getPerspectiveTransform(corners_array, dst_points)
                warped = cv2.warpPerspective(original, M, (int(width), int(height)))
                
                # 出力ファイル名を生成
                base_name = os.path.splitext(os.path.basename(image_path))[0]
                output_path = f"{base_name}_outline_cutout.jpg"
                
                cv2.imwrite(output_path, warped)
                print(f"ハフ変換による外枠検出と透視変換が完了しました: {output_path}")
                return output_path
    else:
        # 輪郭を近似して角を見つける
        epsilon = 0.02 * cv2.arcLength(max_contour, True)
        approx = cv2.approxPolyDP(max_contour, epsilon, True)
        
        # 長方形に近い形状になるよう、点の数を調整
        if len(approx) != 4:
            # 輪郭の外接矩形を計算
            x, y, w, h = cv2.boundingRect(max_contour)
            
            # マージンを追加
            margin_x = w * margin_percent / 100
            margin_y = h * margin_percent / 100
            
            x = int(x - margin_x)
            y = int(y - margin_y)
            w = int(w + 2 * margin_x)
            h = int(h + 2 * margin_y)
            
            # 画像範囲内に収める
            x = max(0, x)
            y = max(0, y)
            w = min(w, image.shape[1] - x)
            h = min(h, image.shape[0] - y)
            
            # 切り出し
            warped = original[y:y+h, x:x+w]
            
            # 出力ファイル名を生成
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            output_path = f"{base_name}_outline_cutout.jpg"
            
            cv2.imwrite(output_path, warped)
            print(f"バウンディングボックスによる切り出しが完了しました: {output_path}")
            return output_path
        else:
            # 角点を取得
            corners = []
            for point in approx:
                x, y = point[0]
                corners.append((x, y))
            
            # 角点をソート
            corners_array = np.array(corners, dtype=np.float32)
            corners_array = order_points(corners_array)
            
            # 表の中心を計算
            center_x = sum(point[0] for point in corners_array) / 4
            center_y = sum(point[1] for point in corners_array) / 4
            
            # マージンを追加
            corners_with_margin = []
            for point in corners_array:
                dx = point[0] - center_x
                dy = point[1] - center_y
                
                # マージンを加味して拡大
                new_x = center_x + dx * (1 + margin_percent / 100)
                new_y = center_y + dy * (1 + margin_percent / 100)
                
                # 画像範囲内に収める
                new_x = max(0, min(new_x, image.shape[1] - 1))
                new_y = max(0, min(new_y, image.shape[0] - 1))
                
                corners_with_margin.append([new_x, new_y])
            
            corners_with_margin = np.array(corners_with_margin, dtype=np.float32)
            
            # 変換後の画像サイズを計算
            width1 = np.sqrt(((corners_with_margin[1][0] - corners_with_margin[0][0]) ** 2) + 
                            ((corners_with_margin[1][1] - corners_with_margin[0][1]) ** 2))
            width2 = np.sqrt(((corners_with_margin[2][0] - corners_with_margin[3][0]) ** 2) + 
                            ((corners_with_margin[2][1] - corners_with_margin[3][1]) ** 2))
            max_width = max(int(width1), int(width2))
            
            height1 = np.sqrt(((corners_with_margin[3][0] - corners_with_margin[0][0]) ** 2) + 
                             ((corners_with_margin[3][1] - corners_with_margin[0][1]) ** 2))
            height2 = np.sqrt(((corners_with_margin[2][0] - corners_with_margin[1][0]) ** 2) + 
                             ((corners_with_margin[2][1] - corners_with_margin[1][1]) ** 2))
            max_height = max(int(height1), int(height2))
            
            # 透視変換の目標座標
            dst_points = np.array([
                [0, 0],
                [max_width - 1, 0],
                [max_width - 1, max_height - 1],
                [0, max_height - 1]
            ], dtype=np.float32)
            
            # 透視変換行列を計算
            M = cv2.getPerspectiveTransform(corners_with_margin, dst_points)
            
            # 透視変換を適用
            warped = cv2.warpPerspective(original, M, (max_width, max_height))
            
            # 出力ファイル名を生成
            base_name = os.path.splitext(os.path.basename(image_path))[0]
            output_path = f"{base_name}_outline_cutout.jpg"
            
            # 結果を保存
            cv2.imwrite(output_path, warped)
            
            print(f"表検出と透視変換が完了しました: {output_path}")
            return output_path
    
    return None

def order_points(pts):
    # 4つの点を左上、右上、右下、左下の順にソート
    rect = np.zeros((4, 2), dtype="float32")
    
    # 各点の座標和を計算
    s = pts.sum(axis=1)
    # 和が最小の点が左上
    rect[0] = pts[np.argmin(s)]
    # 和が最大の点が右下
    rect[2] = pts[np.argmax(s)]
    
    # 各点の座標差を計算
    diff = np.diff(pts, axis=1)
    # 差が最小の点が右上
    rect[1] = pts[np.argmin(diff)]
    # 差が最大の点が左下
    rect[3] = pts[np.argmax(diff)]
    
    return rect

if __name__ == "__main__":
    import sys
    
    # コマンドライン引数から画像パスを取得するか、デフォルトを使用
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
        # マージンの割合（%）を指定
        margin_percent = 20  # デフォルト20%
        if len(sys.argv) > 2:
            try:
                margin_percent = float(sys.argv[2])
            except ValueError:
                print(f"マージンの値が不正です: {sys.argv[2]}")
                print(f"デフォルト値 {margin_percent}% を使用します")
        
        detect_outer_table(image_path, margin_percent)
    else:
        print("使用方法: python outline_detection.py <画像ファイル> [マージン割合]")