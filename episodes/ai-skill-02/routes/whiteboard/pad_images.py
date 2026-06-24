import os
import sys
import cv2
import numpy as np

def pad_image_to_9_16(img_path, output_path):
    print(f"Processing: {img_path}")
    img = cv2.imread(img_path)
    if img is None:
        print(f"Failed to read: {img_path}")
        return
        
    h, w, c = img.shape
    
    # 我们期望比例是 9:16。
    if w == h:
        new_h = int(w * 16 / 9)  # 1024 -> 1820
        # 获取背景色（取左上角像素作为背景色）
        bg_color = img[10, 10]  # BGR 格式
        
        # 创建 9:16 新大图并填充背景色
        new_img = np.full((new_h, w, c), bg_color, dtype=np.uint8)
        
        # 放置原图：水平居中，垂直偏上放置（以便底部留白放字幕）
        y_offset = (new_h - h) // 3  # (1820 - 1024) // 3 = 265
        new_img[y_offset:y_offset+h, 0:w] = img
        
        cv2.imwrite(output_path, new_img)
        print(f"Saved padded 9:16 image ({w}x{new_h}) to: {output_path}")
    else:
        # 如果已经是 9:16，直接拷贝或不处理
        cv2.imwrite(output_path, img)
        print(f"Image is already {w}x{h}, saved to: {output_path}")

def main():
    if len(sys.argv) < 3:
        print("Usage: python pad_images.py <input_dir> <output_dir>")
        sys.exit(1)
        
    input_dir = sys.argv[1]
    output_dir = sys.argv[2]
    
    os.makedirs(output_dir, exist_ok=True)
    
    for filename in sorted(os.listdir(input_dir)):
        if filename.endswith(".png") or filename.endswith(".jpg"):
            input_path = os.path.join(input_dir, filename)
            output_path = os.path.join(output_dir, filename)
            pad_image_to_9_16(input_path, output_path)

if __name__ == "__main__":
    main()
