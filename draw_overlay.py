import os
import json
from PIL import Image, ImageDraw, ImageFont

# ====== PATH CỦA BẠN ======
INPUT_DIR = "./Desktop/surya/surya/ocr_input"
RESULT_JSON = "./Desktop/surya/surya/results/surya/ocr_input/results.json"
OUTPUT_DIR = "./Desktop/surya/overlay_output"

# ----- Tạo folder output nếu chưa có -----
os.makedirs(OUTPUT_DIR, exist_ok=True)

# ----- Load kết quả JSON -----
with open(RESULT_JSON, "r", encoding="utf-8") as f:
    data = json.load(f)

# ----- Hàm tìm file gần đúng -----
def find_image_file(key_name):
    for f in os.listdir(INPUT_DIR):
        if f.startswith(key_name):
            return os.path.join(INPUT_DIR, f)
    return None

# ----- Vẽ bounding box -----
for img_key, pages in data.items():
    img_path = find_image_file(img_key)
    if not img_path:
        print(f"[SKIP] Không tìm thấy ảnh cho {img_key}")
        continue

    img = Image.open(img_path)
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 92)  # chữ to hơn
    except:
        font = ImageFont.load_default()

    for page in pages:
        for line in page.get("text_lines", []):
            bbox = line.get("bbox")  # [x1, y1, x2, y2]
            if bbox:
                draw.rectangle(bbox, outline="red", width=5)
                # Vẽ text trên ảnh, màu trắng, tránh ra ngoài ảnh
                text_x = max(bbox[0], 0)
                text_y = max(bbox[1]-26, 0)  # chữ to hơn nên để cao hơn
                draw.text((text_x, text_y), line.get("text", ""), fill="white", font=font)

    # Lưu ảnh overlay
    out_path = os.path.join(OUTPUT_DIR, f"{os.path.basename(img_path).split('.')[0]}_overlay.jpg")
    img.save(out_path)
    print(f"[DONE] {out_path}")
