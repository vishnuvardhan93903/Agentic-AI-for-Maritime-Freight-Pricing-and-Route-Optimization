"""
FreightQuote AI - auth.py
Standardized SQLite authentication system matching Login_Page (1).ipynb.
Supports Login, Register (with Enterprise Roles), Forgot Password (Gmail OTP), and JWT tokens.
"""
import sqlite3, jwt, bcrypt, datetime, random, smtplib, streamlit as st
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

try:
    from config import DB_PATH, JWT_SECRET_KEY, EMAIL_ID, EMAIL_PASSWORD, ADMIN_EMAIL, ADMIN_PASSWORD
    JWT_SECRET = JWT_SECRET_KEY or "super-secret-freightquote-key-2026"
except (ImportError, AttributeError):
    from config import DB_PATH
    JWT_SECRET = "super-secret-freightquote-key-2026"
    EMAIL_ID, EMAIL_PASSWORD = "", ""
    ADMIN_EMAIL, ADMIN_PASSWORD = "infosys@ai", "admin@123"

from ui_theme import COLORS

def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def hash_txt(t):
    return bcrypt.hashpw(t.encode(), bcrypt.gensalt()).decode()

def check_txt(t, h):
    try: return bcrypt.checkpw(t.encode(), h.encode()) if h else False
    except: return False

