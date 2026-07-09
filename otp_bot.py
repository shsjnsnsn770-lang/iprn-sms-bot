import requests
import time
import re
import threading
import os
from flask import Flask
from bs4 import BeautifulSoup

app = Flask('')

@app.route('/')
def home():
    return "IPRN-SMS Global 24/7 Monitoring Bot is Live!"

# ==================== আপনার কনফিগারেশন ====================
TELEGRAM_BOT_TOKEN = "8884098961:AAE1UxFAH60LQaUdnB6q3MKN2VHJ8mw84Q0"
TELEGRAM_CHAT_ID = "-1004358010030"

USERNAME = "dahman69" 
PASSWORD = "z151afag"
# ==========================================================

LOGIN_URL = "https://panel.iprn-sms.com/login"
DATA_URL = "https://panel.iprn-sms.com/premium-number/reports-by-hour/sms"

session = requests.Session()
last_processed_otp = None

def mask_phone_number(phone):
    if not phone: return ""
    phone_str = str(phone).strip().replace("+", "")
    if len(phone_str) <= 7: return f"+{phone_str}"
    return f"+{phone_str[:4]}*****{phone_str[-3:]}"

def get_global_country(phone):
    phone_str = str(phone).strip().replace("+", "")
    
    # পৃথিবীর প্রায় সব দেশের কান্ট্রি কোড ম্যাপিং
    country_map = {
        "880": ("Bangladesh", "🇧🇩"), "91": ("India", "🇮🇳"), "92": ("Pakistan", "🇵🇰"),
        "1": ("USA/Canada", "🇺🇸"), "44": ("United Kingdom", "🇬🇧"), "966": ("Saudi Arabia", "🇸🇦"),
        "971": ("UAE", "🇦🇪"), "60": ("Malaysia", "🇲🇾"), "65": ("Singapore", "🇸🇬"),
        "974": ("Qatar", "🇶🇦"), "965": ("Kuwait", "🇰🇼"), "968": ("Oman", "🇴🇲"),
        "973": ("Bahrain", "🇧🇭"), "962": ("Jordan", "🇯🇴"), "20": ("Egypt", "🇪🇬"),
        "90": ("Turkey", "🇹🇷"), "7": ("Russia/Kazakhstan", "🇷🇺"), "33": ("France", "🇫🇷"),
        "49": ("Germany", "🇩🇪"), "39": ("Italy", "🇮🇹"), "34": ("Spain", "🇪🇸"),
        "41": ("Switzerland", "🇨🇭"), "31": ("Netherlands", "🇳🇱"), "32": ("Belgium", "🇧🇪"),
        "46": ("Sweden", "🇸🇪"), "47": ("Norway", "🇳🇴"), "61": ("Australia", "🇦🇺"),
        "64": ("New Zealand", "🇳🇿"), "81": ("Japan", "🇯🇵"), "82": ("South Korea", "🇰🇷"),
        "86": ("China", "🇨🇳"), "62": ("Indonesia", "🇮🇩"), "66": ("Thailand", "🇹🇭"),
        "63": ("Philippines", "🇵🇭"), "84": ("Vietnam", "🇻🇳"), "94": ("Sri Lanka", "🇱🇰"),
        "977": ("Nepal", "🇳🇵"), "960": ("Maldives", "🇲🇻"), "55": ("Brazil", "🇧🇷"),
        "52": ("Mexico", "🇲🇽"), "54": ("Argentina", "🇦🇷"), "212": ("Morocco", "🇲🇦"),
        "213": ("Algeria", "🇩🇿"), "216": ("Tunisia", "🇹🇳"), "964": ("Iraq", "🇮🇶"),
        "961": ("Lebanon", "🇱🇧"), "963": ("Syria", "🇸🇾"), "972": ("Israel", "🇮🇱"),
        "967": ("Yemen", "🇾🇪"), "234": ("Nigeria", "🇳🇬"), "254": ("Kenya", "🇰🇪"),
        "27": ("South Africa", "🇿🇦"), "233": ("Ghana", "🇬🇭"), "218": ("Libya", "🇱🇾"),
        "249": ("Sudan", "🇸🇩"), "251": ("Ethiopia", "🇪🇹"), "256": ("Uganda", "🇺🇬"),
        "236": ("Central African Rep.", "🇨🇫"), "241": ("Gabon", "🇬🇦"), "994": ("Azerbaijan", "🇦🇿"),
        "992": ("Tajikistan", "🇹🇯"), "993": ("Turkmenistan", "🇹🇲"), "996": ("Kyrgyzstan", "🇰🇬"),
        "998": ("Uzbekistan", "🇺🇿"), "380": ("Ukraine", "🇺🇦"), "48": ("Poland", "🇵🇱"),
        "420": ("Czech Republic", "🇨🇿"), "40": ("Romania", "🇷🇴"), "36": ("Hungary", "🇭🇺"),
        "30": ("Greece", "🇬🇷"), "351": ("Portugal", "🇵🇹"), "353": ("Ireland", "🇮🇪"),
        "358": ("Finland", "🇫🇮"), "45": ("Denmark", "🇩🇰"), "43": ("Austria", "🇦🇹")
    }
    
    # ৩ সংখ্যা থেকে ১ সংখ্যার প্রিফিক্স মিলিয়ে দেশ চেক করবে
    for length in [3, 2, 1]:
        prefix = phone_str[:length]
        if prefix in country_map:
            return country_map[prefix]
            
    return "International (Global)", "🌍"

