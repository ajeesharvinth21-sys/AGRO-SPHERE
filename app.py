from flask import Flask, render_template, request, jsonify
import sqlite3
import os
import sys

# Ensure we are in the correct directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'kisan-dost-matrix-secret'

DB_PATH = os.path.join(BASE_DIR, 'farmers_market.db')

CROPS = [
    {"en": "Tomato", "tm": "தக்காளி"}, {"en": "Onion", "tm": "வெங்காயம்"},
    {"en": "Rice", "tm": "அரிசி"}, {"en": "Wheat", "tm": "கோதுமை"},
    {"en": "Maize", "tm": "மக்காச்சோளம்"}, {"en": "Sugarcane", "tm": "கரும்பு"},
    {"en": "Cotton", "tm": "பருத்தி"}, {"en": "Chilli", "tm": "மிளகாய்"},
    {"en": "Groundnut", "tm": "வேர்க்கடலை"}, {"en": "Banana", "tm": "வாழைப்பழம்"}
]

MARKET_MAP = [
    {"en": "Koyambedu (Chennai)", "tm": "கோயம்பேடு (சென்னை)"},
    {"en": "Salem", "tm": "சேலம்"},
    {"en": "Trichy", "tm": "திருச்சி"},
    {"en": "Madurai", "tm": "மதுரை"},
    {"en": "Coimbatore", "tm": "கோயம்புத்தூர்"},
    {"en": "Erode", "tm": "ஈரோடு"},
    {"en": "Thanjavur", "tm": "தஞ்சாவூர்"},
    {"en": "Tirunelveli", "tm": "திருநெல்வேலி"},
    {"en": "Vellore", "tm": "வேலூர்"},
    {"en": "Dindigul", "tm": "திண்டுக்கல்"},
    {"en": "Kanyakumari", "tm": "கன்னியாகுமரி"}
]

MARKETS = [m["en"] for m in MARKET_MAP]

# Transport Cost Matrix (Origin -> Destination)
# Values are mock estimates for ₹ per trip
TRANSPORT_MATRIX = {
    "Koyambedu (Chennai)": {"Koyambedu (Chennai)": 500, "Salem": 2500, "Trichy": 2800, "Madurai": 3500, "Coimbatore": 3800, "Erode": 3200, "Thanjavur": 2700, "Tirunelveli": 4500, "Vellore": 1200, "Dindigul": 3200, "Kanyakumari": 5500},
    "Salem": {"Koyambedu (Chennai)": 2500, "Salem": 400, "Trichy": 1800, "Madurai": 2400, "Coimbatore": 2200, "Erode": 1200, "Thanjavur": 2500, "Tirunelveli": 3800, "Vellore": 2200, "Dindigul": 1600, "Kanyakumari": 3500},
    "Trichy": {"Koyambedu (Chennai)": 2800, "Salem": 1800, "Trichy": 400, "Madurai": 1500, "Coimbatore": 2500, "Erode": 2000, "Thanjavur": 800, "Tirunelveli": 3000, "Vellore": 2500, "Dindigul": 1200, "Kanyakumari": 3000},
    "Madurai": {"Koyambedu (Chennai)": 3500, "Salem": 2400, "Trichy": 1500, "Madurai": 400, "Coimbatore": 2500, "Erode": 2200, "Thanjavur": 1800, "Tirunelveli": 2200, "Vellore": 3200, "Dindigul": 800, "Kanyakumari": 2000},
    "Coimbatore": {"Koyambedu (Chennai)": 3800, "Salem": 2200, "Trichy": 2500, "Madurai": 2500, "Coimbatore": 400, "Erode": 1000, "Thanjavur": 3000, "Tirunelveli": 3500, "Vellore": 3500, "Dindigul": 2000, "Kanyakumari": 3200},
    "Erode": {"Koyambedu (Chennai)": 3200, "Salem": 1200, "Trichy": 2000, "Madurai": 2200, "Coimbatore": 1000, "Erode": 400, "Thanjavur": 2600, "Tirunelveli": 3600, "Vellore": 3000, "Dindigul": 1800, "Kanyakumari": 3000},
    "Thanjavur": {"Koyambedu (Chennai)": 2700, "Salem": 2500, "Trichy": 800, "Madurai": 1800, "Coimbatore": 3000, "Erode": 2600, "Thanjavur": 400, "Tirunelveli": 2800, "Vellore": 2800, "Dindigul": 1600, "Kanyakumari": 3200},
    "Tirunelveli": {"Koyambedu (Chennai)": 4500, "Salem": 3800, "Trichy": 3000, "Madurai": 2200, "Coimbatore": 3500, "Erode": 3600, "Thanjavur": 2800, "Tirunelveli": 400, "Vellore": 4200, "Dindigul": 2600, "Kanyakumari": 1000},
    "Vellore": {"Koyambedu (Chennai)": 1200, "Salem": 2200, "Trichy": 2500, "Madurai": 3200, "Coimbatore": 3500, "Erode": 3000, "Thanjavur": 2800, "Tirunelveli": 4200, "Vellore": 400, "Dindigul": 3000, "Kanyakumari": 5200},
    "Dindigul": {"Koyambedu (Chennai)": 3200, "Salem": 1600, "Trichy": 1200, "Madurai": 800, "Coimbatore": 2000, "Erode": 1800, "Thanjavur": 1600, "Tirunelveli": 2600, "Vellore": 3000, "Dindigul": 400, "Kanyakumari": 2400},
    "Kanyakumari": {"Koyambedu (Chennai)": 5500, "Salem": 3500, "Trichy": 3000, "Madurai": 2000, "Coimbatore": 3200, "Erode": 3000, "Thanjavur": 3200, "Tirunelveli": 1000, "Vellore": 5200, "Dindigul": 2400, "Kanyakumari": 400}
}