def make_jwt(email, username):
    return jwt.encode({"email": email, "username": username, "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=6)}, JWT_SECRET, algorithm="HS256")

def verify_jwt(token):
    try: return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except: return None

def send_otp_email(to_email, otp):
    if not EMAIL_ID or not EMAIL_PASSWORD:
        return False, "Gmail credentials not configured. Using console/UI fallback."
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_ID
        msg['To'] = to_email
        msg['Subject'] = "FreightQuote AI Platform - Password Reset OTP"
        
        body = f"""Hello,

You requested a password reset for your FreightQuote AI account.
Your 6-digit Verification OTP is: {otp}

This code is valid for 10 minutes. If you did not request this, please ignore this email.

Best regards,
FreightQuote AI Security Team"""
        msg.attach(MIMEText(body, 'plain'))
        
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(EMAIL_ID, EMAIL_PASSWORD)
        server.sendmail(EMAIL_ID, to_email, msg.as_string())
        server.quit()
        return True, "Email sent successfully."
    except Exception as e:
        return False, str(e)

@st.cache_resource
def init_auth():
    with get_conn() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE,
            email TEXT UNIQUE,
            password_hash TEXT,
            security_question TEXT,
            security_answer_hash TEXT,
            role TEXT DEFAULT 'User',
            failed_attempts INTEGER DEFAULT 0,
            lock_until TIMESTAMP DEFAULT NULL,
            account_status TEXT DEFAULT 'active',
            otp_resend_count INTEGER DEFAULT 0,
            otp_next_allowed TIMESTAMP DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""")
        try: conn.execute("ALTER TABLE users ADD COLUMN security_question TEXT")
        except Exception: pass
        try: conn.execute("ALTER TABLE users ADD COLUMN security_answer_hash TEXT")
        except Exception: pass
        try: conn.execute("ALTER TABLE users ADD COLUMN failed_attempts INTEGER DEFAULT 0")
        except Exception: pass
        try: conn.execute("ALTER TABLE users ADD COLUMN lock_until TIMESTAMP DEFAULT NULL")
        except Exception: pass
        try: conn.execute("ALTER TABLE users ADD COLUMN account_status TEXT DEFAULT 'active'")
        except Exception: pass
        try: conn.execute("ALTER TABLE users ADD COLUMN otp_resend_count INTEGER DEFAULT 0")
        except Exception: pass
        try: conn.execute("ALTER TABLE users ADD COLUMN otp_next_allowed TIMESTAMP DEFAULT NULL")
        except Exception: pass
        
        # Seed or update admin user
        admin_email_addr = ADMIN_EMAIL or "infosys@ai"
        admin_pw_plain = ADMIN_PASSWORD or "admin@123"
        
        existing = conn.execute("SELECT id FROM users WHERE email=?", (admin_email_addr,)).fetchone()
        if not existing:
            conn.execute("""INSERT INTO users
                         (username, email, password_hash, security_question, security_answer_hash, role)
                         VALUES (?, ?, ?, ?, ?, ?)""",
                         ("Administrator", admin_email_addr, hash_txt(admin_pw_plain), "What is your pet name?", hash_txt("admin"), "Admin"))
        else:
            # Force Admin role to ensure access
            conn.execute("UPDATE users SET role='Admin' WHERE email=?", (admin_email_addr,))
        conn.commit()

def render_auth_portal():
    init_auth()
    if "token" not in st.session_state: st.session_state["token"] = None
    if "auth_tab" not in st.session_state: st.session_state["auth_tab"] = "Login"

    st.markdown(f"""
    <div style="text-align:center;padding:1.5rem 0 1rem;">
        <div style="font-size:44px;margin-bottom:8px;">⚡</div>
        <h1 style="font-size:2rem !important;margin:0;">FreightQuote AI Portal</h1>
        <p style="color:{COLORS['text_muted']};font-size:14px;margin:4px 0 0;">Enterprise Multi-Agent Logistics & Pricing System</p>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1, 2, 1])
    with c2:
        tab1, tab2, tab3 = st.tabs(["🔐 Sign In", "📝 Register Account", "🔑 Reset Password"])

        with tab1:
            login_email = st.text_input("Email / Username", key="l_email", placeholder="infosys@ai")
            login_pw = st.text_input("Password", type="password", key="l_pw", placeholder="••••••••")
            
            if st.button("🚀 Sign In to Portal", key="btn_login"):
                if not login_email.strip() or not login_pw.strip():
                    st.error("Please enter both your email/username and password.")
                    st.stop()
                with get_conn() as conn:
                    user = conn.execute("SELECT username, email, password_hash, role, failed_attempts, lock_until, account_status, id FROM users WHERE email=? OR username=?", (login_email, login_email)).fetchone()
                
                if user:
                    u_username, u_email, u_pw_hash, u_role, u_failed, u_lock_until, u_status, u_id = user
                    
                    # 1. Permanent Lockout Check
                    if u_status == 'locked':
                        st.error("❌ Account permanently locked due to 5 failed attempts. Only the System Administrator can unlock this account via the Admin Dashboard.")
                        st.stop()
                    
                    # 2. Temporary Lockout Check
                    if u_lock_until:
                        now_dt = datetime.datetime.now()
                        lock_dt = datetime.datetime.strptime(u_lock_until, '%Y-%m-%d %H:%M:%S')
                        if now_dt < lock_dt:
                            min_val = 5 if u_failed == 3 else 15
                            st.error(f"⏳ Account temporarily locked for {min_val} minutes due to {u_failed} failed attempts.")
                            st.stop()
                    
                    # 3. Check Credentials
                    if check_txt(login_pw, u_pw_hash):
                        # Reset failed login metrics on success
                        with get_conn() as conn:
                            conn.execute("UPDATE users SET failed_attempts=0, lock_until=NULL, account_status='active' WHERE id=?", (u_id,))
                            conn.commit()
                        st.session_state["token"] = make_jwt(u_email, u_username)
                        st.session_state["username"] = u_username
                        st.session_state["role"] = u_role
                        st.success(f"Welcome back, {u_username} [{u_role}]!")
                        st.rerun()
                    else:
                        # Failed password attempt
                        new_failed = u_failed + 1
                        lock_until_str = None
                        status_str = 'active'
                        
                        if new_failed == 3:
                            lock_until_str = (datetime.datetime.now() + datetime.timedelta(minutes=5)).strftime('%Y-%m-%d %H:%M:%S')
                            msg = "⏳ Account temporarily locked for 5 minutes due to 3 failed attempts."
                        elif new_failed == 4:
                            lock_until_str = (datetime.datetime.now() + datetime.timedelta(minutes=15)).strftime('%Y-%m-%d %H:%M:%S')
                            msg = "⏳ Account temporarily locked for 15 minutes due to 4 failed attempts."
                        elif new_failed >= 5:
                            status_str = 'locked'
                            msg = "❌ Account permanently locked due to 5 failed attempts. Only the System Administrator can unlock this account via the Admin Dashboard."
                        else:
                            msg = f"Invalid email/username or password. Failed attempts: {new_failed} of 5."
                        
                        with get_conn() as conn:
                            conn.execute("UPDATE users SET failed_attempts=?, lock_until=?, account_status=? WHERE id=?", 
                                         (new_failed, lock_until_str, status_str, u_id))
                            conn.commit()
                        
                        st.error(msg)
                else:
                    # User not found (standard generic error message)
                    st.error("Invalid email/username or password.")

        with tab2:
            r_user = st.text_input("Username", key="r_u")
            r_email = st.text_input("Email Address", key="r_e")
            r_pw = st.text_input("Create Password", type="password", key="r_p")
            r_pw_confirm = st.text_input("Confirm Password", type="password", key="r_pc")
            
            # Dynamic Password Strength Policy
            pw_len = len(r_pw)
            if r_pw:
                if pw_len < 5:
                    st.markdown("Password Strength: <span style='background:#f87171;color:#fff;padding:2px 8px;border-radius:6px;font-size:12px;font-weight:bold;'>🔴 Weak</span>", unsafe_allow_html=True)
                    st.warning("Password too weak (minimum 5 characters required).")
                elif 5 <= pw_len <= 9:
                    st.markdown("Password Strength: <span style='background:#fbbf24;color:#272343;padding:2px 8px;border-radius:6px;font-size:12px;font-weight:bold;'>🟡 Average</span>", unsafe_allow_html=True)
                    st.info("Average strength (10+ characters recommended for enterprise security).")
                else:
                    st.markdown("Password Strength: <span style='background:#34d399;color:#fff;padding:2px 8px;border-radius:6px;font-size:12px;font-weight:bold;'>🟢 Good</span>", unsafe_allow_html=True)
                    st.success("Good password strength — proceed with bcrypt hashing.")

            r_role = st.selectbox("Select Enterprise Role", ["Logistics Manager", "Pricing Analyst", "Carrier Auditor", "Executive"], key="r_role")
            r_q = st.selectbox("Security Question", ["What is your pet name?", "What city were you born in?", "What is your favorite school teacher's name?"], key="r_q")
            r_a = st.text_input("Security Answer", key="r_a")
            
            if st.button("✨ Create Enterprise Account", key="btn_reg"):
                if len(r_pw) < 5:
                    st.error("Registration blocked: Password is too weak.")
                    st.stop()
                if r_pw != r_pw_confirm:
                    st.error("Registration blocked: Passwords do not match.")
                    st.stop()
                    
                if r_user and r_email and r_pw and r_a:
                    try:
                        with get_conn() as conn:
                            conn.execute("INSERT INTO users (username, email, password_hash, security_question, security_answer_hash, role) VALUES (?, ?, ?, ?, ?, ?)",
                                         (r_user, r_email, hash_txt(r_pw), r_q, hash_txt(r_a.lower().strip()), r_role))
                            conn.commit()
                        st.success(f"Account registered with role [{r_role}]! Please switch to Sign In tab.")
                    except Exception as e:
                        st.error(f"Registration failed: Email or username may already exist.")
                else:
                    st.warning("Please fill out all fields.")

        with tab3:
            f_email = st.text_input("Registered Email", key="f_e")
            
            if st.button("✉️ Send OTP / Resend OTP", key="btn_send_otp"):
                if f_email:
                    with get_conn() as conn:
                        u = conn.execute("SELECT id, otp_resend_count, otp_next_allowed FROM users WHERE email=?", (f_email,)).fetchone()
                    
                    if u:
                        u_id, r_count, next_allowed = u
                        now_dt = datetime.datetime.now()
                        
                        # Check rate limit
                        if next_allowed:
                            next_allowed_dt = datetime.datetime.strptime(next_allowed, '%Y-%m-%d %H:%M:%S')
                            if now_dt < next_allowed_dt:
                                if r_count == 1:
                                    st.error("⏳ Please wait 60 seconds before requesting another OTP.")
                                elif r_count == 2:
                                    st.error("⏳ Please wait 3 minutes before requesting another OTP.")
                                elif r_count == 3:
                                    st.error("⏳ Please wait 5 minutes before requesting another OTP.")
                                else:
                                    st.error("⚠️ Too many OTP requests. Please wait 1 hour before trying again.")
                                st.stop()
                        
                        # Generate OTP
                        otp = str(random.randint(100000, 999999))
                        st.session_state["reset_otp"] = otp
                        st.session_state["reset_email"] = f_email
                        
                        # Calculate next allowed resend cooldown
                        new_count = (r_count or 0) + 1
                        if new_count == 1: cooldown_sec = 60
                        elif new_count == 2: cooldown_sec = 180
                        elif new_count == 3: cooldown_sec = 300
                        else: cooldown_sec = 3600
                        
                        next_allowed_str = (now_dt + datetime.timedelta(seconds=cooldown_sec)).strftime('%Y-%m-%d %H:%M:%S')
                        
                        with get_conn() as conn:
                            conn.execute("UPDATE users SET otp_resend_count=?, otp_next_allowed=? WHERE id=?", 
                                         (new_count, next_allowed_str, u_id))
                            conn.commit()
                        
                        # Send OTP
                        sent, mail_msg = send_otp_email(f_email, otp)
                        if sent:
                            st.success("OTP sent to your email successfully!")
                        else:
                            st.warning(f"Console Fallback: OTP is {otp} (Reason: {mail_msg})")
                    else:
                        st.error("Email not found.")
                else:
                    st.warning("Please enter your registered email address first.")
            
            if st.session_state.get("reset_email") and st.session_state.get("reset_email") == f_email:
                ans_otp = st.text_input("Enter 6-Digit OTP", key="f_otp")
                new_pw = st.text_input("New Password", type="password", key="f_npw")
                new_pw_confirm = st.text_input("Confirm New Password", type="password", key="f_npwc")
                
                # Dynamic Password Strength Policy
                new_pw_len = len(new_pw)
                if new_pw:
                    if new_pw_len < 5:
                        st.markdown("Password Strength: <span style='background:#f87171;color:#fff;padding:2px 8px;border-radius:6px;font-size:12px;font-weight:bold;'>🔴 Weak</span>", unsafe_allow_html=True)
                        st.warning("Password too weak (minimum 5 characters required).")
                    elif 5 <= new_pw_len <= 9:
                        st.markdown("Password Strength: <span style='background:#fbbf24;color:#272343;padding:2px 8px;border-radius:6px;font-size:12px;font-weight:bold;'>🟡 Average</span>", unsafe_allow_html=True)
                        st.info("Average strength (10+ characters recommended for enterprise security).")
                    else:
                        st.markdown("Password Strength: <span style='background:#34d399;color:#fff;padding:2px 8px;border-radius:6px;font-size:12px;font-weight:bold;'>🟢 Good</span>", unsafe_allow_html=True)
                        st.success("Good password strength — proceed with bcrypt hashing.")
                
                if st.button("Confirm Password Reset", key="btn_f2"):
                    if len(new_pw) < 5:
                        st.error("Reset blocked: Password is too weak.")
                        st.stop()
                    if new_pw != new_pw_confirm:
                        st.error("Reset blocked: Passwords do not match.")
                        st.stop()
                        
                    if ans_otp == st.session_state.get("reset_otp"):
                        with get_conn() as conn:
                            conn.execute("UPDATE users SET password_hash=?, failed_attempts=0, lock_until=NULL, account_status='active', otp_resend_count=0, otp_next_allowed=NULL WHERE email=?",
                                         (hash_txt(new_pw), st.session_state["reset_email"]))
                            conn.commit()
                        st.success("Password reset successfully! Please sign in.")
                        st.session_state["reset_email"] = None
                        st.session_state["reset_otp"] = None
                    else:
                        st.error("Incorrect OTP.")
