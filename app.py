import os
import sqlite3
import jwt
import bcrypt
import datetime
import time
import secrets
import smtplib
import re
import contextlib
import dotenv
import streamlit as st
import plotly.graph_objects as go
from streamlit_option_menu import option_menu
from email.utils import formatdate, make_msgid
from email.mime.text import MIMEText

dotenv.load_dotenv()
from email.mime.multipart import MIMEMultipart

# 🚀 1. Force Streamlit Light Theme
os.makedirs(".streamlit", exist_ok=True)
with open(".streamlit/config.toml", "w") as f:
    f.write('[theme]\nbase="light"\nprimaryColor="#ffd803"\nbackgroundColor="#f9fcfc"\nsecondaryBackgroundColor="#e3f6f5"\ntextColor="#2d334a"\n')

st.set_page_config(page_title="Infosys Portal", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

COLORS = {
    "bg_main": "#f9fcfc", "bg_sidebar": "#e3f6f5", "bg_card": "#ffffff", "bg_card_alt": "#bae8e8",
    "text_main": "#2d334a", "text_heading": "#272343", "text_muted": "#64748b",
    "accent": "#ffd803", "accent_hover": "#e6c300", "accent_text": "#272343",
    "border": "#272343", "border_light": "#bae8e8", "success": "#34d399", "danger": "#f87171"
}

# ── Load Secrets from Colab userdata or Environment ──
def get_secret(key, default=""):
    try:
        from google.colab import userdata
        val = userdata.get(key)
        if val:
            return val
    except Exception:
        pass
    return os.environ.get(key, default)

JWT_SECRET = get_secret("JWT_SECRET", "super-secret-infosys-key-2026")
SENDER_EMAIL = get_secret("EMAIL_ADDRESS", get_secret("SENDER_EMAIL", "mohamedsipli@gmail.com"))
EMAIL_PASSWORD = get_secret("EMAIL_PASSWORD", "")
OTP_EXPIRY_MINUTES = 5

# 🚀 2. Apply Custom Neo-Brutalist CSS styling
st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&family=Inter:wght@300;400;500;600&display=swap');
    html, body, .stApp {{ background: {COLORS['bg_main']} !important; font-family: 'Inter', sans-serif !important; color: {COLORS['text_main']} !important; }}

    /* Highlight Streamlit's Native Sidebar Re-Open Button (Top-Left) as a Yellow Badge! */
    button[kind="header"], div[data-testid="stSidebarCollapsedControl"] button {{
        visibility: visible !important; display: flex !important; opacity: 1 !important;
        background-color: {COLORS['accent']} !important; border: 2px solid {COLORS['border']} !important;
        border-radius: 8px !important; padding: 6px !important; margin: 8px !important;
        box-shadow: 3px 3px 0px {COLORS['border']} !important;
    }}
    button[kind="header"] svg, div[data-testid="stSidebarCollapsedControl"] svg {{
        fill: {COLORS['text_heading']} !important; color: {COLORS['text_heading']} !important; stroke: {COLORS['text_heading']} !important;
    }}

    .block-container {{ padding: 2rem 2.5rem !important; max-width: 1200px; }}
    h1, h2, h3, h4 {{ font-family: 'Poppins', sans-serif !important; color: {COLORS['text_heading']} !important; }}
    label p {{ font-weight: 600 !important; color: {COLORS['text_heading']} !important; }}

    /* Style Streamlit's Native Container to act as our Neo-Brutalist Card */
    div[data-testid="stVerticalBlockBorderWrapper"] {{
        background-color: {COLORS['bg_card']} !important; border: 2px solid {COLORS['border']} !important;
        border-radius: 16px !important; padding: 24px !important; box-shadow: 6px 6px 0px {COLORS['border_light']} !important;
    }}

    /* Inputs */
    div[data-baseweb="base-input"], div[data-baseweb="select"] > div {{ background-color: transparent !important; border: none !important; }}
    div[data-baseweb="input"], div[data-baseweb="select"] {{ background-color: {COLORS['bg_card']} !important; border: 2px solid {COLORS['border']} !important; border-radius: 10px !important; }}
    div[data-baseweb="input"]:focus-within {{ border-color: {COLORS['accent']} !important; box-shadow: 4px 4px 0px {COLORS['border']} !important; }}
    input, div[data-baseweb="select"] span {{ color: {COLORS['text_main']} !important; -webkit-text-fill-color: {COLORS['text_main']} !important; }}

    /* Buttons */
    div[data-testid="stButton"] button {{
        background-color: {COLORS['accent']} !important; color: {COLORS['accent_text']} !important;
        border: 2px solid {COLORS['border']} !important; border-radius: 10px !important;
        font-family: 'Inter', sans-serif !important; font-weight: 700 !important; font-size: 14px !important;
        height: 48px !important; min-height: 48px !important; white-space: nowrap !important;
        display: flex !important; align-items: center !important; justify-content: center !important;
        padding: 0px 16px !important; box-shadow: 4px 4px 0px {COLORS['border']} !important; width: 100%; transition: all 0.2s ease !important;
    }}
    div[data-testid="stButton"] button:hover {{
        background-color: {COLORS['accent_hover']} !important; transform: translate(-2px, -2px) !important;
        box-shadow: 6px 6px 0px {COLORS['border']} !important;
    }}
    section[data-testid="stSidebar"] {{ background: {COLORS['bg_sidebar']} !important; border-right: 2px solid {COLORS['border']} !important; }}
    .pn-card {{ background: {COLORS['bg_card']}; border: 2px solid {COLORS['border']}; border-radius: 14px; padding: 24px; box-shadow: 4px 4px 0px {COLORS['border_light']}; }}
</style>
""", unsafe_allow_html=True)

# ── 3. Database Helper Functions ──
@contextlib.contextmanager
def get_db():
    conn = sqlite3.connect("infosys_portal.db", check_same_thread=False)
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def hash_txt(t):
    return bcrypt.hashpw(t.encode(), bcrypt.gensalt()).decode()

def check_txt(t, h):
    return bcrypt.checkpw(t.encode(), h.encode()) if h else False

# Initialize database schema and seed administrators and mentors
with get_db() as conn:
    conn.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        email TEXT UNIQUE,
        password_hash TEXT,
        security_question TEXT,
        security_answer_hash TEXT
    )""")
    # Seed Admin Account
    if not conn.execute("SELECT id FROM users WHERE email='infosys@ai'").fetchone():
        conn.execute("INSERT INTO users VALUES (NULL, ?, ?, ?, ?, ?)",
                     ("Administrator", "infosys@ai", hash_txt("admin@123"), "What is your pet name?", hash_txt("admin")))
    # Seed Mentor Accounts
    if not conn.execute("SELECT id FROM users WHERE email='springboardmentor018@gmail.com'").fetchone():
        conn.execute("INSERT INTO users VALUES (NULL, ?, ?, ?, ?, ?)",
                     ("mentor018", "springboardmentor018@gmail.com", hash_txt("Welcome@123"), "What is your pet name?", hash_txt("mentor")))
    if not conn.execute("SELECT id FROM users WHERE email='springboardmentor038@gmail.com'").fetchone():
        conn.execute("INSERT INTO users VALUES (NULL, ?, ?, ?, ?, ?)",
                     ("mentor038", "springboardmentor038@gmail.com", hash_txt("Welcome@123"), "What is your pet name?", hash_txt("mentor")))

