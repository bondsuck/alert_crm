# Version: 10.0 (Matched JSON Config)
import json
import os

# --- 1. JSON LOADER ---
def load_json_config(filename):
    try:
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    except:
        return {}

# Load External Configs
SCRIPTS_DB = load_json_config('scripts.json')
REPORT_DB = load_json_config('report_topics.json')

# --- 2. Master Data ---
SOFTWARE_OPTIONS = ["GstarCAD", "ProtaStructure", "IDEA StatiCa", "Other"]

# 🔥 ตรงกับ Key ใน scripts.json
POSITION_OPTIONS = [
    "เจ้าของกิจการ (CEO/Owner)", 
    "ผู้จัดการแผนก", 
    "Senior Engineer", 
    "Engineer/Junior Engineer", 
    "IT", 
    "Purchasing", 
    "Freelance"
]

# 🔥 เพิ่มวันติดตามผล (Day 1, 3, 7, 14, 30)
ACTIVITY_OPTIONS = [
    "นัด Demo สินค้า",
    "ติดตามผล Demo (1 วัน)",
    "ติดตามผล Demo (3 วัน)",
    "ติดตามผล Demo (7 วัน)",
    "ติดตามผล Demo (14 วัน)",
    "ติดตามผล Demo (30 วัน)",
    "โทรติดตาม", 
    "ส่งใบเสนอราคา", 
    "ปิดการขาย", 
    "บริการหลังการขาย"
]

STATUS_OPTIONS = ["Pending", "Done", "Not Responding", "Close Won", "Close Lost"]

# --- 3. Logic Triggers ---
AUTO_FOLLOW_UP_TRIGGER = "นัด Demo สินค้า"
FOLLOW_UP_KEYWORD = "ติดตามผล"
DEFAULT_ALERT_TIME = "10:00"

# --- 4. Color Settings ---
STATUS_COLORS = {
    "Pending": "#3788d8", "Done": "#27ae60",
    "Not Responding": "#d35400", "Close Won": "#f1c40f", "Close Lost": "#7f8c8d"
}
PENDING_PRODUCT_COLORS = {"GstarCAD": "#f39c12", "Prota": "#8e44ad", "IDEA": "#e74c3c"}
CHART_COLOR_MAP = {'Close Won': '#f1c40f', 'Close Lost': '#7f8c8d', 'Pending': '#3788d8', 'Not Responding': '#d35400', 'Done': '#27ae60'}