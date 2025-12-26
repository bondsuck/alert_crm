# Version: 19.1 (Fix KeyError: dateStr)
import streamlit as st
import pandas as pd
import data_handler as db
from streamlit_calendar import calendar
from datetime import datetime, date, timedelta
import plotly.express as px
import time
import app_config as cfg
import re

# CONFIG
st.set_page_config(page_title="Sales CRM", layout="wide", page_icon="🚀")
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Sarabun:wght@300;400;600&display=swap');
    
    html, body, p, h1, h2, h3, h4, h5, h6, span, div, label, input, textarea, button {
        font-family: 'Sarabun', sans-serif;
    }
    
    /* Card ที่ปรับสีตาม Theme อัตโนมัติ */
    .card {
        background-color: var(--secondary-background-color); /* เปลี่ยนตามโหมด */
        color: var(--text-color); /* เปลี่ยนสีตัวหนังสือตามโหมด */
        padding: 20px;
        border-radius: 12px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.1);
        margin-bottom: 15px;
        border: 1px solid rgba(14, 98, 81, 0.2);
        border-left: 5px solid #0E6251;
    }
    
    .card-header {
        color: #0E6251;
        font-weight: bold;
        font-size: 1.4em;
        margin-bottom: 5px;
    }
    
    .script-box {
        background-color: rgba(14, 98, 81, 0.1); /* สีจางๆ โปร่งแสง เข้าได้ทุกโหมด */
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #0E6251;
        margin: 15px 0;
        color: var(--text-color);
        font-size: 0.95em;
        white-space: pre-wrap;
    }
    
    /* Metric Box แบบกำหนดเอง */
    .metric-box {
        background-color: var(--secondary-background-color);
        border: 1px solid rgba(14, 98, 81, 0.2);
        padding: 15px;
        border-radius: 10px;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
    }
    .metric-value {
        font-size: 2em;
        font-weight: bold;
        color: #0E6251;
    }
    .metric-label {
        color: var(--text-color);
        font-size: 0.9em;
        opacity: 0.8;
    }

    .report-paper {
        background-color: var(--secondary-background-color);
        padding: 20px;
        border: 1px solid var(--text-color);
        border-radius: 5px;
        font-family: 'Sarabun';
        line-height: 1.6;
        white-space: pre-wrap;
    }
    
    /* ปรับแต่ง Input ให้ชัดเจนในทุกโหมด */
    .stTextInput input, .stSelectbox div, .stDateInput input, .stTimeInput input {
        border-radius: 6px !important;
    }
