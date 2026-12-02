from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
import pandas as pd
import os
import json
import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests

# Local Custom Modules
from weather_service import get_live_weather_by_coords
from style_matcher import filter_clothes_by_weather, calulate_match_score
from opencv_features import extract_features_opencv

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "my_wardrobe.csv")
CALENDAR_FILE = os.path.join(BASE_DIR, "calendar_schedule.json")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# ==========================================
# 📧 REAL GMAIL SMTP CONFIGURATION
# ==========================================
SENDER_EMAIL = "aditya.aditya_cs.aiml25@gla.ac.in"
SENDER_PASSWORD = "your_16_digit_app_password_here" 

pending_otps = {}

def send_real_email_otp(recipient_email, otp_code, user_name):
    try:
        msg = MIMEMultipart()
        msg['From'] = f"OptiWear AI Atelier <{SENDER_EMAIL}>"
        msg['To'] = recipient_email
        msg['Subject'] = f"🔑 OptiWear Security Verification Code: {otp_code}"
        
        body = f"""Dear {user_name},

Welcome to OptiWear — Personalized AI Wardrobe & Stylist.

Your 6-digit one-time access verification code is:

===========================
👉   {otp_code}   👈
===========================

This code is valid for 10 minutes. Please do not share this OTP.

Best Regards,
Atelier Stylist Team, OptiWear AI Project
"""
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP("smtp.gmail.com", 587, timeout=6)
        server.starttls()
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(msg)
        server.quit()
        print(f"📧 [SMTP SUCCESS] OTP {otp_code} delivered to {recipient_email}")
        return True
    except Exception as e:
        print(f"🔑 [BACKUP OTP]: {otp_code}")
        return False

# ==========================================
# 🗄️ DATABASE & CALENDAR STORAGE HELPERS
# ==========================================
DEFAULT_WARDROBE = [
    {"id": 1, "item_name": "Red Cotton Shirt", "type": "Topwear", "occasion": "Casual", "min_temp": 15, "max_temp": 38, "last_worn_days": 10, "image_path": ""},
    {"id": 2, "item_name": "White Formal Shirt", "type": "Topwear", "occasion": "Formal", "min_temp": 15, "max_temp": 38, "last_worn_days": 2, "image_path": ""},
    {"id": 3, "item_name": "Green Linen Shirt", "type": "Topwear", "occasion": "Casual", "min_temp": 15, "max_temp": 38, "last_worn_days": 8, "image_path": ""},
    {"id": 4, "item_name": "Black Party Shirt", "type": "Topwear", "occasion": "Party", "min_temp": 15, "max_temp": 38, "last_worn_days": 5, "image_path": ""},
    {"id": 5, "item_name": "Black Chinos", "type": "Bottomwear", "occasion": "Formal", "min_temp": 15, "max_temp": 38, "last_worn_days": 12, "image_path": ""},
    {"id": 6, "item_name": "Blue Jeans", "type": "Bottomwear", "occasion": "Casual", "min_temp": 15, "max_temp": 38, "last_worn_days": 1, "image_path": ""},
    {"id": 7, "item_name": "Grey Trousers", "type": "Bottomwear", "occasion": "Casual", "min_temp": 15, "max_temp": 38, "last_worn_days": 6, "image_path": ""}
]

def get_db():
    if not os.path.exists(DB_FILE):
        df = pd.DataFrame(DEFAULT_WARDROBE)
        df.to_csv(DB_FILE, index=False)
        return df
    df = pd.read_csv(DB_FILE)
    if 'last_worn_days' not in df.columns:
        df['last_worn_days'] = 10
    if 'image_path' not in df.columns:
        df['image_path'] = ""
    df.to_csv(DB_FILE, index=False)
    return df

def get_calendar_data():
    if not os.path.exists(CALENDAR_FILE):
        with open(CALENDAR_FILE, 'w') as f:
            json.dump({}, f)
        return {}
    try:
        with open(CALENDAR_FILE, 'r') as f:
            return json.load(f)
    except Exception:
        return {}

def save_calendar_data(data):
    with open(CALENDAR_FILE, 'w') as f:
        json.dump(data, f, indent=2)

@app.route('/')
def index():
    return render_template('cloth.html')