def extract_otp(message):
    match = re.search(r'\b\d{4,8}\b', message)
    return match.group(0) if match else ""

def send_telegram_message(text):
    telegram_url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {"chat_id": TELEGRAM_CHAT_ID, "text": text, "parse_mode": "Markdown"}
    try: requests.post(telegram_url, json=payload, timeout=10)
    except Exception as e: print(f"Telegram Error: {e}")

def login_to_panel():
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        session.get(LOGIN_URL, headers=headers, timeout=15)
        
        payload = {
            "username": USERNAME,      
            "password": PASSWORD
        }
        session.post(LOGIN_URL, data=payload, headers=headers, timeout=15)
        print("IPRN প্যানেলে সফলভাবে লগইন রিকোয়েস্ট পাঠানো হয়েছে!")
    except Exception as e:
        print(f"লগইন এরর: {e}")

def fetch_iprn_sms():
    global last_processed_otp
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    
    try:
        response = session.get(DATA_URL, headers=headers, timeout=15)
        
        if "login" in response.url.lower() or response.status_code == 401:
            print("IPRN প্যানেল সেশন আউট! পুনরায় লগইন করা হচ্ছে...")
            login_to_panel()
            return

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            table = soup.find('table') 
            if not table: return
                
            rows = table.find_all('tr')[1:] 
            if not rows: return

            latest_row = rows[0]
            cols = latest_row.find_all('td')
            
            if len(cols) >= 3:
                sender = cols[0].text.strip()
                receiver = cols[1].text.strip()
                message = cols[2].text.strip()
                
                if any(k in message.lower() for k in ["otp", "code", "verification", "pin"]):
                    otp_code = extract_otp(message)
                    current_uid = f"{receiver}_{otp_code}"
                    
                    if current_uid != last_processed_otp:
                        last_processed_otp = current_uid
                        
                        country_name, country_flag = get_global_country(receiver)
                        masked_number = mask_phone_number(receiver)
                        service_name = sender.upper() if sender else "IPRN SERVICE"
                        
                        alert_text = (
                            f"💥 {country_name} {service_name} OTP Detected\n\n"
                            f"📞 **Number:** `{masked_number}`\n"
                            f"🔑 **OTP:** `{otp_code}`\n"
                            f"🛠 **Service:** {service_name}\n"
                            f"🌍 **Country:** {country_name} {country_flag}\n\n"
                            f"✉️ **Message:**\n"
                            f"`{message}`"
                        )
                        send_telegram_message(alert_text)
                        print("IPRN প্যানেল থেকে সফলভাবে ওটিপি ফরোয়ার্ড করা হয়েছে।")
                        
    except Exception as e:
        print(f"স্ক্র্যাপিং লুপ এরর: {e}")

def main_loop():
    login_to_panel()
    while True:
        fetch_iprn_sms()
        time.sleep(5) 

if __name__ == "__main__":
    t = threading.Thread(target=main_loop, daemon=True)
    t.start()
    
    port = int(os.environ.get("PORT", 10000))
    app.run(host='0.0.0.0', port=port)