# Mock Price Data
TN_MARKET_DATA = {
    "Tomato": {"Koyambedu (Chennai)": 28, "Salem": 24, "Trichy": 26, "Madurai": 25, "Coimbatore": 27, "Erode": 23, "Thanjavur": 25, "Tirunelveli": 24, "Vellore": 26, "Dindigul": 23, "Kanyakumari": 25},
    "Onion": {"Koyambedu (Chennai)": 35, "Salem": 32, "Trichy": 33, "Madurai": 31, "Coimbatore": 34, "Erode": 30, "Thanjavur": 32, "Tirunelveli": 31, "Vellore": 33, "Dindigul": 30, "Kanyakumari": 32},
    "Rice": {"Koyambedu (Chennai)": 52, "Salem": 50, "Trichy": 54, "Madurai": 51, "Coimbatore": 53, "Erode": 49, "Thanjavur": 55, "Tirunelveli": 52, "Vellore": 51, "Dindigul": 50, "Kanyakumari": 53}
}
# Default for others
for crop in CROPS:
    if crop["en"] not in TN_MARKET_DATA:
        TN_MARKET_DATA[crop["en"]] = {m: 40 for m in MARKETS}

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('CREATE TABLE IF NOT EXISTS listings (id INTEGER PRIMARY KEY AUTOINCREMENT, crop_name TEXT, quantity REAL, price REAL, location TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

MARKET_LIST_BILINGUAL = [
    "Koyambedu (Chennai) – கோயம்பேடு",
    "Salem – சேலம்",
    "Trichy – திருச்சி",
    "Madurai – மதுரை",
    "Coimbatore – கோயம்புத்தூர்",
    "Erode – ஈரோடு",
    "Thanjavur – தஞ்சாவூர்",
    "Tirunelveli – திருநெல்வேலி",
    "Vellore – வேலூர்",
    "Dindigul – திண்டுக்கல்",
    "Kanyakumari – கன்னியாகுமரி"
]

@app.route('/login')
def login_page():
    return render_template('login.html')

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/profile')
def profile_page():
    return render_template('profile.html')

@app.route('/api/crops', methods=['GET'])
def get_crops():
    return jsonify({"crops": CROPS, "markets": MARKET_MAP})

@app.route('/get_markets', methods=['GET'])
def get_markets():
    return jsonify(MARKET_LIST_BILINGUAL)

@app.route('/compare_markets', methods=['POST'])
def compare_markets():
    try:
        data = request.json
        origin = data.get('origin_location') or data.get('origin') # Support both keys
        crop = data.get('crop')
        quantity = float(data.get('quantity', 0))
        selected_raw = data.get('selected_markets', [])

        if not selected_raw:
            return jsonify({"error": "No markets selected"}), 400
        if not origin:
            return jsonify({"error": "Origin location missing"}), 400
        if not crop:
            return jsonify({"error": "Crop not selected"}), 400

        market_prices = TN_MARKET_DATA.get(crop, TN_MARKET_DATA["Tomato"])
        results = []
        best_profit = -float('inf')
        best_market_str = None

        for raw_name in selected_raw:
            # Map bilingual back to internal logic name
            en_name = raw_name.split(' – ')[0].strip()
            
            if en_name in market_prices:
                price_pkg = market_prices[en_name]
                t_cost = TRANSPORT_MATRIX.get(origin, {}).get(en_name, 5000)
                revenue = price_pkg * quantity
                net_profit = revenue - t_cost
                
                res_item = {
                    "market": raw_name, # Return the bilingual name as requested
                    "price_per_kg": price_pkg,
                    "transport_cost": t_cost,
                    "net_profit": net_profit
                }
                results.append(res_item)
                
                if net_profit > best_profit:
                    best_profit = net_profit
                    best_market_str = raw_name

        return jsonify({
            "results": results,
            "best_market": best_market_str
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# --- AGRICULTURE KNOWLEDGE BASE (CONVERSATIONAL ENGINE) ---
AGRI_KNOWLEDGE = {
    "crops": {
        "en": "Crops are the backbone of farming. In Tamil Nadu, major crops include Rice, Tomato, Onion, Wheat, and Banana. Each requires specific soil and water management.",
        "tm": "பயிர்கள் விவசாயத்தின் முதுகெலும்பாகும். தமிழ்நாட்டில் நெல், தக்காளி, வெங்காயம், கோதுமை மற்றும் வாழைப்பழம் ஆகியவை முக்கிய பயிர்களாகும்.",
        "tips": {
            "en": "Rotation is key! Never grow the same crop in the same soil twice to maintain nutrients.",
            "tm": "பயிர் சுழற்சி முறை சிறந்தது! மண்ணின் சத்தை பராமரிக்க ஒரே மண்ணில் ஒரே பயிரை தொடர்ந்து பயிரிட வேண்டாம்."
        }
    },
    "tomato": {
        "en": "Tomato is a short-duration crop (90-120 days). Best grown in well-drained loamy soil with plenty of sun.",
        "tm": "தக்காளி ஒரு குறுகிய கால பயிர் (90-120 நாட்கள்). இது வடிகால் வசதியுள்ள செம்மண் நிலத்தில் நன்றாக வளரும்.",
        "tips": {
            "en": "Ensure proper staking for better yield and to avoid soil diseases.",
            "tm": "அதிக விளைச்சலுக்கும் மண் நோய்களைத் தவிர்க்கவும் முறையான முட்டுக்கொடுத்தலை உறுதி செய்யுங்கள்."
        }
    },
    "rice": {
        "en": "Rice (Paddy) is the staple crop here. It needs standing water and heavy clay-loamy soil.",
        "tm": "நெல் இங்கு முக்கியமான பயிர். இதற்கு தேங்கி நிற்கும் தண்ணீரும் களிமண் கலந்த நிலமும் தேவை.",
        "tips": {
            "en": "System of Rice Intensification (SRI) can significantly reduce water usage.",
            "tm": "செம்மை நெல் சாகுபடி (SRI) முறையைப் பயன்படுத்தினால் தண்ணீர் தேவையை கணிசமாகக் குறைக்கலாம்."
        }
    },
    "onion": {
        "en": "Onions are highly profitable but sensitive to waterlogging. They grow best in sandy loam soil.",
        "tm": "வெங்காயம் அதிக லாபம் தரக்கூடியது, ஆனால் தேங்கி நிற்கும் நீரால் பாதிப்படையும். மணல் கலந்த செம்மண்ணில் சிறப்பாக வளரும்.",
        "tips": {
            "en": "Apply organic manure 2 weeks before planting for the best bulb size.",
            "tm": "பெரிய வெங்காயங்கள் கிடைக்க நடவு செய்வதற்கு 2 வாரங்களுக்கு முன்பு இயற்கை எருவைப் போடுங்கள்."
        }
    },
    "selling": {
        "en": "Always check transportation costs! Sometimes a further market gives more profit even with higher fuel costs.",
        "tm": "எப்போதும் போக்குவரத்து செலவைச் சரிபார்க்கவும்! சில நேரங்களில் தொலைவில் உள்ள சந்தை அதிக லாபத்தைத் தரக்கூடும்."
    },
    "weather": {
        "en": "Keep an eye on the monsoon. Moderate rains are forecasted, making it a good time for organic fertilization.",
        "tm": "பருவமழையைக் கவனியுங்கள். மிதமான மழை பெய்ய வாய்ப்புள்ளது, இது இயற்கை உரமிட ஏற்ற நேரம்."
    }
}

@app.route('/chatbot', methods=['POST'])
def chatbot():
    try:
        data = request.json
        msg = data.get('message', '').lower().strip()
        best_market = data.get('best_market')
        last_topic = data.get('last_topic', '').lower()
        calc_state = data.get('calc_state') # Multi-step state
        
        # 1. Detect Language
        is_tamil = any(char in msg for char in "அஆஇஈஉஊஎஏஐஒஓஔகஙசஞடணதநபமயரலவழளறன")
        lang_key = "tm" if is_tamil else "en"

        # 2. Handle Restart
        if msg == "restart" or msg == "மீண்டும்":
            calc_state = None
            last_topic = "" # Reset context
            msg = "hi" # Force greeting

        # 3. Handle Active Calculation Flow
        if calc_state and calc_state.get('step'):
            step = calc_state['step']
            try:
                val = float(''.join(c for c in msg if c.isdigit() or c == '.'))
            except:
                res = "Please enter a valid number."
                if is_tamil: res = "தயவுசெய்து சரியான எண்ணை உள்ளிடவும்."
                return jsonify({"reply": res, "calc_state": calc_state, "topic": "profit_calc"})

            if step == 1: # Got Cost, ask Yield
                calc_state['cost'] = val
                calc_state['step'] = 2
                res = "Got it! Now, what is your total yield in kg?"
                if is_tamil: res = "புரிந்தது! இப்போது, உங்கள் மொத்த விளைச்சல் எத்தனை கிலோ?"
                return jsonify({"reply": res, "calc_state": calc_state, "topic": "profit_calc"})
            
            elif step == 2: # Got Yield, ask Price
                calc_state['yield'] = val
                calc_state['step'] = 3
                res = "Last step: What is the selling price per kg in ₹?"
                if is_tamil: res = "கடைசி படி: ஒரு கிலோ விற்பனை விலை எவ்வளவு (₹)?"
                return jsonify({"reply": res, "calc_state": calc_state, "topic": "profit_calc"})
            
            elif step == 3: # Got Price, Calculate
                price = val
                cost = calc_state['cost']
                yield_kg = calc_state['yield']
                profit = (yield_kg * price) - cost
                
                en_res = f"Calculation Complete! Total Revenue: ₹{yield_kg * price}. Net Profit: ₹{profit}. Is there anything else you'd like to calculate?"
                tm_res = f"கணக்கீடு முடிந்தது! மொத்த வருமானம்: ₹{yield_kg * price}. நிகர லாபம்: ₹{profit}. வேறு எதையாவது கணக்கிட வேண்டுமா?"
                return jsonify({"reply": tm_res if is_tamil else en_res, "calc_state": None, "topic": "profit_calc"})

        # 4. Extract Current Topic (Standard Logic)
        current_topic = None
        if any(k in msg for k in ["track", "order", "delivery", "status", "டிராக்", "ஆர்டர்", "நிலை", "வண்டி"]): current_topic = "tracking"
        elif any(k in msg for k in ["tomato", "தக்காளி"]): current_topic = "tomato"
        elif any(k in msg for k in ["rice", "நெல்", "அரிசி"]): current_topic = "rice"
        elif any(k in msg for k in ["onion", "வெங்காயம்"]): current_topic = "onion"
        elif any(k in msg for k in ["crop", "பயிர்", "வளர்க்க"]): current_topic = "crops"
        elif any(k in msg for k in ["weather", "rain", "மழை", "வானிலை"]): current_topic = "weather"
        elif any(k in msg for k in ["sell", "best", "market", "சந்தை", "விற்க"]): current_topic = "selling"
        elif any(k in msg for k in ["net profit", "calculate profit", "லாபத்தை கணக்கிடு"]): current_topic = "profit_calc"
        elif any(k in msg for k in ["profit", "how", "calculate", "லாபம்", "எப்படி"]): current_topic = "profit"
        
        if not current_topic and last_topic and any(k in msg for k in ["more", "tips", "details", "about"]):
            current_topic = last_topic

        # 5. Response Generation
        response_text = ""
        topic_to_save = current_topic or last_topic or "general"

        if current_topic == "tracking":
            # Check for order ID in message (e.g., AGRO-2026-1234)
            order_id = None
            import re
            match = re.search(r'agro-\d{4}-\d+', msg)
            if match:
                order_id = match.group(0).upper()
            
            if not order_id and last_topic == "tracking" and re.search(r'\d+', msg):
                order_id = f"AGRO-2026-{re.search(r'\d+', msg).group(0)}"

            if order_id:
                # Simulated Tracking Data (Failsafe Defaults)
                status = "In Transit" if not is_tamil else "வழியில் உள்ளது"
                delivery = "Tomorrow" if not is_tamil else "நாளை"
                location = "Koyambedu, Chennai" if not is_tamil else "கோயம்பேடு, சென்னை"
                lat, lon = "13.0695", "80.2100" # Safe Chennai coords

                if is_tamil:
                    response_text = (
                        f"Order Number: {order_id}\n"
                        f"Status: {status}\n"
                        f"Expected Delivery: {delivery}\n"
                        f"Current Location: {location}\n\n"
                        f"Track on Map:\n"
                        f"https://www.google.com/maps?q={lat},{lon}"
                    )
                else:
                    response_text = (
                        f"Order Number: {order_id}\n"
                        f"Status: {status}\n"
                        f"Expected Delivery: {delivery}\n"
                        f"Current Location: {location}\n\n"
                        f"Track on Map:\n"
                        f"https://www.google.com/maps?q={lat},{lon}"
                    )
                return jsonify({"reply": response_text.replace('\n', '<br>'), "topic": "tracking", "calc_state": None})
            else:
                response_text = "Please provide your Order Number (e.g., AGRO-2026-5266) to track your delivery."
                if is_tamil: response_text = "உங்கள் டெலிவரியைக் கண்காணிக்க உங்கள் ஆர்டர் எண்ணை (எ.கா., AGRO-2026-5266) வழங்கவும்."
                return jsonify({"reply": response_text, "topic": "tracking", "calc_state": None})

        # New Flow: Active Buyers by Market (Strict Format)
        elif any(k in msg for k in ["buyer", "trader", "agent", "வாங்குபவர்", "வியாபாரி", "சந்தை"]):
            target_market = best_market or "Koyambedu Market"
            
            # Simple simulation of buyers based on market
            buyers = [
                {"name": "Sri Lakshmi Veg Traders", "type": "Wholesale Trader", "price": "25", "qty": "800", "contact": "Market Office"},
                {"name": "GreenFresh Aggregators", "type": "Aggregator", "price": "26", "qty": "1200", "contact": "WhatsApp"},
                {"name": "Chennai Bulk Retail", "type": "Retail Bulk Buyer", "price": "24", "qty": "500", "contact": "Call"},
                {"name": "AgroPulse Logistics", "type": "Aggregation Hub", "price": "25.5", "qty": "3000", "contact": "WhatsApp"},
                {"name": "FarmerDirect Connect", "type": "Commission Agent", "price": "24.5", "qty": "1500", "contact": "Market Desk"}
            ]
            
            if is_tamil:
                # Simple spoken Tamil for mixed/Tamil input
                response_text = f"Market: {target_market}<br><br>Active Buyers:<br>"
                for i, b in enumerate(buyers[:5], 1):
                    # Localized labels for Tamil users
                    response_text += f"{i}. {b['name']}<br>   வகை: {b['type']}<br>   விலை: ₹{b['price']}/கிலோ<br>   அளவு: {b['qty']} கிலோ<br>   தொடர்பு: {b['contact']}<br>"
            else:
                response_text = f"Market: {target_market}<br><br>Active Buyers:<br>"
                for i, b in enumerate(buyers[:5], 1):
                    response_text += f"{i}. {b['name']}<br>   Type: {b['type']}<br>   Price: ₹{b['price']}/kg<br>   Quantity: {b['qty']} kg<br>   Contact: {b['contact']}<br>"
            
            return jsonify({"reply": response_text, "topic": "buyers", "calc_state": None})

        # Start Multi-step Flow (Profit)
        if current_topic == "profit_calc":
            calc_state = {"step": 1}
            response_text = "Let's calculate your net profit. First, what is your total production cost in ₹?"
            if is_tamil: response_text = "உங்கள் நிகர லாபத்தைக் கணக்கிடுவோம். முதலில், உங்கள் மொத்த உற்பத்தி செலவு எவ்வளவு (₹)?"
            return jsonify({"reply": response_text, "calc_state": calc_state, "topic": "profit_calc"})

        # A. Greetings
        if any(k in msg for k in ["hi", "hello", "vanakkam", "வணக்கம்", "ஹலோ"]):
            if last_topic: # Already talked
                response_text = "Hello again! How can I continue helping you?"
                if is_tamil: response_text = "மீண்டும் வணக்கம்! நான் உங்களுக்கு வேறு எப்படி உதவ முடியும்?"
            else:
                response_text = "Hello! I am your smart AGRO SPHERE advisor. How can I help you today?"
                if is_tamil: response_text = "வணக்கம்! நான் உங்கள் AGRO SPHERE உதவியாளர். இன்று உங்களுக்கு நான் எப்படி உதவ முடியும்?"

        # B. Knowledge Base
        elif current_topic in AGRI_KNOWLEDGE:
            base_info = AGRI_KNOWLEDGE[current_topic][lang_key]
            tips = AGRI_KNOWLEDGE[current_topic].get("tips", {}).get(lang_key, "")
            response_text = f"Sure! {base_info} Tip: {tips}"
            if is_tamil: response_text = f"நிச்சயமாக! {base_info} குறிப்பு: {tips}"

        # C. Prices
        elif any(k in msg for k in ["price", "rate", "விலை", "ரேட்"]):
            found_crop = "Tomato"
            for crop_key in ["Tomato", "Rice", "Onion"]:
                if crop_key.lower() in msg or (crop_key == "Rice" and "paddy" in msg):
                    found_crop = crop_key
                    break
            prices = TN_MARKET_DATA.get(found_crop, TN_MARKET_DATA["Tomato"])
            en_p = f"Currently, in Salem, {found_crop} is ₹{prices.get('Salem')}/kg."
            tm_p = f"தற்போது, சேலத்தில் {found_crop} விலை கிலோக்கு ₹{prices.get('Salem')}."
            response_text = tm_p if is_tamil else en_p

        # D. Generic Profit Info
        elif current_topic == "profit" or "calculate" in msg:
            en_pr = "I can guide you through a 'net profit' calculation. Just say 'calculate net profit' to start!"
            tm_pr = "நிகர லாபத்தை கணக்கிட நான் உங்களுக்கு உதவ முடியும். தொடங்க 'calculate net profit' என்று சொல்லுங்கள்!"
            response_text = tm_pr if is_tamil else en_pr

        # E. Help
        elif any(k in msg for k in ["use", "help", "guide", "எப்படி", "உதவி"]):
            response_text = "I can help with prices, weather, and calculating profit."
            if is_tamil: response_text = "விலை, வானிலை மற்றும் லாபத்தை கணக்கிட நான் உதவ முடியும்."

        # F. Fallback
        else:
            response_text = "I'm here to help with your farming needs. Ask me about crops, prices, or net profit!"
            if is_tamil: response_text = "விவசாயம் சார்ந்த தேவைகளுக்கு உதவ நான் இங்கு இருக்கிறேன். பயிர்கள், விலைகள் அல்லது லாபம் பற்றி என்னிடம் கேளுங்கள்!"

        return jsonify({
            "reply": response_text.replace('\n', '<br>'),
            "topic": topic_to_save,
            "calc_state": None
        })
    except Exception as e:
        print(f"Chatbot Error: {e}")
        return jsonify({
            "reply": "I'm here to help. Ask me about crop rates or how to calculate profit!",
            "calc_state": None,
            "topic": None
        })

@app.route('/api/list-crop', methods=['POST'])
def list_crop():
    try:
        data = request.json
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('INSERT INTO listings (crop_name, quantity, price, location) VALUES (?, ?, ?, ?)', (data['crop'], data['quantity'], data['price'], data['location']))
        conn.commit()
        conn.close()
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/listings', methods=['GET'])
def get_listings():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.cursor().execute('SELECT * FROM listings ORDER BY timestamp DESC').fetchall()
    listings = [dict(row) for row in rows]
    conn.close()
    return jsonify(listings)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000, host='0.0.0.0')
