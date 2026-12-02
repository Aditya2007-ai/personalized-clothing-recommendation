import cv2
import numpy as np
import random

def extract_features_opencv(image_path):
    
    image =cv2.read(image_path)
    if image is None:
        print("❌ Image load nahi ho paya. Check karein ki path sahi hai ya nahi.")
        return None
   
    image_resized= cv2.resize(image, (150,150))

    img_hsv= cv2.cvtColor(image_resized, cv2.COLOR_BGR2HSV)

    hist = cv2.calcHist([img_hsv], [0, 1], None, [16,16], [0, 180, 0, 256])

    pixels = np.float32(image_resized.reshape(-1, 3))
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 10, 1.0)
    _, labels, centers = cv2.kmeans(pixels, 3, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)

    counts= np.bincount(labels.flatten())
    dominant_color= centers[np.argmax(counts)].astype(int)

    feature_vector= np.hstack([hist,dominant_color])

    print(f"✅ OpenCV Feature Extraction Complete! Total vector length: {len(feature_vector)}")
    print(f"🎨 Dominant BGR Color: {dominant_color.tolist()}")

    return feature_vector

if __name__ == "__main__":
    # Apne folder me rakhi hui photo ka naam yahan likhein:
    test_file = "test_shirt.jpg"
    vector = extract_features_opencv(test_file)