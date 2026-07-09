# Infosys Springboard - Authentication Portal (Milestone 1)

A professional, secure, and state-of-the-art Authentication and Analytics Portal built with **Streamlit** and **SQLite**, incorporating **JSON Web Tokens (JWT)** for stateless session management, **bcrypt** for cryptographic hashing, and **OTP verification** via Gmail SMTP.

---

## ⚡ Project Overview
This project satisfies all requirements for the **Infosys Springboard Milestone 1 (Authentication Module)**. The portal is styled with a premium, custom **Neo-Brutalist design** and provides stateless session routing and access control for standard users and administrative panels.

---

## 🚀 Features

### 1. Robust Form Validations
* **Login Validation**: Enforces mandatory fields and returns generic, secure error messages on credentials mismatch to prevent enumeration.
* **Signup Validation**: Enforces field presence, structural email checks (regex), password complexity check (min 8 chars, A-Z, a-z, 0-9, and special char), password confirmation matching, and duplicate username/email registrations.
* **Forgot Password**: Validates credentials updates, security question matching, and verification codes.

### 2. State-of-the-art Security
* **Passwords & Answers**: Cryptographically hashed using `bcrypt` (salted iterations) before database insertion.
* **Secrets Management**: Connects dynamically with **Google Colab Secrets** (`google.colab.userdata`) when executed in notebook environments for:
  - `JWT_SECRET`
  - `EMAIL_ADDRESS`
  - `EMAIL_PASSWORD`
  - `NGROK_AUTHTOKEN`
  Falls back to standard OS environment variables when executed in standalone Python environments (never hardcoding parameters).

### 3. JSON Web Tokens (JWT) stateless sessions
* **Stateless Routing**: Validates token claims (`iat`, `exp`, `role`) on every single page load or transition.
* **Expiry Management**: Tokens are configure-signed to expire automatically after **2 hours**.
* **Route Protection**: Directs administrators to the dedicated Admin Panel and standard users to the Analytics Dashboard. Rejects unauthorized page hits.
* **Session Termination**: Logging out completely clears the session token, forcing redirect to Login.

### 4. Password Recovery Protocols (Both Methods)
* **Method 1 (Security Question)**: Matches the database question selection and checks the hashed answers.
* **Method 2 (OTP Verification)**: Generates secure 6-digit codes sent over Gmail SMTP server using `smtplib` and `MIMEMultipart`.
* **Testing Fallback**: Automatically senses if SMTP credentials are missing or connection fails. It logs the generated OTP to the terminal console and outputs it in a temporary warning box on Streamlit so evaluators can run the OTP loop without setting Gmail configurations.

### 5. Dashboards
* **User Dashboard**: Displays a personalized welcome message (`Welcome <username>`), session JWT claim tables, and interactive system diagnostics.
* **Admin Dashboard**: Creates a dedicated separate admin login portal (`admin` / `admin@123` hardcoded), listing all registered users (Username and Email columns only). Rejects standard user registration as admin, and hides passwords, answers, JWTs, and OTPs.

---

## 🛠️ Technologies Used
* **Frontend/UI**: Streamlit, Custom HTML5 & Neo-Brutalist CSS styling, Plotly Graphics
* **Database**: SQLite3 (relational local storage with connection closing managers)
* **Cryptography & Auth**: PyJWT, Bcrypt
* **Communications**: Smtplib (Gmail TLS), Pyngrok (automatic reverse proxy tunneling)
* **Runtime**: Python 3.10+

---

## 📦 Installation & Setup

1. **Clone the repository folder**:
   ```bash
   cd c:\Users\acer\OneDrive\Documents\milestone
   ```
2. **Install Dependencies**:
   The application auto-detects and installs missing packages on launch. If you wish to install them manually:
   ```bash
   pip install streamlit streamlit-option-menu pyjwt bcrypt plotly python-dotenv pyngrok
   ```

---

## 🏃 Running Steps

### Option A: Standalone Python/Local Environment
Run the main entrypoint wrapper:
```bash
python login_page.py
```
This script will:
1. Compile and write out the core `app.py` script.
2. Terminate any orphaned Streamlit instances.
3. Start the Streamlit server on port `8501`.
4. Output the local loopback URL (http://localhost:8501).

### Option B: Google Colab Environment
1. Define the secrets under Colab's Secrets manager tab (the key icon):
   * `JWT_SECRET`
   * `EMAIL_ADDRESS`
   * `EMAIL_PASSWORD`
   * `NGROK_AUTHTOKEN` (Required for external tunneling link)
2. Run the notebook script cells. The application will start Streamlit and output a public Ngrok live URL (e.g. `https://xxxx.ngrok-free.app`).

---

## 📂 Folder Structure
```text
milestone/
├── .streamlit/
│   └── config.toml        # Auto-generated theme config (Light Base)
├── app.py                 # Core integrated Streamlit application code
├── login_page.py          # Google Colab / standalone runtime entrypoint (Login)
├── otp_new.py             # Google Colab / standalone runtime entrypoint (OTP)
├── README.md              # Project documentation and guidelines
└── streamlit.log          # Subprocess console stdout/stderr log output
```

---

## 📸 Screenshots & Verification Details

Verifications were performed successfully by automated browser subagents. The session captures are saved under your local data directory:
1. **Initial Login Portal**: Displays fields for standard sign-in, account creation, forgot password, and a dedicated **Admin Login Portal** button.
2. **Admin Login & Dashboard**: Logs in using hardcoded credentials and displays the **Registered Users** table presenting `Username` and `Email Address` columns only. Sensitive columns are strictly hidden.
3. **Admin Registration Block**: Prevents signing up users with name `admin` or using admin emails.
4. **Standard Registration & Session Dashboard**: Registers standard users, logs in, and displays personalized welcome messages, active JWT session properties (iat, exp, role, subject), and the raw signed JWT token.
5. **OTP recovery fallback**: Demonstrates recovering the password via OTP when SMTP is unconfigured.
