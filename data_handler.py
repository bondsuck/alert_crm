# data_handler.py (Version Final Fix: Group ID & Delete Logic)
import pandas as pd
from supabase import create_client
import streamlit as st
import uuid
import holidays
from datetime import datetime, timedelta
import app_config as cfg
import bcrypt

# --- CONSTANTS ---
TH_HOLIDAYS = holidays.TH(years=[datetime.now().year, datetime.now().year + 1])

# --- SUPABASE CONNECT ---
@st.cache_resource
def init_connection():
    try:
        url = st.secrets["supabase"]["url"]
        key = st.secrets["supabase"]["key"]
        return create_client(url, key)
    except Exception as e:
        print(f"Connection Error: {e}")
        return None

supabase = init_connection()

# --- AUTH ---
def register_user(username, password, name):
    try:
        check = supabase.table("users").select("username").eq("username", username).execute()
        if check.data: return False, "Username ซ้ำ"
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        supabase.table("users").insert({"username": username, "password": hashed, "name": name, "role": "user"}).execute()
        return True, "สำเร็จ"
    except Exception as e: return False, str(e)

def check_login(username, password):
    try:
        res = supabase.table("users").select("*").eq("username", username).execute()
        if not res.data: return None, "ไม่พบ User"
        user = res.data[0]
        if not bcrypt.checkpw(password.encode(), user['password'].encode()): return None, "รหัสผิด"
        if not user.get('approved'): return None, "รออนุมัติ"
        return user, "OK"
    except: return None, "Error"

# --- DATA & LOGIC ---
def load_data_raw():
    try:
        res = supabase.table("leads").select("*").execute()
        return pd.DataFrame(res.data).astype(str) if res.data else pd.DataFrame(columns=['id', 'group_id', 'client_name', 'milestone', 'alert_date', 'alert_time', 'status'])
    except: return pd.DataFrame()

def is_holiday_or_weekend(d):
    return d.weekday() >= 5 or d in TH_HOLIDAYS

def get_next_workday(d):
    while is_holiday_or_weekend(d): d += timedelta(days=1)
    return d

def get_user_data(username, role, target="All"):
    df = load_data_raw()
    if df.empty: return df
    if role == 'manager': return df if target == "All" else df[df['owner'] == target]
    return df[df['owner'] == username]

def get_clean_calendar_events(username, role, target="All"):
    df = get_user_data(username, role, target)
    events = []
    for _, r in df.iterrows():
        try:
            d_str = str(r['alert_date']).strip()
            if len(d_str) != 10: continue
            
            # 🔥 Fix: ใส่เวลาเข้าไปในปฏิทินด้วย
            t_str = str(r['alert_time']).strip()
            start = f"{d_str}T{t_str}" if ":" in t_str else d_str
            
            title = f"[{r['owner']}] {r['client_name']}" if role == 'manager' else r['client_name']
            
            # Color Logic
            color = cfg.STATUS_COLORS.get(r['status'], "#999")
            if r['status'] == 'Pending':
                for k, c in cfg.PENDING_PRODUCT_COLORS.items():
                    if k in str(r.get('interested_software', '')): color = c; break
            
            events.append({"id": str(r['id']), "title": title, "start": start, "color": color})
        except: continue
    return events

# --- 🔥 CRITICAL FIX: INSERT & DELETE ---

def add_lead_transaction(data, owner, force_date=False):
    """สร้างงานใหม่ พร้อม Group ID"""
    try:
        # 1. สร้าง Group ID เดียวกันสำหรับชุดนี้
        grp_id = str(uuid.uuid4())
        
        base_date = data['date'] if force_date else get_next_workday(data['date'])
        
        records = []
        # ฟังก์ชันย่อยสร้าง Record
        def mk(ms, d, t):
            return {
                "id": str(uuid.uuid4()),
                "group_id": grp_id,  # 🔥 สำคัญ: ต้องใส่ Group ID
                "owner": owner,
                "client_name": data['name'],
                "client_position": data['position'],
                "interested_software": data['software'],
                "milestone": ms,
                "alert_date": d.strftime('%Y-%m-%d'),
                "alert_time": t if isinstance(t, str) else t.strftime('%H:%M'),
                "status": "Pending",
                "last_report": ""
            }

        # 1. ตัวแม่ (Demo)
        records.append(mk(data['milestone'], base_date, data['time']))

        # 2. ตัวลูก (Follow up) - สร้างเฉพาะถ้าเป็น Demo
        if data['milestone'] == cfg.AUTO_FOLLOW_UP_TRIGGER:
            for days in [1, 3, 7, 14, 30]:
                target = base_date + timedelta(days=days)
                f_date = get_next_workday(target)
                records.append(mk(f"ติดตามผล Demo ({days} วัน)", f_date, cfg.DEFAULT_ALERT_TIME))
        
        # บันทึกลง DB
        supabase.table("leads").insert(records).execute()
        return True
    except Exception as e:
        print(f"Add Error: {e}")
        return False

def delete_event_by_id(uid):
    """ลบงาน: ถ้าเป็นตัวแม่ ให้ลบทั้ง Group"""
    try:
        # 1. ดึงข้อมูลมาเช็ค
        res = supabase.table("leads").select("group_id, milestone").eq("id", uid).execute()
        if not res.data: return False
        
        r = res.data[0]
        gid = r.get('group_id')
        ms = str(r.get('milestone', ''))
        
        # 2. เช็คว่าเป็นตัวแม่หรือไม่? 
        # (ถ้าชื่อไม่มีคำว่า 'ติดตามผล' และมี Group ID -> ถือเป็นตัวแม่)
        is_child = cfg.FOLLOW_UP_KEYWORD in ms
        
        if gid and not is_child:
            # ลบทั้งกลุ่ม (แม่+ลูก)
            print(f"Deleting Group: {gid}")
            supabase.table("leads").delete().eq("group_id", gid).execute()
        else:
            # ลบเดี่ยว
            print(f"Deleting Single: {uid}")
            supabase.table("leads").delete().eq("id", uid).execute()
            
        return True
    except Exception as e:
        print(f"Delete Error: {e}")
        return False

def update_lead_details(uid, updates):
    try:
        # ดึง Group ID
        res = supabase.table("leads").select("group_id").eq("id", uid).execute()
        gid = res.data[0].get('group_id') if res.data else None
        
        # แยกข้อมูล (ข้อมูลลูกค้า vs ข้อมูลนัดหมาย)
        shared = {k: v for k, v in updates.items() if k in ['client_name', 'client_position', 'interested_software']}
        unique = {k: v for k, v in updates.items() if k not in shared}
        
        # 1. อัปเดตข้อมูลลูกค้า (ทำทั้งกลุ่ม)
        if gid and shared:
            supabase.table("leads").update(shared).eq("group_id", gid).execute()
        elif shared: # ไม่มีกลุ่ม ก็อัปตัวเอง
            supabase.table("leads").update(shared).eq("id", uid).execute()
            
        # 2. อัปเดตข้อมูลนัดหมาย (ทำเฉพาะตัวมันเอง)
        if unique:
            supabase.table("leads").update(unique).eq("id", uid).execute()
            
        return True
    except: return False

def update_report(uid, txt, st):
    try: supabase.table("leads").update({"last_report": txt, "status": st}).eq("id", uid).execute(); return True
    except: return False