# ── 4. Validation Helpers ──
def validate_email(email):
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, email):
        return False, "Invalid email address format."
    return True, ""

def validate_password(password):
    if len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one digit."
    if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
        return False, "Password must contain at least one special character."
    return True, ""

# ── 5. OTP & JWT Helpers ──
def make_jwt(email, is_admin=False):
    payload = {
        "email": email,
        "role": "admin" if is_admin else "user",
        "iat": datetime.datetime.utcnow(),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=2)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def verify_jwt(token):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except:
        return None

def generate_otp():
    return f"{secrets.randbelow(900000) + 100000}"

def make_otp_token(email, otp):
    payload = {
        "sub": email,
        "otp_hash": hash_txt(otp),
        "type": "password_reset_otp",
        "iat": datetime.datetime.utcnow(),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(minutes=OTP_EXPIRY_MINUTES)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")

def verify_otp_token(token, input_otp, email):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        if payload.get("sub") != email or payload.get("type") != "password_reset_otp":
            return False, "Security token mismatch."
        if check_txt(input_otp, payload["otp_hash"]):
            return True, "Valid"
        return False, "Invalid 6-digit OTP code."
    except jwt.ExpiredSignatureError:
        return False, f"⚠️ This OTP code expired after {OTP_EXPIRY_MINUTES} minutes. Please request a new one."
    except Exception as e:
        return False, "Invalid or corrupted verification token."

def trigger_otp_send(email):
    otp = generate_otp()
    st.session_state.otp_last_sent = time.time()
    st.session_state.otp_jwt_token = make_otp_token(email, otp)
    st.session_state.reset_email = email
    st.session_state.reset_mode = "otp"
    st.session_state.otp_stage = "otp_entry"
    
    if not EMAIL_PASSWORD:
        return False, "Sender email credentials (EMAIL_PASSWORD) not configured."
    
    ok, msg = send_professional_email(email, otp, EMAIL_PASSWORD)
    if ok:
        return True, "Verification code sent! Please check your inbox."
    else:
        return False, f"Failed to send email. SMTP Error: {msg}"

def send_professional_email(to_email, otp, app_pass):
    msg = MIMEMultipart('alternative')
    msg['From'] = f"Infosys Support <{SENDER_EMAIL}>"
    msg['To'] = to_email
    msg['Subject'] = "Infosys Portal - Verification Code"
    msg['Date'] = formatdate(localtime=True)
    msg['Message-ID'] = make_msgid()
    msg['Reply-To'] = SENDER_EMAIL

    text_body = f"""Your verification code for Infosys Portal is: {otp}
This code will expire in {OTP_EXPIRY_MINUTES} minutes.
If you did not request this code, please ignore this email."""

    html_body = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; background-color: #f9fcfc; margin: 0; padding: 20px; }}
            .container {{ max-width: 500px; margin: 0 auto; background-color: #ffffff; border: 2px solid #272343; border-radius: 12px; padding: 30px; text-align: center; }}
            .title {{ color: #272343; font-size: 20px; font-weight: bold; margin-bottom: 15px; }}
            .text {{ color: #4a5568; font-size: 15px; line-height: 1.5; margin-bottom: 20px; }}
            .otp-box {{ background-color: #ffd803; color: #272343; font-size: 28px; font-weight: bold; letter-spacing: 5px; padding: 15px 20px; border: 2px solid #272343; border-radius: 8px; display: inline-block; margin: 10px 0; }}
            .footer {{ color: #718096; font-size: 12px; margin-top: 25px; border-top: 1px solid #edf2f7; padding-top: 15px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="title">Infosys Portal Verification</div>
            <div class="text">We received a request to reset your password for <b>{to_email}</b>. Please use the verification code below:</div>
            <div class="otp-box">{otp}</div>
            <div class="text">This code expires in <b>{OTP_EXPIRY_MINUTES} minutes</b>.</div>
            <div class="footer">If you did not request this code, you can safely ignore this email.<br>&copy; 2026 Infosys Portal.</div>
        </div>
    </body>
    </html>
    """
    msg.attach(MIMEText(text_body, 'plain'))
    msg.attach(MIMEText(html_body, 'html'))
    try:
        s = smtplib.SMTP('smtp.gmail.com', 587)
        s.starttls()
        s.login(SENDER_EMAIL, app_pass if app_pass else "")
        s.sendmail(SENDER_EMAIL, to_email, msg.as_string())
        s.quit()
        return True, "Email sent successfully!"
    except Exception as e:
        return False, f"SMTP Error: {str(e)}"

# ── 6. Session State Management ──
for k, v in [("token", None), ("page", "Login"), ("reset_email", None), ("reset_mode", None), ("otp_stage", "email_entry"), ("otp_jwt_token", None), ("otp_last_sent", 0.0)]:
    if k not in st.session_state:
        st.session_state[k] = v

def navigate(p):
    st.session_state.page = p
    st.rerun()

def auth_header(title, sub="Intelligent Analytics Portal"):
    st.markdown(f"""
    <div style="text-align:center;padding:1.5rem 0 1rem;">
        <div style="font-size:40px;margin-bottom:10px;">⚡</div>
        <h1 style="font-size:2rem !important;margin:0;">Infosys Portal</h1>
        <p style="color:{COLORS['text_muted']};font-size:14px;margin:4px 0 0;">{sub}</p>
    </div>
    <div style="text-align:center;margin-bottom:1.5rem;"><span style="font-size:1.1rem;font-weight:700;color:{COLORS['text_heading']};">{title}</span></div>
    """, unsafe_allow_html=True)

# ── 7. Page Routing ──
if not st.session_state.token:
    if st.session_state.page not in ["Login", "Signup", "Forgot", "AdminLogin"]:
        st.session_state.page = "Login"

    _, mid, _ = st.columns([1, 1.45, 1])
    with mid:
        # ==========================================
        # LOGIN PAGE
        # ==========================================
        if st.session_state.page == "Login":
            auth_header("Sign in to your account")
            
            username_or_email = st.text_input("Username or Email address", placeholder="Username or Email address").strip()
            pwd = st.text_input("Password", type="password", placeholder="••••••••")
            st.markdown("<br>", unsafe_allow_html=True)

            col_1, col_2 = st.columns(2)
            
            if col_1.button("Sign In →", use_container_width=True):
                # Validation: Both are mandatory
                if not username_or_email or not pwd:
                    st.error("❌ Both Username/Email and Password are required.")
                else:
                    with get_db() as c:
                        # Match username OR email
                        r = c.execute("SELECT email, password_hash FROM users WHERE username=? OR email=?", (username_or_email, username_or_email)).fetchone()
                    if r and check_txt(pwd, r[1]):
                        # Generate fresh JWT
                        st.session_state.token = make_jwt(r[0], is_admin=False)
                        st.success("✅ Logged in successfully!")
                        time.sleep(0.5)
                        navigate("Dashboard")
                    else:
                        # Generic error message
                        st.error("❌ Invalid username/email or password.")
            
            if col_2.button("Forgot Password", use_container_width=True):
                navigate("Forgot")

            st.markdown("<hr style='border-color:#bae8e8;'>", unsafe_allow_html=True)
            col_signup, col_admin = st.columns(2)
            if col_signup.button("Create Account", use_container_width=True):
                navigate("Signup")
            if col_admin.button("Admin Login Portal", use_container_width=True):
                navigate("AdminLogin")

        # ==========================================
        # ADMIN LOGIN PAGE
        # ==========================================
        elif st.session_state.page == "AdminLogin":
            auth_header("Admin Sign In", "Access administrator console")
            
            admin_user = st.text_input("Admin Username", placeholder="Enter admin username").strip()
            admin_pwd = st.text_input("Admin Password", type="password", placeholder="••••••••")
            st.markdown("<br>", unsafe_allow_html=True)

            col_submit, col_back = st.columns(2)
            if col_submit.button("Login as Admin →", use_container_width=True):
                if not admin_user or not admin_pwd:
                    st.error("❌ Both Username and Password are required.")
                elif admin_user == "admin" and admin_pwd == "admin@123":
                    # Generate fresh admin JWT
                    st.session_state.token = make_jwt("admin@infosys.com", is_admin=True)
                    st.success("✅ Admin logged in successfully!")
                    time.sleep(0.5)
                    navigate("Dashboard")
                else:
                    st.error("❌ Invalid admin credentials.")

            if col_back.button("← Back to User Login", use_container_width=True):
                navigate("Login")

        # ==========================================
        # SIGNUP PAGE
        # ==========================================
        elif st.session_state.page == "Signup":
            auth_header("Create an account", "Join Infosys Portal today")
            
            uname = st.text_input("Username", placeholder="e.g. janedoe").strip()
            email = st.text_input("Email address", placeholder="you@infosys.com").lower().strip()
            pwd = st.text_input("Password", type="password", placeholder="Min 8 chars, A-Z, a-z, 0-9, special char")
            confirm_pwd = st.text_input("Confirm Password", type="password", placeholder="Re-enter password")
            sq = st.selectbox("Security Question", [
                "What is your pet name?",
                "What is your mother's maiden name?",
                "What is your favourite city?"
            ])
            sa = st.text_input("Your Answer", placeholder="Security answer").strip()
            st.markdown("<br>", unsafe_allow_html=True)

            if st.button("Create Account & Login →", use_container_width=True):
                # 1. Check all fields are filled
                if not uname or not email or not pwd or not confirm_pwd or not sa:
                    st.error("⚠️ All fields are mandatory.")
                # 2. Check password matches confirm password
                elif pwd != confirm_pwd:
                    st.error("❌ Passwords do not match.")
                else:
                    # 3. Email pattern validation
                    is_email_valid, email_err = validate_email(email)
                    # 4. Password validation
                    is_pwd_valid, pwd_err = validate_password(pwd)

                    if not is_email_valid:
                        st.error(f"❌ {email_err}")
                    elif not is_pwd_valid:
                        st.error(f"❌ {pwd_err}")
                    elif uname.lower() == "admin" or email.lower().startswith("admin@") or email.lower() == "admin@infosys.com":
                        st.error("❌ Registration of administrator accounts is not allowed.")
                    else:
                        # 5. Check unique username and email
                        with get_db() as c:
                            existing_uname = c.execute("SELECT 1 FROM users WHERE username=?", (uname,)).fetchone()
                            existing_email = c.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone()
                        
                        if existing_uname:
                            st.error("❌ Username is already registered. Please choose another.")
                        elif existing_email:
                            st.error("❌ Email is already registered. Please choose another.")
                        else:
                            try:
                                with get_db() as c:
                                    c.execute("INSERT INTO users VALUES (NULL, ?, ?, ?, ?, ?)",
                                              (uname, email, hash_txt(pwd), sq, hash_txt(sa.lower())))
                                st.session_state.token = make_jwt(email)
                                st.success("✅ Account created successfully!")
                                time.sleep(1)
                                navigate("Dashboard")
                            except sqlite3.IntegrityError:
                                st.error("❌ Username or email already registered.")

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("← Back to Sign In", use_container_width=True):
                navigate("Login")

        # ==========================================
        # FORGOT PASSWORD PAGE
        # ==========================================
        elif st.session_state.page == "Forgot":
            auth_header("Reset your password", "Choose your verification method")
            
            if not st.session_state.reset_email:
                email = st.text_input("Registered email address", placeholder="you@infosys.com").lower().strip()
                st.markdown("<br>", unsafe_allow_html=True)

                col_sq, col_otp = st.columns(2)
                
                # Method 1: Via Security Question
                if col_sq.button("Via Security Question", use_container_width=True):
                    if not email:
                        st.error("⚠️ Please enter your registered email address.")
                    else:
                        with get_db() as c:
                            r = c.execute("SELECT security_question FROM users WHERE email=?", (email,)).fetchone()
                        if r:
                            st.session_state.reset_email = email
                            st.session_state.reset_mode = "sq"
                            st.rerun()
                        else:
                            st.error("❌ Email address not found.")

                # Method 2: Via OTP
                if col_otp.button("Via OTP", use_container_width=True):
                    if not email:
                        st.error("⚠️ Please enter your registered email address.")
                    else:
                        with get_db() as c:
                            r = c.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone()
                        if r:
                            success, msg = trigger_otp_send(email)
                            if success:
                                st.success(f"✅ {msg}")
                                time.sleep(1.5)
                                st.rerun()
                            else:
                                st.error(f"❌ {msg}")
                                st.session_state.reset_email = None
                                st.session_state.reset_mode = None
                                st.session_state.otp_stage = "email_entry"
                        else:
                            st.error("❌ Email address not registered in the system.")
            else:
                # ------------------------------------------
                # Reset Flow: Via Security Question
                # ------------------------------------------
                if st.session_state.reset_mode == "sq":
                    with get_db() as c:
                        sq_question = c.execute("SELECT security_question FROM users WHERE email=?", (st.session_state.reset_email,)).fetchone()[0]
                    
                    st.info(f"❓ **Security Question:** {sq_question}")
                    ans = st.text_input("Your Answer", placeholder="Enter your answer").strip()
                    npw = st.text_input("New Password", type="password", placeholder="Min 8 chars, A-Z, a-z, 0-9, special char")
                    confirm_npw = st.text_input("Confirm New Password", type="password", placeholder="Re-enter password")
                    st.markdown("<br>", unsafe_allow_html=True)
                    
                    if st.button("Reset Password →", use_container_width=True):
                        # Password validation
                        is_pwd_valid, pwd_err = validate_password(npw)
                        if not ans or not npw or not confirm_npw:
                            st.error("⚠️ All fields are mandatory.")
                        elif not is_pwd_valid:
                            st.error(f"❌ {pwd_err}")
                        elif npw != confirm_npw:
                            st.error("❌ Passwords do not match.")
                        else:
                            with get_db() as c:
                                r = c.execute("SELECT security_answer_hash FROM users WHERE email=?", (st.session_state.reset_email,)).fetchone()
                            if r and check_txt(ans.lower(), r[0]):
                                with get_db() as c:
                                    c.execute("UPDATE users SET password_hash=? WHERE email=?", (hash_txt(npw), st.session_state.reset_email))
                                st.success("🎉 Password updated successfully!")
                                time.sleep(1.5)
                                st.session_state.reset_email = None
                                st.session_state.reset_mode = None
                                navigate("Login")
                            else:
                                st.error("❌ Incorrect security answer.")

                # ------------------------------------------
                # Reset Flow: Via OTP
                # ------------------------------------------
                elif st.session_state.reset_mode == "otp":
                    if st.session_state.otp_stage == "otp_entry":
                        st.info(f"📧 Code sent to **{st.session_state.reset_email}** (Valid for {OTP_EXPIRY_MINUTES} mins).")
                        otp_input = st.text_input("6-Digit Verification Code", placeholder="e.g. 849201", max_chars=6)
                        st.markdown("<br>", unsafe_allow_html=True)
                        
                        # Cooldown calculation
                        elapsed = time.time() - st.session_state.otp_last_sent
                        cooldown_remaining = max(0, int(30 - elapsed))
                        cooldown_active = cooldown_remaining > 0

                        col1, col2, col3 = st.columns(3)
                        if col1.button("Verify Code →", use_container_width=True):
                            if not otp_input or len(otp_input) != 6:
                                st.error("⚠️ Please enter a valid 6-digit code.")
                            else:
                                ok, msg = verify_otp_token(st.session_state.otp_jwt_token, otp_input, st.session_state.reset_email)
                                if ok:
                                    st.session_state.otp_stage = "password_reset"
                                    st.success("✅ Code verified successfully!")
                                    time.sleep(1)
                                    st.rerun()
                                else:
                                    st.error(f"❌ {msg}")
                        
                        # Resend Button
                        resend_lbl = f"Resend ({cooldown_remaining}s)" if cooldown_active else "Resend OTP"
                        if col2.button(resend_lbl, disabled=cooldown_active, use_container_width=True):
                            success, msg = trigger_otp_send(st.session_state.reset_email)
                            if success:
                                st.success(f"✅ {msg}")
                                time.sleep(1.5)
                            else:
                                st.error(f"❌ {msg}")
                                time.sleep(3.5)
                            st.rerun()

                        if col3.button("← Back", use_container_width=True):
                            st.session_state.reset_email = None
                            st.session_state.reset_mode = None
                            st.session_state.otp_stage = "email_entry"
                            st.rerun()

                        if cooldown_active:
                            time.sleep(1)
                            st.rerun()
                    
                    elif st.session_state.otp_stage == "password_reset":
                        st.markdown("<h3 style='margin-top:0;font-size:18px;text-align:center;'>Create New Password</h3>", unsafe_allow_html=True)
                        npw = st.text_input("New Password", type="password", placeholder="Min 8 chars, A-Z, a-z, 0-9, special char")
                        confirm_npw = st.text_input("Confirm New Password", type="password", placeholder="Re-enter password")
                        st.markdown("<br>", unsafe_allow_html=True)

                        col1, col2 = st.columns(2)
                        if col1.button("Update Password →", use_container_width=True):
                            # Password validation
                            is_pwd_valid, pwd_err = validate_password(npw)
                            if not npw or not confirm_npw:
                                st.error("⚠️ All fields are mandatory.")
                            elif not is_pwd_valid:
                                st.error(f"❌ {pwd_err}")
                            elif npw != confirm_npw:
                                st.error("❌ Passwords do not match.")
                            else:
                                with get_db() as c:
                                    c.execute("UPDATE users SET password_hash=? WHERE email=?", (hash_txt(npw), st.session_state.reset_email))
                                st.success("🎉 Password updated successfully!")
                                time.sleep(1.5)
                                st.session_state.reset_email = None
                                st.session_state.reset_mode = None
                                st.session_state.otp_stage = "email_entry"
                                navigate("Login")
                        
                        if col2.button("← Cancel", use_container_width=True):
                            st.session_state.reset_email = None
                            st.session_state.reset_mode = None
                            st.session_state.otp_stage = "email_entry"
                            st.rerun()

            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("← Cancel Reset", use_container_width=True):
                st.session_state.reset_email = None
                st.session_state.reset_mode = None
                st.session_state.otp_stage = "email_entry"
                navigate("Login")

# ============================================================
# DASHBOARDS (ADMIN vs USER)
# ============================================================
else:
    payload = verify_jwt(st.session_state.token)
    if not payload:
        st.session_state.token = None
        st.session_state.page = "Login"
        st.rerun()

    email = payload["email"]
    role = payload.get("role", "user")

    if role == "admin":
        uname = "Administrator"
    else:
        with get_db() as c:
            user_row = c.execute("SELECT username FROM users WHERE email=?", (email,)).fetchone()
            uname = user_row[0] if user_row else "User"

    # 🚀 SIDEBAR MENU
    with st.sidebar:
        st.markdown(f"""
        <div style="padding:16px 8px;text-align:center;">
            <div style="font-size:28px;">⚡</div>
            <div style="font-weight:700;font-size:16px;color:{COLORS['text_heading']};">Infosys Portal</div>
            <div style="font-size:11px;color:{COLORS['text_muted']};">{"Admin Panel" if role=="admin" else "Intelligent Analytics"}</div>
        </div><hr style="border-color:{COLORS['border_light']};">
        """, unsafe_allow_html=True)

        opts = ["Dashboard", "Logout"] if role=="admin" else ["Dashboard", "Analytics", "Reports", "Logout"]
        menu = option_menu(None, opts, icons=["house", "box-arrow-right"] if role=="admin" else ["house", "graph-up", "file-text", "box-arrow-right"],
                           styles={"container": {"background-color": COLORS['bg_sidebar']}, "nav-link-selected": {"background-color": COLORS['accent'], "color": COLORS['accent_text']}})
        if menu == "Logout":
            st.session_state.token = None
            st.session_state.page = "Login"
            st.rerun()

    # 🚀 ADMIN DASHBOARD
    if role == "admin":
        st.markdown(f"""
        <div style="background:{COLORS['text_heading']};border-radius:16px;padding:24px 32px;display:flex;justify-content:space-between;align-items:center;margin-bottom:24px;">
            <div><h1 style="color:{COLORS['accent']} !important;margin:0;font-size:24px !important;">Welcome, Administrator!</h1><div style="color:{COLORS['bg_card_alt']};font-size:13px;">Admin Control Panel</div></div>
            <div style="background:{COLORS['accent']};padding:8px 18px;border-radius:30px;font-weight:700;color:{COLORS['text_heading']};">🛡️ {uname}</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<h2 style='font-size:20px;margin-bottom:12px;'>👥 Registered Users</h2>", unsafe_allow_html=True)

        with get_db() as c:
            users_list = c.execute("SELECT username, email FROM users").fetchall()

        if users_list:
            rows_html = ""
            for u, e in users_list:
                rows_html += f"""
                <tr>
                    <td style="padding: 12px; border-bottom: 2px solid {COLORS['border']}; font-weight: 500;">{u}</td>
                    <td style="padding: 12px; border-bottom: 2px solid {COLORS['border']}; color: {COLORS['text_muted']};">{e}</td>
                </tr>
                """
            
            st.markdown(f"""
            <table style="width:100%; border-collapse: collapse; border: 2px solid {COLORS['border']}; background-color: {COLORS['bg_card']}; border-radius: 12px; overflow: hidden; box-shadow: 4px 4px 0px {COLORS['border_light']};">
                <thead>
                    <tr style="background-color: {COLORS['bg_sidebar']}; text-align: left;">
                        <th style="padding: 12px; border-bottom: 2px solid {COLORS['border']}; font-weight: 700;">Username</th>
                        <th style="padding: 12px; border-bottom: 2px solid {COLORS['border']}; font-weight: 700;">Email Address</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html}
                </tbody>
            </table>
            """, unsafe_allow_html=True)
        else:
            st.info("No registered users found in the system.")

    # 🚀 REGULAR USER DASHBOARD
    else:
        st.markdown(f"""
        <div style="background:{COLORS['text_heading']};border-radius:16px;padding:24px 32px;display:flex;justify-content:space-between;align-items:center;margin-bottom:24px;">
            <div><h1 style="color:{COLORS['accent']} !important;margin:0;font-size:24px !important;">Welcome, {uname}!</h1><div style="color:{COLORS['bg_card_alt']};font-size:13px;">Analytics Dashboard</div></div>
            <div style="background:{COLORS['accent']};padding:8px 18px;border-radius:30px;font-weight:700;color:{COLORS['text_heading']};">👤 {uname}</div>
        </div>
        """, unsafe_allow_html=True)

        c1, c2, c3, c4 = st.columns(4)
        for col, icon, lbl, val in [(c1, "📄", "Documents Indexed", "128"), (c2, "🔍", "Searches Today", "47"),
                                    (c3, "📊", "Efficiency Score", "98.4%"), (c4, "🛡️", "Security Status", "Secured")]:
            col.markdown(f"""
            <div class="pn-card" style="text-align:center;">
                <div style="font-size:28px;">{icon}</div>
                <div style="font-size:26px;font-weight:700;color:{COLORS['text_heading']};">{val}</div>
                <div style="color:{COLORS['text_muted']};font-size:12px;font-weight:600;">{lbl}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)
        
        # Decode and format iat and exp
        iat_ts = payload.get("iat")
        exp_ts = payload.get("exp")
        iat_str = datetime.datetime.fromtimestamp(iat_ts).strftime('%Y-%m-%d %H:%M:%S UTC') if iat_ts else "N/A"
        exp_str = datetime.datetime.fromtimestamp(exp_ts).strftime('%Y-%m-%d %H:%M:%S UTC') if exp_ts else "N/A"

        st.markdown(f"""
        <div class="pn-card" style="margin-bottom:24px;">
            <h3 style="margin-top:0;font-size:18px;margin-bottom:12px;color:{COLORS['text_heading']};">🔒 Active Session Information (JWT Decoded Claims)</h3>
            <table style="width:100%; border-collapse: collapse;">
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid {COLORS['border_light']}; font-weight: bold; width: 30%; color:{COLORS['text_heading']};">User Email (Subject)</td>
                    <td style="padding: 8px; border-bottom: 1px solid {COLORS['border_light']};">{email}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid {COLORS['border_light']}; font-weight: bold; color:{COLORS['text_heading']};">User Role</td>
                    <td style="padding: 8px; border-bottom: 1px solid {COLORS['border_light']};"><span style="background:{COLORS['accent']}; padding: 2px 8px; border-radius: 4px; font-weight:700; color:{COLORS['accent_text']};">{role.upper()}</span></td>
                </tr>
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid {COLORS['border_light']}; font-weight: bold; color:{COLORS['text_heading']};">Issued At (iat)</td>
                    <td style="padding: 8px; border-bottom: 1px solid {COLORS['border_light']};">{iat_str}</td>
                </tr>
                <tr>
                    <td style="padding: 8px; border-bottom: 1px solid {COLORS['border_light']}; font-weight: bold; color:{COLORS['text_heading']};">Expires At (exp)</td>
                    <td style="padding: 8px; border-bottom: 1px solid {COLORS['border_light']};">{exp_str}</td>
                </tr>
            </table>
        </div>
        """, unsafe_allow_html=True)

        with st.expander("👁️ View Raw JSON Web Token (JWT)"):
            st.info("This is the cryptographically signed token stored in your browser session:")
            st.code(st.session_state.token, language="jwt")

        st.markdown("<br>", unsafe_allow_html=True)
        fig = go.Figure(go.Indicator(mode="gauge+number", value=92, title={"text": "System Health Index", "font": {"color": COLORS['text_heading'], "size": 14}},
                        gauge={"axis": {"range": [0, 100]}, "bar": {"color": COLORS['accent']}, "bgcolor": COLORS['bg_card_alt'], "borderwidth": 1, "bordercolor": COLORS['border']}))
        fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", font={"color": COLORS['text_main'], "family": "Inter"}, height=260, margin=dict(l=10, r=10, t=40, b=10))
        st.plotly_chart(fig, use_container_width=True)
