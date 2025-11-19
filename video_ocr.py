import os
import cv2
import json
import subprocess
from PIL import Image, ImageDraw, ImageFont

# ==============================
# CONFIG — SỬA 3 DÒNG NÀY
# ==============================
VIDEO_PATH = "./Desktop/surya/video/test.mp4"
WORK_DIR = "./Desktop/surya/video_process"
SURYA_CMD = "surya_ocr"  # hoặc "python -m surya.ocr" tùy bạn cài đặt
FPS = 30  # FPS của video đầu ra
# ==============================

FRAMES_DIR = os.path.join(WORK_DIR, "frames")
OVERLAY_DIR = os.path.join(WORK_DIR, "overlay")
JSON_DIR = os.path.join(FRAMES_DIR, "frames")  # nơi Surya OCR lưu JSON mỗi frame
FINAL_VIDEO = os.path.join(WORK_DIR, "video_ocr_output.mp4")

os.makedirs(FRAMES_DIR, exist_ok=True)
os.makedirs(OVERLAY_DIR, exist_ok=True)

# =========================================================
# STEP 1 — EXTRACT FRAMES FROM VIDEO
# =========================================================
def extract_frames():
    print("➡ Extracting frames...")
    cap = cv2.VideoCapture(VIDEO_PATH)
    frame_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_path = os.path.join(FRAMES_DIR, f"frame_{frame_count:05d}.jpg")
        cv2.imwrite(frame_path, frame)
        frame_count += 1

    cap.release()
    print(f"✔ Extracted {frame_count} frames.")

# =========================================================
# STEP 2 — RUN SURYA OCR ON FRAMES
# =========================================================
def run_surya_ocr():
    print("➡ Running Surya OCR on frames...")
    cmd = f'{SURYA_CMD} --images "{FRAMES_DIR}" --output_dir "{FRAMES_DIR}"'
    result = subprocess.run(cmd, shell=True)
    if result.returncode != 0:
        raise RuntimeError("[ERROR] Surya OCR thất bại. Kiểm tra lại command.")
    print("✔ OCR done.")

# =========================================================
# STEP 3 — DRAW BOXES ON FRAMES
# =========================================================
def draw_overlay():
    print("➡ Drawing bounding boxes + text...")

    json_files = [f for f in os.listdir(JSON_DIR) if f.endswith(".json")]
    if not json_files:
        raise RuntimeError("[ERROR] Không tìm thấy JSON OCR nào trong thư mục frames.")

    for jf in sorted(json_files):
        json_path = os.path.join(JSON_DIR, jf)
        with open(json_path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                print(f"[SKIP] JSON bị lỗi: {jf}")
                continue

        frame_name = jf.replace(".json", "")
        frame_path = os.path.join(FRAMES_DIR, f"{frame_name}.jpg")
        if not os.path.exists(frame_path):
            print(f"[SKIP] Frame không tồn tại: {frame_name}")
            continue

        img = Image.open(frame_path)
        draw = ImageDraw.Draw(img)

        # Font chữ to, màu trắng với viền đen
        try:
            font = ImageFont.truetype("Arial.ttf", 28)
        except:
            font = ImageFont.load_default()

        for page in data:
            for line in page.get("text_lines", []):
                bbox = line.get("bbox")
                text = line.get("text", "").strip()
                if not bbox or not text:
                    continue

                # Vẽ bounding box đỏ
                draw.rectangle(bbox, outline="red", width=3)

                # Vẽ text trên bbox, trắng với stroke đen
                tx, ty = bbox[0], bbox[1] - 32
                draw.text((tx, ty), text, fill="white", font=font,
                          stroke_width=2, stroke_fill="black")

        out_path = os.path.join(OVERLAY_DIR, f"{frame_name}.jpg")
        img.save(out_path)

    print("✔ Overlay frames saved (với text).")

# =========================================================
# STEP 4 — REBUILD VIDEO WITH OVERLAY
# =========================================================
def rebuild_video():
    overlay_files = sorted([f for f in os.listdir(OVERLAY_DIR) if f.endswith(".jpg")])
    if not overlay_files:
        raise RuntimeError("[ERROR] Không có frames overlay để tạo video.")

    sample_frame = os.path.join(OVERLAY_DIR, overlay_files[0])
    img = cv2.imread(sample_frame)
    height, width, _ = img.shape

    out = cv2.VideoWriter(
        FINAL_VIDEO,
        cv2.VideoWriter_fourcc(*"mp4v"),
        FPS,
        (width, height)
    )

    for fname in overlay_files:
        frame_path = os.path.join(OVERLAY_DIR, fname)
        img = cv2.imread(frame_path)
        out.write(img)

    out.release()
    print("✔ Final video saved:", FINAL_VIDEO)

# =========================================================
# MAIN
# =========================================================
if __name__ == "__main__":
    extract_frames()
    run_surya_ocr()
    draw_overlay()
    rebuild_video()
    print("\n🎉 DONE! Video OCR overlay đã hoàn tất.")
