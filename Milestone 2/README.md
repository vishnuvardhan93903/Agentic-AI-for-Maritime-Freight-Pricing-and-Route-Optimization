# ⚡ FreightQuote AI Platform — Milestone 2 (Hardened Enterprise Edition)

FreightQuote AI is an enterprise multi-agent logistics intelligence and pricing platform. This upgraded version unifies the multi-agent ML core and LLM Copilot with a hardened security gateway, client-side safety overrides, and a fully functional administrative lifecycle management dashboard.

---

## 🏗️ System Architecture & 4-Phase Workflow

| Phase | Module / Component | Responsibility & Workflow |
| :--- | :--- | :--- |
| **Phase 1: Security Gateway** | Authentication & JWT | Enforces login, registration, and password reset (Gmail OTP verification) before unlocking the UI. Stores hashed credentials, failed login metrics, and progressive lockout status in the SQLite database. Enforces **Confirm Password checks** on all register and reset forms, alongside client-side validation. |
| **Phase 2: Domain Intelligence** | 3 Autonomous ML Agents | Evaluates pricing and cost estimation (Agent 1), route delays and weather risks (Agent 2), and carrier compliance (Agent 3). Compares standard and modern algorithms on retraining. |
| **Phase 3: Generative Advisory** | LLM Copilot & JSON | Integrates HuggingFace LLM orchestration (`llm_engine_freight.py`) to synthesize the 3 agents' numerical outputs into executive recommendations and structured JSON audit actions. Protected with chat deletion popover checks. |
| **Phase 4: System Administration** | Admin Dashboard | Restricts system administrative features exclusively to users authenticated with the role `'Admin'`. Enables user registration (with password confirmation), deletion, lockout override controls, and active ML model card review. |

---

## 🆕 Major Enhancements Added

### 1. Hardened Security & Inputs
*   **Dual-Field Password Confirmations**: Enforced `"Confirm Password"` matches during user registration, OTP password reset, and Administrator account creation.
*   **Empty Field Prevention**: Client-side validations block Sign-In attempts if credentials are left blank, preventing database load.
*   **Accidental Data Deletion Lock**: Replaced the direct Copilot chat reset button with an interactive `st.popover` prompt verification step (`Clear chat history?` ➔ `Yes, Clear`).

### 2. Upgraded ML Algorithm Retraining Pool
The 1-Click Retrain engine (`train_ml_freight.py`) has been expanded to compare more regressors and classifiers on retraining:
*   **Agent 1 (Pricing)**: Adds `LinearRegression`, `ElasticNet`, and `HistGradientBoostingRegressor` to compare alongside RandomForest and GradientBoosting.
*   **Agent 2 (Route Delay)**: Adds `HistGradientBoostingClassifier` and `SGDClassifier` (log-loss SGD wrapped in scaling pipeline).
*   **Agent 3 (Carrier Compliance)**: Adds `HistGradientBoostingClassifier` comparison.

### 3. Streamlit Navigation Dashboard & Layout
*   **🏠 Home Overview Tab**: Added a default landing dashboard containing live KPI stats (Total Quotes, Shipments, Carriers, Alerts) pulling dynamically from SQLite, plus a system guide.
*   **👤 Sidebar Neo-Brutalist Profile Card**: Wrapped active user credentials in a bordered container card with status and role badges.

---

## 🇮🇳 Localized Port Weather Coverage

Our routing and delay classifiers leverage weather updates across major Indian freight hubs:

| Port | Typical Weather Condition | Wind Speeds (kt) | Delay Impact Multiplier |
| :--- | :--- | :--- | :--- |
| **Mumbai (JNPT)** | Monsoon Rain & High Winds | 32 kt | 1.15x |
| **Mundra** | Clear / Dusty Gusts | 18 kt | 1.05x |
| **Chennai** | Tropical Cyclone Watch | 36 kt | 1.20x |
| **Cochin** | Monsoon Squalls | 24 kt | 1.10x |

---

## 🛠️ Step-by-Step Setup Guide

### 1. Colab Secrets Setup
To configure credentials, toggle **Access** ON for the following keys in Colab's left sidebar (Secrets menu):
*   `JWT_SECRET_KEY`: A long random string to sign and verify JWT login tokens.
*   `ADMIN_EMAIL_ID`: Your administrator login email (defaults to `infosys@ai`).
*   `ADMIN_PASSWORD`: A strong administrator password.
*   `NGROK_AUTHTOKEN`: Public ngrok token obtained from [ngrok.com](https://ngrok.com).
*   `HF_TOKEN`: HuggingFace Access Token used to authenticate model cache downloads.
*   `EMAIL_ID` & `EMAIL_PASSWORD`: Gmail App Password (16-characters) for SMTP OTP delivery.
*   `KAGGLE_USERNAME` & `KAGGLE_KEY`: Credentials to enable dataset downloads.

> [!NOTE]  
> **Automatic Subprocess Secret Binding:** The launch cell has been patched to programmatically pull these secrets and bind them to the shell's environment variables (`os.environ`), allowing the Streamlit background process to access them natively.

### 2. How to Run the Notebook
1. Open the notebook `FreightQuote_AI_Milestone2.ipynb` in Google Colab.
2. Under **Runtime** ➔ **Change Runtime Type**, select **T4 GPU** to enable accelerated 4-bit model inference.
3. Add your secrets to Colab Secrets as outlined above.
4. Execute the cells sequentially. Use the secure `ngrok` URL printed in the launch cell to interact with the platform.
