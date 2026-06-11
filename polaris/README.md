# 🔍 Open Insights — AI Resume Screener (Pro)

An enterprise-grade, deterministic AI resume screening dashboard built for **Open Insights**.
This application now supports dual-engine processing with **Groq** and **Google Gemini 1.5 Flash**, optimized for high-volume recruitment (~1,500+ resumes per day).

---

## ⚡ Quick Start Guide (Easiest Method)

I have created a foolproof launcher script to start everything automatically:

1. **Open the Project Folder** in File Explorer (`lumis-resume-screener`).
2. **Double-Click** the `run_screener.bat` file.
3. It will open two black windows (one for Backend, one for Frontend) and then open your browser to `http://localhost:5173`.
4. **DO NOT CLOSE** the black windows while using the screener! Closing them will stop `localhost`.

---

## 🛠️ Manual Start Guide

If you prefer to run it manually from the terminal, follow these steps in order.

### 1. Prerequisites
- **Python 3.10+** (Install from [python.org](https://www.python.org/downloads/))
- **Node.js 18+** (Install from [nodejs.org](https://nodejs.org/))
- **Select your AI Engine**:
    - **Groq API Key** (Speed) — Get at [console.groq.com](https://console.groq.com)
    - **Gemini API Key** (Bulk Volume) — Get at [aistudio.google.com](https://aistudio.google.com)

### 2. Backend Setup
Open a terminal in the root directory (`lumis-resume-screener/`):

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Start the FastAPI server
uvicorn main:app --reload --port 8000
```
*The backend is now running at `http://localhost:8000`*

### 3. Frontend Setup
Open a **second** terminal and navigate to the `frontend` directory:

```bash
# 1. Enter frontend folder
cd frontend

# 2. Install Node.js dependencies
npm install

# 3. Start the UI development server
npm run dev -- --port 5173
```
*The application is now running at **`http://localhost:5173`***

---

## 🔑 Initial Configuration

Once the app is open in your browser:
1. Click the **⚙️ Settings** button in the top right.
2. Select your **AI Intelligence Provider**:
   - **Groq (Speed)**: Best for quick one-off reviews.
   - **Gemini 1.5 (Volume)**: Best for bulk imports (up to 1,500/day).
3. Enter your **API Key** for the selected provider.
   - *Note: For Gemini, paste your key starting with `AQ...` or `AIza...`. The app will automatically "Smart-Detect" the best model for your account.*
4. (Optional) Configure **Google Drive** settings to enable cloud imports.
5. Close settings and start uploading resumes!

---

## 🚀 Scaling for Bulk Uploads (300+ Resumes)

This pro version is hardened for bulk processing:
- **Resilient AI Loop**: Includes a mandatory 2-second delay between resumes and exponential backoff retry logic.
- **Scrollable Interface**: A custom scrollable list prevents UI stretching during mass uploads.
- **Gemini Optimization**: Use **Gemini 1.5 Flash** for batches over 50 resumes to avoid Groq's daily credit limits.

---

## 📂 Key Features

- **Dual-Engine Precision**: Toggle between Llama 3.3 and Gemini 1.5 Flash.
- **Deterministic AI**: Locked parameters ensure consistent scoring across different users.
- **Google Drive Integration**: Bulk-import resumes directly from company cloud folders.
- **Persistent Memory**: Results and settings are saved in LocalStorage — no data loss on refresh.
- **Red Flag Analysis**: AI instantly identifies missing keywords or employment gaps.

---

## 🛠️ Tech Stack

- **Frontend**: React 18, Vite, CSS Variables (Dual-Theme).
- **Backend**: FastAPI (Uvicorn), Google Generative AI, Groq SDK.
- **AI Models**: Llama-3.3-70b-versatile & Gemini-Flash-Latest (supports v2.0/v3.0).
- **Security**: Local-only processing (Zero database, keys stored in browser).

---

## 🛡️ Google Cloud Setup (For Drive Integration)

If you wish to use the Google Drive import feature:
1. Create a project in the [Google Cloud Console](https://console.cloud.google.com/).
2. Enable the **Google Drive API** and **Google Picker API**.
3. Create an **OAuth 2.0 Client ID** (Web Application) and add `http://localhost:5173` to the **Authorized JavaScript Origins**.
4. Create an **API Key** and restrict it to the Drive/Picker APIs.
5. **CRITICAL**: Add your email address to the **"Test Users"** list in the OAuth Consent Screen settings to bypass the "App not verified" warning.

---

Built for **Open Insights** · High-Performance Recruitment AI
