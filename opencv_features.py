import cv2
import numpy as np

# Color mapping helper
COLOR_PALETTE = {
    "Black": [25, 25, 25],
    "White": [240, 240, 240],
    "Grey": [128, 128, 128],
    "Red": [30, 30, 210],
    "Blue": [200, 50, 0],
    "Navy Blue": [120, 40, 15],
    "Sky Blue": [220, 160, 50],
    "Olive Green": [45, 110, 65],
    "Forest Green": [35, 140, 35],
    "Beige / Cream": [190, 220, 235],
    "Maroon": [30, 20, 128],
    "Yellow": [40, 220, 250]
}

def detect_color_name(bgr_color):
    min_dist = float("inf")
    best_color = "Black"
    for name, palette_bgr in COLOR_PALETTE.items():
        dist = np.linalg.norm(np.array(bgr_color) - np.array(palette_bgr))
        if dist < min_dist:
            min_dist = dist
            best_color = name
    return best_color

def extract_features_opencv(image_path):
    """
    OpenCV dominant color extraction: Resize -> HSV conversion -> Dominant BGR -> Color Name.
    """
    image = cv2.imread(image_path)
    if image is None:
        print(f"❌ Image load failed: {image_path}")
        return None, "Grey"

    image_resized = cv2.resize(image, (150, 150))
    img_hsv = cv2.cvtColor(image_resized, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([img_hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])

    pixels = np.float32(image_resized.reshape(-1, 3))
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
    _, labels, centers = cv2.kmeans(pixels, 3, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)

    counts = np.bincount(labels.flatten())
    dominant_bgr = centers[np.argmax(counts)].astype(int)
    color_name = detect_color_name(dominant_bgr)

    feature_vector = np.hstack([hist.flatten(), dominant_bgr])
    print(f"✅ OpenCV Feature Extraction Complete! Detected color: {color_name}")

    return feature_vector, color_name