# ==========================================
# 🔐 AUTHENTICATION ENDPOINTS
# ==========================================
@app.route('/api/send_otp', methods=['POST'])
def handle_send_otp():
    try:
        data = request.get_json() or {}
        email = data.get('email', '').strip()
        name = data.get('name', '').strip() or "Aditya"
        
        if not email or "@" not in email:
            return jsonify({"status": "error", "message": "Valid email address required."})
            
        otp = str(random.randint(100000, 999999))
        pending_otps[email] = otp
        
        email_sent = send_real_email_otp(email, otp, name)
        if email_sent:
            return jsonify({"status": "success", "message": f"Code sent to {email}"})
        else:
            return jsonify({"status": "warning", "otp": otp, "message": "SMTP offline backup code active."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/verify_otp', methods=['POST'])
def handle_verify_otp():
    try:
        data = request.get_json() or {}
        email = data.get('email', '').strip()
        user_otp = data.get('otp', '').strip()
        
        if email in pending_otps and pending_otps[email] == user_otp:
            pending_otps.pop(email, None)
            return jsonify({"status": "success"})
        elif user_otp == pending_otps.get(email):
            return jsonify({"status": "success"})
        else:
            return jsonify({"status": "error", "message": "Incorrect verification code!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

# ==========================================
# 🌦️ REAL-TIME GEOLOCATION ROUTE
# ==========================================
@app.route('/api/get_weather_by_coords', methods=['POST'])
def fetch_weather_by_coords():
    try:
        data = request.get_json() or {}
        lat = data.get('latitude')
        lon = data.get('longitude')
        
        city = "Current Location"
        try:
            headers = {'User-Agent': 'OptiWearAtelierApp'}
            geo_res = requests.get(f"https://nominatim.openstreetmap.org/reverse?format=json&lat={lat}&lon={lon}", headers=headers, timeout=3)
            if geo_res.status_code == 200:
                address = geo_res.json().get('address', {})
                city = address.get('city') or address.get('town') or address.get('suburb') or address.get('county') or "Current Location"
        except Exception as e:
            print("Reverse geocoding notice:", e)

        temp, condition = get_live_weather_by_coords(lat, lon)
        return jsonify({"status": "success", "city": city, "temp": temp, "condition": condition})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

# ==========================================
# 📸 OPENCV IMAGE UPLOAD & INGESTION
# ==========================================
@app.route('/api/upload_photo', methods=['POST'])
def upload_photo():
    try:
        if 'photo' not in request.files:
            return jsonify({"status": "error", "message": "No photo provided."})
        file = request.files['photo']
        if file.filename == '':
            return jsonify({"status": "error", "message": "No file selected."})

        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)
        unique_filename = f"{name}_{random.randint(1000, 9999)}{ext}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)

        # OpenCV Dominant Color & Category
        _, detected_color = extract_features_opencv(filepath)
        fn_lower = filename.lower()
        cat = "Bottomwear" if any(x in fn_lower for x in ["pant", "jeans", "trouser", "chino", "short", "cargo", "lower"]) else "Topwear"
        item_name = f"{detected_color} Chinos" if cat == "Bottomwear" else f"{detected_color} Cotton Shirt"

        db_image_path = f"/static/uploads/{unique_filename}"

        df = get_db()
        new_id = int(df['id'].max() + 1) if not df.empty and 'id' in df.columns and not df['id'].isna().all() else 1
        
        new_row = pd.DataFrame([{
            "id": new_id, 
            "item_name": item_name, 
            "type": cat, 
            "occasion": "Casual", 
            "min_temp": 15, 
            "max_temp": 38, 
            "last_worn_days": 10,
            "image_path": db_image_path
        }])
        
        df = pd.concat([df, new_row], ignore_index=True)
        df.to_csv(DB_FILE, index=False)

        return jsonify({"status": "success", "item_name": item_name, "message": f"Detected {detected_color}!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

# ==========================================
# 👕 PHOTO-PRIORITY OPTIMIZER ENGINE
# ==========================================
def solve_outfit_optimization(tops_df, bottoms_df):
    """
    Mathematical Optimization:
    Maximizes style harmony while penalizing repetition and heavily prioritizing REAL UPLOADED PHOTOS (+100 score)!
    """
    best_pair = (tops_df.iloc[0], bottoms_df.iloc[0])
    best_score = -99999
    
    for _, t in tops_df.iterrows():
        t_p = 30 if t.get('last_worn_days', 10) < 3 else 0
        # Photo Bonus: Real uploaded photos get +100 priority!
        t_has_img = 100 if (pd.notna(t.get('image_path')) and str(t.get('image_path')).strip() not in ['', 'nan']) else 0
        
        for _, b in bottoms_df.iterrows():
            b_p = 30 if b.get('last_worn_days', 10) < 3 else 0
            b_has_img = 100 if (pd.notna(b.get('image_path')) and str(b.get('image_path')).strip() not in ['', 'nan']) else 0
            
            similarity = calulate_match_score(t['item_name'], b['item_name'])
            effective_score = similarity - (t_p + b_p) + (t_has_img + b_has_img)
            
            if effective_score > best_score:
                best_score = effective_score
                best_pair = (t, b)
                
    print(f"✨ [AI Recommended]: {best_pair[0]['item_name']} + {best_pair[1]['item_name']}")
    return best_pair[0], best_pair[1]

@app.route('/api/add_item', methods=['POST'])
def add_item():
    try:
        data = request.get_json() or {}
        desc = data.get('description', '').strip()
        if not desc:
            return jsonify({"status": "error", "message": "No description provided."})
        
        anchors = {"shirt", "tshirt", "t-shirt", "tee", "top", "hoodie", "jacket", "blazer", "sweater", "kurta",
                   "pant", "pants", "jeans", "trouser", "trousers", "chino", "chinos", "short", "shorts", "lower"}
        words = desc.split()
        items, current_chunk = [], []
        for word in words:
            clean_word = word.lower().strip(",.!?\"'")
            current_chunk.append(word)
            if clean_word in anchors:
                items.append(" ".join(current_chunk).strip())
                current_chunk = []
        if current_chunk:
            rem = " ".join(current_chunk).strip()
            if rem: items.append(rem)

        df = get_db()
        for item in items:
            new_id = int(df['id'].max() + 1) if not df.empty and 'id' in df.columns and not df['id'].isna().all() else 1
            item_l = item.lower()
            cat = "Bottomwear" if any(x in item_l for x in ["pant", "jeans", "trouser", "chino", "short", "cargo"]) else "Topwear"
            new_row = pd.DataFrame([{
                "id": new_id, 
                "item_name": item.title(), 
                "type": cat, 
                "occasion": "Casual", 
                "min_temp": 15, 
                "max_temp": 38, 
                "last_worn_days": 10,
                "image_path": ""
            }])
            df = pd.concat([df, new_row], ignore_index=True)
        df.to_csv(DB_FILE, index=False)
        return jsonify({"status": "success", "message": f"Added {len(items)} items."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

@app.route('/api/recommend', methods=['POST'])
def recommend_outfit():
    try:
        data = request.get_json() or {}
        occasion = data.get('occasion', 'Casual')
        
        # Load the actual database containing your uploaded photos!
        df = get_db()
            
        if df.empty:
            return jsonify({"status": "error", "message": "Wardrobe is empty. Please upload photos or add clothes!"})

        # Filter by occasion if both tops and bottoms exist, else fallback to full wardrobe
        occ_df = df[df['occasion'].str.lower() == occasion.lower()]
        active_df = occ_df if (not occ_df[occ_df['type'] == 'Topwear'].empty and not occ_df[occ_df['type'] == 'Bottomwear'].empty) else df

        tops = active_df[active_df['type'] == 'Topwear']
        bottoms = active_df[active_df['type'] == 'Bottomwear']
        
        if tops.empty or bottoms.empty:
            return jsonify({
                "status": "error", 
                "message": "Need at least 1 Topwear (shirt/tee) and 1 Bottomwear (pant/jeans) to recommend an outfit!"
            })
            
        top_selected, bottom_selected = solve_outfit_optimization(tops, bottoms)
        score = calulate_match_score(top_selected['item_name'], bottom_selected['item_name'])
        
        # Retrieve the REAL saved image path from uploads folder!
        top_img = str(top_selected['image_path']) if ('image_path' in top_selected and pd.notna(top_selected['image_path']) and str(top_selected['image_path']).strip() not in ['', 'nan']) else ''
        bottom_img = str(bottom_selected['image_path']) if ('image_path' in bottom_selected and pd.notna(bottom_selected['image_path']) and str(bottom_selected['image_path']).strip() not in ['', 'nan']) else ''
        
        return jsonify({
            "status": "success",
            "topwear": top_selected['item_name'],
            "bottomwear": bottom_selected['item_name'],
            "match_score": f"{score}%",
            "top_image": top_img,
            "bottom_image": bottom_img
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

# ==========================================
# 📅 CALENDAR SCHEDULE ENDPOINTS
# ==========================================
@app.route('/api/calendar_schedule', methods=['GET', 'POST'])
def handle_calendar_schedule():
    if request.method == 'GET':
        return jsonify({"status": "success", "schedule": get_calendar_data()})
        
    try:
        data = request.get_json() or {}
        day = str(data.get('day'))
        topwear = data.get('topwear', '').strip()
        bottomwear = data.get('bottomwear', '').strip()
        occasion = data.get('occasion', 'Casual')
        
        if not day or not topwear or not bottomwear:
            return jsonify({"status": "error", "message": "Day, Topwear and Bottomwear are required."})
            
        cal = get_calendar_data()
        cal[day] = {
            "topwear": topwear,
            "bottomwear": bottomwear,
            "occasion": occasion,
            "date_label": f"Nov {day}, 2026"
        }
        save_calendar_data(cal)
        
        return jsonify({
            "status": "success", 
            "message": f"Outfit scheduled successfully!",
            "schedule": cal
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})

if __name__ == '__main__':
    app.run(debug=True, use_reloader=False, port=5000)