</style>
""", unsafe_allow_html=True)

def adjust_utc_to_local(date_str):
    """แปลงเวลา UTC (Z) ให้เป็นเวลาไทย (GMT+7)"""
    if not date_str: return None
    try:
        # แปลงเป็น String ก่อนกันเหนียว
        d_str = str(date_str)
        
        if "T" in d_str:
            # ถ้ามี Z ต่อท้าย แสดงว่าเป็น UTC -> ต้องบวก 7 ชั่วโมง
            if "Z" in d_str:
                clean_str = d_str.replace("Z", "")
                dt_utc = datetime.fromisoformat(clean_str)
                dt_thai = dt_utc + timedelta(hours=7) # 🔥 บวก 7 ชม. ให้เป็นเวลาไทย
                return dt_thai.strftime('%Y-%m-%d')
            else:
                # ถ้าไม่มี Z แสดงว่าเป็น Local Time อยู่แล้ว ตัดเอาแค่วันที่
                return d_str.split("T")[0]
        return d_str
    except Exception as e:
        # กรณีฉุกเฉิน คืนค่าเดิมไปก่อน
        return str(date_str).split("T")[0]

def get_script_content(software, position, milestone):
    days = "0"
    if "ติดตามผล" in milestone:
        m = re.search(r'\((\d+)\s*วัน\)', milestone)
        if m: days = m.group(1)
    
    script = cfg.SCRIPTS_DB.get(software, {}).get(position, {}).get(days)
    if not script:
        script = cfg.SCRIPTS_DB.get(software, {}).get("เจ้าของกิจการ (CEO/Owner)", {}).get(days)
    
    if not script:
        script = f"ไม่มี Script เฉพาะสำหรับ {software} / {position} ในระยะ {days} วัน"
        
    return f"💡 <b>Sales Script (Day {days}):</b>\n{script}"

def format_list(items):
    return "\n" + "\n".join([f"  • {item}" for item in items]) if items else "-"

def login_system():
    if 'logged_in' not in st.session_state:
        st.session_state.update({'logged_in': False, 'username': None, 'role': None, 'user_name_display': None})
    if not st.session_state['logged_in']:
        c1, c2, c3 = st.columns([1,2,1])
        with c2:
            st.markdown("<br><h2 style='text-align: center; color: #0E6251;'>🚀 Sales CRM</h2>", unsafe_allow_html=True)
            tab1, tab2 = st.tabs(["🔒 เข้าสู่ระบบ", "📝 สมัครสมาชิก"])
            with tab1:
                with st.form("login"):
                    u = st.text_input("Username"); p = st.text_input("Password", type="password")
                    if st.form_submit_button("Login", type="primary"):
                        info, msg = db.check_login(u, p)
                        if info: st.session_state.update({'logged_in': True, 'username': info['username'], 'role': info['role'], 'user_name_display': info['name']}); st.rerun()
                        else: st.error(msg)
            with tab2:
                with st.form("reg"):
                    nu = st.text_input("User (Eng)", key="ru"); np = st.text_input("Pass", type="password", key="rp"); nn = st.text_input("Name", key="rn")
                    if st.form_submit_button("Register"):
                        ok, msg = db.register_user(nu, np, nn)
                        if ok: st.success(msg)
                        else: st.error(msg)
        return False
    return True

# UI COMPONENTS
def render_dashboard(df):
    st.header("📊 Sales Command Center")
    
    if df.empty:
        st.info("ยังไม่มีข้อมูลในระบบ เริ่มต้นโดยการเพิ่ม Lead ใหม่ที่แถบ 'Add Lead'")
        return

    # 1. Data Prep
    df['dt_full'] = pd.to_datetime(df['alert_date'] + ' ' + df['alert_time'], errors='coerce')
    
    # แยก Leads จริงๆ (ไม่นับงานติดตามผลที่เป็น System generated)
    real_leads_df = df[~df['milestone'].str.contains(cfg.FOLLOW_UP_KEYWORD, na=False)].copy()
    real_leads_df['dt'] = pd.to_datetime(real_leads_df['alert_date'], errors='coerce')
    
    # 2. Key Metrics Calculation
    total_leads = len(real_leads_df)
    active_pipeline = len(real_leads_df[real_leads_df['status'] == 'Pending'])
    won_deals = len(real_leads_df[real_leads_df['status'] == 'Close Won'])
    lost_deals = len(real_leads_df[real_leads_df['status'] == 'Close Lost'])
    
    # Win Rate Logic
    closed_cases = won_deals + lost_deals
    win_rate = (won_deals / closed_cases * 100) if closed_cases > 0 else 0

    # 3. Display Metrics (Custom HTML for better theme support)
    c1, c2, c3, c4, c5 = st.columns(5)
    
    def metric_card(col, label, value, suffix=""):
        col.markdown(f"""
        <div class="metric-box">
            <div class="metric-value">{value}{suffix}</div>
            <div class="metric-label">{label}</div>
        </div>
        """, unsafe_allow_html=True)

    metric_card(c1, "Total Leads", total_leads)
    metric_card(c2, "Active Pipeline", active_pipeline)
    metric_card(c3, "Closed Won", won_deals)
    metric_card(c4, "Closed Lost", lost_deals)
    metric_card(c5, "Win Rate", f"{win_rate:.1f}", "%")
    
    st.markdown("---")

    # 4. ROW 1: Forecast & Urgent Tasks
    col_r1_1, col_r1_2 = st.columns(2)
    now = datetime.now()
    today = date.today()

    with col_r1_1:
        st.subheader("📅 7-Day Workload Forecast")
        # สร้าง Axis 7 วันข้างหน้า
        dates = [(today + timedelta(days=i)).strftime('%Y-%m-%d') for i in range(7)]
        chart_data = pd.DataFrame({'Date': dates, 'Tasks': 0})
        
        pending_workload = df[df['status'] == 'Pending']
        if not pending_workload.empty:
            counts = pending_workload['alert_date'].value_counts().reset_index()
            counts.columns = ['Date', 'Count']
            # Map ข้อมูลลง Axis
            for _, r in counts.iterrows():
                if r['Date'] in chart_data['Date'].values:
                    chart_data.loc[chart_data['Date'] == r['Date'], 'Tasks'] = r['Count']
        
        # Plotly Bar Chart
        fig_work = px.bar(chart_data, x='Date', y='Tasks', text='Tasks', 
                          color='Tasks', color_continuous_scale='Teal')
        fig_work.update_layout(height=350, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)') # Transparent BG
        fig_work.update_yaxes(showgrid=False)
        st.plotly_chart(fig_work, use_container_width=True)

    with col_r1_2:
        st.subheader("⚡ Urgent / Upcoming Tasks")
        # กรองงานที่ยังไม่เสร็จ และเวลามาถึงแล้ว หรือกำลังจะมาถึง
        upcoming_df = df[(df['status'] == 'Pending') & (df['dt_full'] >= now)].sort_values('dt_full').head(8)
        
        if not upcoming_df.empty:
            # Highlight สีเหลืองจางๆ สำหรับงานวันนี้ (รองรับ Dark Mode)
            def highlight_row(s):
                is_today = str(s['alert_date']) == str(today)
                return ['background-color: rgba(255, 193, 7, 0.2)'] * len(s) if is_today else [''] * len(s)

            st.dataframe(
                upcoming_df[['alert_date', 'alert_time', 'client_name', 'milestone']]
                .style.apply(highlight_row, axis=1),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "alert_date": "Date", "alert_time": "Time", 
                    "client_name": "Client", "milestone": "Activity"
                }
            )
        else:
            st.success("✅ No urgent tasks pending.")

    # 5. ROW 2: Overdue & Sales Funnel
    col_r2_1, col_r2_2 = st.columns(2)
    
    with col_r2_1:
        st.subheader("🚨 Overdue Tasks (เลยกำหนด)")
        overdue_df = df[(df['status'] == 'Pending') & (df['dt_full'] < now)].sort_values('dt_full')
        
        if not overdue_df.empty:
            st.dataframe(
                overdue_df[['alert_date', 'alert_time', 'client_name', 'milestone']],
                use_container_width=True, hide_index=True
            )
        else:
            st.success("🎉 สุดยอด! ไม่มีงานค้างที่เลยกำหนด")

    with col_r2_2:
        st.subheader("📉 Sales Funnel")
        # Logic Funnel แบบ V9.0 แต่ใช้ Dynamic Filter
        funnel_data = {'Stage': [], 'Count': []}
        
        # Stage 1: Active Leads (ทั้งหมดที่ยังไม่ปิด)
        s1 = len(real_leads_df[real_leads_df['status'] == 'Pending'])
        funnel_data['Stage'].append("1. Active Leads")
        funnel_data['Count'].append(s1)
        
        # Stage 2: Demo (ดึงจาก Milestone ที่มีคำว่า Demo)
        s2 = len(real_leads_df[(real_leads_df['status'] == 'Pending') & (real_leads_df['milestone'].str.contains("Demo", case=False, na=False))])
        funnel_data['Stage'].append("2. Demo Stage")
        funnel_data['Count'].append(s2)
        
        # Stage 3: Quotation/Price (ดึงจาก Milestone ที่มีคำว่า เสนอราคา หรือ Price)
        s3 = len(real_leads_df[(real_leads_df['status'] == 'Pending') & (real_leads_df['milestone'].str.contains("เสนอราคา|price|quotation", case=False, na=False))])
        funnel_data['Stage'].append("3. Quotation")
        funnel_data['Count'].append(s3)
        
        # Stage 4: Won
        s4 = len(real_leads_df[real_leads_df['status'] == 'Close Won'])
        funnel_data['Stage'].append("4. Closed Won")
        funnel_data['Count'].append(s4)
        
        df_funnel = pd.DataFrame(funnel_data)
        
        if df_funnel['Count'].sum() > 0:
            fig_funnel = px.funnel(df_funnel, x='Count', y='Stage', color='Stage', 
                                   color_discrete_sequence=px.colors.qualitative.Safe)
            fig_funnel.update_layout(height=350, showlegend=False, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_funnel, use_container_width=True)
        else:
            st.info("ข้อมูลไม่เพียงพอสำหรับสร้าง Funnel")

    # 6. ROW 3: Trends & Product Mix
    col_r3_1, col_r3_2 = st.columns(2)
    
    with col_r3_1:
        c_head, c_sel = st.columns([2, 1])
        c_head.subheader("📈 Lead Trends")
        trend_mode = c_sel.selectbox("View By", ["Monthly", "Weekly"], label_visibility="collapsed")
        
        if not real_leads_df.empty:
            trend_df = real_leads_df.copy()
            if trend_mode == "Monthly":
                trend_df['period'] = trend_df['dt'].dt.strftime('%Y-%m')
                x_label = "Month"
            else:
                # Group by Week Start
                trend_df['period'] = trend_df['dt'].apply(lambda x: x - timedelta(days=x.weekday())).dt.strftime('%Y-%m-%d')
                x_label = "Week Start"
                
            counts = trend_df.groupby('period').size().reset_index(name='leads')
            
            fig_trend = px.area(counts, x='period', y='leads', markers=True)
            
            # 🔥 FIX: แก้ไขจาก fill_color เป็น fillcolor (เขียนติดกัน)
            fig_trend.update_traces(line_color='#0E6251', fillcolor='rgba(14, 98, 81, 0.3)') 
            
            fig_trend.update_layout(height=350, xaxis_title=x_label, yaxis_title="New Leads", 
                                    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_trend, use_container_width=True)
        else:
            st.info("ไม่มีข้อมูลเพียงพอสำหรับกราฟแนวโน้ม")

    with col_r3_2:
        st.subheader("🏆 Product Performance")
        # Group by Software & Status
        target_statuses = ['Close Won', 'Close Lost', 'Pending', 'Not Responding']
        prod_df = real_leads_df[real_leads_df['status'].isin(target_statuses)].groupby(['interested_software', 'status']).size().reset_index(name='count')
        
        if not prod_df.empty:
            # ใช้สีจาก Config (cfg.CHART_COLOR_MAP) เพื่อความสม่ำเสมอ
            fig_prod = px.bar(prod_df, x='interested_software', y='count', color='status', 
                              color_discrete_map=cfg.CHART_COLOR_MAP, text_auto=True)
            fig_prod.update_layout(barmode='stack', xaxis_title="Software", height=350,
                                   paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_prod, use_container_width=True)
        else:
            st.info("ไม่มีข้อมูลสินค้า")
            
    # 7. ROW 4: Target Audience (Horizontal Bar)
    st.subheader("👥 Target Audience Breakdown")
    pos_df = real_leads_df['client_position'].value_counts().reset_index()
    pos_df.columns = ['Position', 'Count']
    
    if not pos_df.empty:
        fig_pos = px.bar(pos_df, x='Count', y='Position', orientation='h', text='Count', 
                         color='Count', color_continuous_scale='Viridis')
        fig_pos.update_layout(height=350, yaxis={'categoryorder':'total ascending'},
                              paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_pos, use_container_width=True)

def render_calendar(username, role, view_target):
    st.header("📅 Calendar")
    if 'selected_event_id' not in st.session_state: st.session_state.update({'selected_event_id': None, 'cal_key': 0, 'quick_add_date': None, 'cal_edit_mode': False})

    if st.button("🔄 Refresh"): st.session_state['cal_key'] += 1; st.session_state['selected_event_id'] = None; st.rerun()

    if st.session_state.get('quick_add_date'):
        sel_date = st.session_state['quick_add_date']
        with st.container():
            st.markdown(f"<div class='quick-add-box'><h4>⚡ Quick Add: {sel_date}</h4>", unsafe_allow_html=True)
            with st.form("qa"):
                c1, c2, c3, c4, c5 = st.columns(5)
                n = c1.text_input("Name *"); p = c2.selectbox("Pos", cfg.POSITION_OPTIONS); s = c3.selectbox("Soft", cfg.SOFTWARE_OPTIONS); m = c4.selectbox("Act", cfg.ACTIVITY_OPTIONS); t = c5.time_input("Time", value=datetime.strptime(cfg.DEFAULT_ALERT_TIME, "%H:%M").time())
                if st.form_submit_button("💾 Save", type="primary"):
                    if n:
                        db.add_lead_transaction({"name": n, "position": p, "software": s, "milestone": m, "date": datetime.strptime(sel_date, "%Y-%m-%d").date(), "time": t}, username, True)
                        st.success("Added!"); st.session_state['cal_key'] += 1; st.session_state['quick_add_date'] = None; time.sleep(0.5); st.rerun()
                if st.form_submit_button("❌ Cancel"): st.session_state['quick_add_date'] = None; st.rerun()
            st.markdown("</div>", unsafe_allow_html=True)

    events = db.get_clean_calendar_events(username, role, view_target)
    if st.session_state['selected_event_id']:
        for e in events:
            if e['id'] == st.session_state['selected_event_id']: e['color'] = '#E74C3C'; e['title'] = "🔴 " + e['title']

    cal = calendar(events=events, options={"initialView": "dayGridMonth", "headerToolbar": {"left": "prev,next today", "center": "title", "right": "dayGridMonth,listWeek"}, "height": 650, "selectable": True}, callbacks=['dateClick', 'eventClick'], key=f"cal_{st.session_state['cal_key']}")

    # 🔥 FIX: Safe Access dateClick
    if cal.get("dateClick"):
        dc = cal["dateClick"]
        # Try finding dateStr, if not found try date
        raw_date = dc.get("dateStr") or dc.get("date")
        
        if raw_date:
            cd = adjust_utc_to_local(raw_date)
            if cd != st.session_state.get('quick_add_date'): 
                st.session_state['quick_add_date'] = cd
                st.session_state['selected_event_id'] = None
                st.rerun()

    if cal.get("eventClick"):
        cid = cal["eventClick"]["event"]["id"]
        if cid != st.session_state['selected_event_id']: st.session_state['selected_event_id'] = cid; st.session_state['quick_add_date'] = None; st.rerun()

    if st.session_state['selected_event_id']:
        eid = st.session_state['selected_event_id']
        row = db.load_data_raw()[db.load_data_raw()['id'] == eid]
        if not row.empty:
            r = row.iloc[0]
            st.markdown("---")
            if st.session_state['cal_edit_mode']:
                with st.form(f"ed_{eid}"):
                    c1, c2 = st.columns(2)
                    nn = c1.text_input("Name", value=r['client_name'])
                    np = c1.selectbox("Pos", cfg.POSITION_OPTIONS, index=cfg.POSITION_OPTIONS.index(r['client_position']) if r['client_position'] in cfg.POSITION_OPTIONS else 0)
                    ns = c1.selectbox("Soft", cfg.SOFTWARE_OPTIONS, index=cfg.SOFTWARE_OPTIONS.index(r['interested_software']) if r['interested_software'] in cfg.SOFTWARE_OPTIONS else 0)
                    nd = c2.date_input("Date", value=pd.to_datetime(r['alert_date']).date())
                    nt = c2.time_input("Time", value=datetime.strptime(r['alert_time'], "%H:%M").time())
                    nm = c2.text_input("Act", value=r['milestone'])
                    if st.form_submit_button("💾 Save"):
                        db.update_lead_details(eid, {'client_name': nn, 'client_position': np, 'interested_software': ns, 'alert_date': nd.strftime('%Y-%m-%d'), 'alert_time': nt.strftime('%H:%M'), 'milestone': nm})
                        st.session_state['cal_edit_mode'] = False; st.session_state['cal_key'] += 1; st.rerun()
            else:
                script_txt = get_script_content(r['interested_software'], r['client_position'], r['milestone'])
                st.markdown(f"<div class='card'><div class='card-header'>{r['client_name']}</div><p>Product: {r['interested_software']} | Pos: {r['client_position']}</p><div class='script-box'>{script_txt}</div><p><b>Status:</b> {r['status']}<br><i>Last Report: {r['last_report']}</i></p></div>", unsafe_allow_html=True)
                c_act, c_stat = st.columns([1, 1.5])
                with c_act:
                    if st.button("✏️ Edit", key=f"e_{eid}"): st.session_state['cal_edit_mode'] = True; st.rerun()
                    if st.button("🗑️ Delete", key=f"d_{eid}"): db.delete_event_by_id(eid); st.session_state['selected_event_id'] = None; st.session_state['cal_key'] += 1; st.rerun()
                with c_stat:
                    with st.form(f"u_{eid}"):
                        ns = st.selectbox("Status", cfg.STATUS_OPTIONS, index=cfg.STATUS_OPTIONS.index(r['status']) if r['status'] in cfg.STATUS_OPTIONS else 0)
                        nn = st.text_area("Note", height=80)
                        if st.form_submit_button("💾 Update"): db.update_report(eid, nn, ns); st.session_state['cal_key'] += 1; st.rerun()

def render_report_generator(df):
    st.header("📝 Auto Report")
    pending = df[~df['status'].isin(['Close Won', 'Close Lost', 'Done'])]
    if pending.empty: st.info("No active tasks"); return
    
    choices = {r['id']: f"{r['client_name']} ({r['milestone']})" for _, r in pending.iterrows()}
    sid = st.selectbox("Select Task:", list(choices.keys()), format_func=lambda x: choices[x])
    
    if sid:
        row = df[df['id'] == sid].iloc[0]
        sw = row['interested_software']
        config = cfg.REPORT_DB.get('software_config', {}).get(sw, cfg.REPORT_DB.get('software_config', {}).get('Other', {}))
        
        c_form, c_view = st.columns([1.5, 1])
        with c_form:
            with st.form("rf"):
                st.subheader(f"Report: {row['client_name']}")
                with st.expander("1. Profile", True):
                    biz = st.selectbox("Type", cfg.REPORT_DB.get('business_types', []))
                    soft = st.multiselect("Current Soft", config.get("competitors", []))
                with st.expander("2. Pain Points", True):
                    pain = st.multiselect("Issues", config.get("pain_points", []))
                with st.expander("3. Details", True):
                    topics = st.multiselect("Topics", cfg.REPORT_DB.get('common_topics', []) + config.get('specific_topics', []))
                    demo = st.text_input("Demo Details")
                with st.expander("4. Result", True):
                    res = st.selectbox("Status", cfg.REPORT_DB.get('results', cfg.STATUS_OPTIONS))
                    nxt = st.selectbox("Next Step", cfg.REPORT_DB.get('next_steps', []))
                    note = st.text_area("Note")
                sub = st.form_submit_button("💾 Save", type="primary")

        txt = f"**{row['client_name']}**\n**1. Profile**\n- Biz: {biz}\n- Soft: {', '.join(soft) if soft else '-'}\n"
        if pain: txt += f"**2. Pain Points**{format_list(pain)}\n"
        tlk = []
        if demo: tlk.append(f"Demo: {demo}")
        if topics: tlk.append(f"Topics: {', '.join(topics)}")
        if tlk: txt += f"**3. Details**{format_list(tlk)}\n"
        txt += f"**4. Result**\n- Status: {res}\n- Next: {nxt}\n"
        if note: txt += f"**Note:** {note}"

        with c_view:
            st.markdown("##### Preview")
            st.markdown(f"<div class='report-paper'>{txt}</div>", unsafe_allow_html=True)
            if sub: db.update_report(sid, txt, "Done" if "Won" in res else "Pending"); st.success("Saved!"); time.sleep(1); st.rerun()

def render_add_lead(username):
    st.header("➕ Add Lead")
    with st.form("add"):
        c1, c2 = st.columns(2)
        n = c1.text_input("Name *"); p = c1.selectbox("Pos", cfg.POSITION_OPTIONS); s = c1.selectbox("Soft", cfg.SOFTWARE_OPTIONS); m = c2.selectbox("Act", cfg.ACTIVITY_OPTIONS); d = c2.date_input("Date"); t = c2.time_input("Time", value=datetime.strptime(cfg.DEFAULT_ALERT_TIME, "%H:%M").time())
        if st.form_submit_button("Save") and n:
            db.add_lead_transaction({"name": n, "position": p, "software": s, "milestone": m, "date": d, "time": t}, username)
            st.success("Saved!"); st.session_state['cal_key'] += 1; time.sleep(0.5); st.rerun()

def main():
    if not login_system(): return
    user, role, name = st.session_state['username'], st.session_state['role'], st.session_state['user_name_display']
    with st.sidebar:
        st.title(f"👤 {name}"); st.caption(f"Role: {role}"); target = "All"
        if role == 'manager':
            try: target = st.selectbox("Team:", ["All"] + [u['username'] for u in db.supabase.table("users").select("username").neq("role", "manager").execute().data])
            except: pass
        if st.button("Logout"): st.session_state['logged_in'] = False; st.rerun()

    df = db.get_user_data(user, role, target)
    t1, t2, t3, t4 = st.tabs(["📊 Dashboard", "📅 Calendar", "📝 Auto Report", "➕ Add"])
    with t1: render_dashboard(df)
    with t2: render_calendar(user, role, target)
    with t3: render_report_generator(df)
    with t4: render_add_lead(user)

if __name__ == "__main__":
    main()