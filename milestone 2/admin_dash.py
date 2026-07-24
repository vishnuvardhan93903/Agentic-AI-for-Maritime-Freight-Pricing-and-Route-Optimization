"""admin_dash.py — Shared Admin Dashboard renderer for FreightQuote & FranchiseOps AI"""
import subprocess, datetime
import streamlit as st
import pandas as pd
import plotly.express as px
from db import get_conn
from notifications import get_recent_alerts, send_alert
from ui_theme import render_card, COLORS

_APP_START = datetime.datetime.now()

def _smi(query):
    try:
        r = subprocess.run(
            ["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3)
        return r.stdout.strip()
    except Exception:
        return "N/A"

def render_admin_dashboard(project="freight"):
    render_card('<h3 style="margin:0;">🛡️ Admin Dashboard — System Intelligence</h3>')

    # Streamlit Tabs for Clean Separation
    tab_health, tab_users, tab_models, tab_alerts = st.tabs([
        "⚙️ System Health & Usage",
        "👥 User Lifecycle Management",
        "📊 ML Model Cards",
        "🔔 Live Alert Log"
    ])

    # ── 1. System Health & LLM Activity ──────────────────────────────────────
    with tab_health:
        st.markdown(f'<h4 style="color:{COLORS["text_heading"]};margin:8px 0 8px;">⚙️ System Health</h4>',
                    unsafe_allow_html=True)
        gpu_mem  = _smi("memory.used")
        gpu_tot  = _smi("memory.total")
        gpu_util = _smi("utilization.gpu")
        uptime   = str(datetime.datetime.now() - _APP_START).split(".")[0]
        
        h1, h2, h3, h4 = st.columns(4)
        for col, icon, label, val in [
            (h1, "🖥️", "GPU VRAM Used",  f"{gpu_mem} / {gpu_tot} MB" if gpu_mem != "N/A" else "N/A (CPU Mode)"),
            (h2, "⚡", "GPU Utilization", f"{gpu_util}%" if gpu_util != "N/A" else "N/A"),
            (h3, "🕒", "App Uptime",      uptime),
            (h4, "✅", "LLM Status",      "Active (GPU)" if gpu_mem != "N/A" else "Active (CPU Fallback)"),
        ]:
            col.markdown(
                f'<div class="pn-card" style="text-align:center;padding:14px;">'
                f'<div style="font-size:26px;">{icon}</div>'
                f'<h3 style="margin:6px 0 2px;font-size:1.1rem;">{val}</h3>'
                f'<p style="margin:0;color:{COLORS["text_muted"]};font-size:12px;">{label}</p>'
                f'</div>', unsafe_allow_html=True)

        st.markdown("---")
        st.markdown(f'<h4 style="color:{COLORS["text_heading"]};margin:0 0 8px;">🤖 LLM Activity Monitor</h4>',
                    unsafe_allow_html=True)
        
        with get_conn() as conn:
            try:
                chat_df = pd.read_sql(
                    "SELECT username, count(*) as queries FROM chat_history "
                    "WHERE role='user' GROUP BY username ORDER BY queries DESC", conn)
                total_q = int(chat_df["queries"].sum()) if not chat_df.empty else 0
            except Exception:
                chat_df = pd.DataFrame(columns=["username","queries"])
                total_q = 0

        mc1, mc2 = st.columns([1, 1.6])
        with mc1:
            st.metric("Total Copilot Queries", total_q)
            st.dataframe(chat_df, use_container_width=True, hide_index=True)
        with mc2:
            if not chat_df.empty:
                fig = px.pie(chat_df, names="username", values="queries",
                             title="Queries per User", hole=0.4,
                             color_discrete_sequence=px.colors.sequential.Teal)
                fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                  height=250, margin=dict(l=10,r=10,t=40,b=10))
                st.plotly_chart(fig, use_container_width=True)

    # ── 2. User Lifecycle Management ─────────────────────────────────────────
    with tab_users:
        st.markdown(f'<h4 style="color:{COLORS["text_heading"]};margin:8px 0 16px;">👥 User Lifecycle Management</h4>',
                    unsafe_allow_html=True)
        
        # User Creation Form
        with st.form("add_user_form", clear_on_submit=True):
            st.markdown("##### ➕ Create New Enterprise Account")
            nc1, nc2 = st.columns(2)
            with nc1:
                new_username = st.text_input("Username", placeholder="e.g. jdoe")
                new_email = st.text_input("Email Address", placeholder="e.g. jdoe@company.com")
                new_pw = st.text_input("Initial Password", type="password", placeholder="••••••••")
            with nc2:
                new_role = st.selectbox("Assign Enterprise Role", ["Admin", "Logistics Manager", "Pricing Analyst", "Carrier Auditor", "Executive"])
                new_q = st.selectbox("Security Question", ["What is your pet name?", "What city were you born in?", "What is your favorite school teacher's name?"])
                new_a = st.text_input("Security Answer", placeholder="Answer for resets")
            
            form_submit = st.form_submit_button("✨ Create User Account")
            if form_submit:
                from auth import hash_txt
                if new_username and new_email and new_pw and new_a:
                    if len(new_pw) < 5:
                        st.error("Account creation failed: Password must be at least 5 characters long.")
                    else:
                        try:
                            with get_conn() as conn:
                                conn.execute("INSERT INTO users (username, email, password_hash, security_question, security_answer_hash, role) VALUES (?, ?, ?, ?, ?, ?)",
                                             (new_username, new_email, hash_txt(new_pw), new_q, hash_txt(new_a.lower().strip()), new_role))
                                conn.commit()
                            st.success(f"User '{new_username}' created successfully as role [{new_role}]!")
                            send_alert("In-App", "System", "User Created", f"User {new_username} added by Admin.")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to create user: Email or username may already exist.")
                else:
                    st.warning("Please fill out all fields in the form.")
        
        st.markdown("---")
        st.markdown(f'<h5 style="color:{COLORS["text_heading"]};margin:0 0 12px;">Existing Accounts</h5>',
                    unsafe_allow_html=True)
        
        with get_conn() as conn:
            try:
                users_df = pd.read_sql(
                    "SELECT id, username, role, email, failed_attempts, account_status, created_at FROM users ORDER BY id DESC", conn)
            except Exception:
                users_df = pd.DataFrame(columns=["id","username","role","email","failed_attempts","account_status","created_at"])

        if users_df.empty:
            st.info("No users registered yet.")
        else:
            # Header Row
            hc1, hc2, hc3, hc4, hc5 = st.columns([1.5, 1.5, 2.5, 1.5, 2])
            hc1.markdown("**Username**")
            hc2.markdown("**Role**")
            hc3.markdown("**Email**")
            hc4.markdown("**Status**")
            hc5.markdown("**Actions**")
            st.markdown("<div style='border-bottom: 2px solid #272343; margin-bottom: 10px;'></div>", unsafe_allow_html=True)
            
            for _, row in users_df.iterrows():
                uc1, uc2, uc3, uc4, uc5 = st.columns([1.5, 1.5, 2.5, 1.5, 2])
                uc1.markdown(f"**{row['username']}**")
                uc2.markdown(f'<span style="color:#0066cc;font-weight:600;">[{row["role"]}]</span>', unsafe_allow_html=True)
                uc3.markdown(f'<span style="color:{COLORS["text_muted"]};font-size:13px;">{row["email"]}</span>', unsafe_allow_html=True)
                
                # Determine status badge
                status_text = row["account_status"]
                failed_count = int(row["failed_attempts"] or 0)
                if status_text == 'locked':
                    uc4.markdown("<span style='color:#f87171;font-weight:700;'>🔒 Locked (Perm)</span>", unsafe_allow_html=True)
                elif failed_count >= 3:
                    uc4.markdown(f"<span style='color:#fbbf24;font-weight:700;'>⏳ Locked (Temp, {failed_count})</span>", unsafe_allow_html=True)
                else:
                    uc4.markdown("<span style='color:#34d399;font-weight:700;'>🟢 Active</span>", unsafe_allow_html=True)
                
                with uc5:
                    ac1, ac2 = st.columns(2)
                    
                    # Unlock button (visible if locked temp or permanently)
                    with ac1:
                        if status_text == 'locked' or failed_count >= 3:
                            if st.button("🔓", key=f"unlock_user_{row['id']}", help=f"Unlock {row['username']}"):
                                with get_conn() as c:
                                    c.execute("UPDATE users SET failed_attempts=0, lock_until=NULL, account_status='active' WHERE id=?", (row["id"],))
                                    c.commit()
                                st.success("User account unlocked successfully. ✅")
                                send_alert("In-App", "System", "Account Unlocked", f"User {row['username']} unlocked by Admin.")
                                st.rerun()
                        else:
                            st.write("")
                            
                    # Delete Button with Popover Confirmation
                    with ac2:
                        with st.popover("🗑️", help=f"Delete {row['username']}"):
                            st.write(f"Confirm delete?")
                            if st.button("Confirm", key=f"del_confirm_{row['id']}"):
                                with get_conn() as c:
                                    c.execute("DELETE FROM users WHERE id=?", (row["id"],))
                                    c.commit()
                                st.success(f"Deleted!")
                                send_alert("In-App", "System", "User Deleted", f"User {row['username']} deleted by Admin.")
                                st.rerun()

    # ── 3. ML Model Audit (Model Card Tab) ───────────────────────────────────
    with tab_models:
        st.markdown(f'<h4 style="color:{COLORS["text_heading"]};margin:8px 0 16px;">📈 ML Model Cards</h4>',
                    unsafe_allow_html=True)
        
        with get_conn() as conn:
            # Fetch latest metric for each agent
            a1_metric = conn.execute("SELECT model_name, r2_score, rmse, training_rows, created_at FROM ml_models WHERE agent_name='Agent1_Pricing' ORDER BY id DESC LIMIT 1").fetchone()
            a2_metric = conn.execute("SELECT model_name, r2_score, accuracy, training_rows, created_at FROM ml_models WHERE agent_name='Agent2_DelayRisk' ORDER BY id DESC LIMIT 1").fetchone()
            a3_metric = conn.execute("SELECT model_name, r2_score, accuracy, training_rows, created_at FROM ml_models WHERE agent_name='Agent3_CarrierCompliance' ORDER BY id DESC LIMIT 1").fetchone()
            
            # Fetch all model training history for audit logs
            try:
                ml_df = pd.read_sql(
                    "SELECT agent_name, model_name, r2_score as metric_score, accuracy as accuracy_score, "
                    "training_rows, created_at FROM ml_models ORDER BY id DESC", conn)
            except Exception:
                ml_df = pd.DataFrame()

        # Render Agent Cards in 3 Columns
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.markdown('<div class="pn-card" style="border-top:4px solid #ffd803; min-height: 250px;">', unsafe_allow_html=True)
            st.markdown("##### 💰 Agent 1: Pricing")
            if a1_metric:
                st.markdown(f"**Champion:** `{a1_metric[0]}`")
                st.markdown(f"**R² Score:** `{a1_metric[1]:.4f}`")
                st.markdown(f"**RMSE:** `${a1_metric[2]:,.2f}`")
                st.markdown(f"**Training Rows:** `{a1_metric[3]}`")
                st.markdown(f"<span style='font-size:11px;color:#626880;'>Last trained: {a1_metric[4]}</span>", unsafe_allow_html=True)
            else:
                st.info("No pricing model trained yet. Run retrain in Analytics & Retrain.")
            st.markdown('</div>', unsafe_allow_html=True)
            
        with col2:
            st.markdown('<div class="pn-card" style="border-top:4px solid #34d399; min-height: 250px;">', unsafe_allow_html=True)
            st.markdown("##### 🚢 Agent 2: Delay Risk")
            if a2_metric:
                st.markdown(f"**Champion:** `{a2_metric[0]}`")
                st.markdown(f"**ROC-AUC:** `{a2_metric[1]:.4f}`")
                st.markdown(f"**Accuracy:** `{a2_metric[2]*100:.2f}%`")
                st.markdown(f"**Training Rows:** `{a2_metric[3]}`")
                st.markdown(f"<span style='font-size:11px;color:#626880;'>Last trained: {a2_metric[4]}</span>", unsafe_allow_html=True)
            else:
                st.info("No route model trained yet. Run retrain in Analytics & Retrain.")
            st.markdown('</div>', unsafe_allow_html=True)
            
        with col3:
            st.markdown('<div class="pn-card" style="border-top:4px solid #f87171; min-height: 250px;">', unsafe_allow_html=True)
            st.markdown("##### ✅ Agent 3: Compliance")
            if a3_metric:
                st.markdown(f"**Champion:** `{a3_metric[0]}`")
                st.markdown(f"**ROC-AUC:** `{a3_metric[1]:.4f}`")
                st.markdown(f"**Accuracy:** `{a3_metric[2]*100:.2f}%`")
                st.markdown(f"**Training Rows:** `{a3_metric[3]}`")
                st.markdown(f"<span style='font-size:11px;color:#626880;'>Last trained: {a3_metric[4]}</span>", unsafe_allow_html=True)
            else:
                st.info("No compliance model trained yet. Run retrain in Analytics & Retrain.")
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("##### 📜 Model Registry Logs")
        if ml_df.empty:
            st.info("No model training registry logs found.")
        else:
            st.dataframe(ml_df, use_container_width=True, hide_index=True)

    # ── 4. Live Alert Log ────────────────────────────────────────────────────
    with tab_alerts:
        st.markdown(f'<h4 style="color:{COLORS["text_heading"]};margin:8px 0 12px;">🔔 Live Alert Log</h4>',
                    unsafe_allow_html=True)
        filt = st.selectbox("Filter alerts by channel", ["All","In-App","Email","SMS"], key="admin_alert_filt")
        alerts = get_recent_alerts(50)
        
        has_alerts = False
        for a in alerts:
            if filt != "All" and a[1].lower() != filt.lower():
                continue
            has_alerts = True
            badge = {"email":"#ffd803","sms":"#f87171","in-app":"#34d399"}.get(a[1].lower(),"#bae8e8")
            st.markdown(
                f'<div style="border-left:4px solid {badge};padding:4px 10px;margin:5px 0;'
                f'font-size:13px; background:#f8fafc; border-radius: 4px;"><b>[{a[1].upper()}]</b> {a[3]} '
                f'<span style="color:{COLORS["text_muted"]};float:right;">{a[4]}</span></div>',
                unsafe_allow_html=True)
        
        if not has_alerts:
            st.info(f"No alerts found for channel: {filt}")
