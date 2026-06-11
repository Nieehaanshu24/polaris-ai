# Polaris AI

Polaris AI is an advanced, deterministic candidate intelligence and screening platform. It leverages state-of-the-art text extraction, deterministic scoring algorithms, and robust AI fallbacks to process candidate resumes against job descriptions accurately and reliably.

## Features

- **Multi-Format Extraction:** Accurately extracts text from PDFs (including image-based PDFs using Gemini Vision OCR), DOCX, and other formats.
- **Deterministic Pipeline:** Immune to prompt injections, providing a consistent, logic-based scoring matrix to reliably compare candidates.
- **AI Fallback Resilience:** Gracefully falls back across multiple AI providers (OpenRouter, Groq, Gemini) to ensure uptime even when rate limits or API outages occur.
- **Interactive Dashboard:** Beautiful React-based interface allowing recruiters to filter, compare, and rank candidates instantly.
- **Google Drive Integration:** Directly import candidate resumes from Google Drive.
- **Batch Processing:** Processes multiple resumes concurrently for blazing-fast screening pipelines.

## Tech Stack

### Frontend
- **React 18** + **Vite**
- **Virtuoso** for efficient, large-scale list rendering
- **Vanilla CSS** with a meticulously crafted dark-mode aesthetic

### Backend
- **FastAPI** (Python) for high-performance async processing
- **SQLite** for robust, embedded database storage
- Integrations with **Nvidia NIM**, **Groq**, **OpenRouter**, and **Google Gemini** APIs

## Setup Instructions

### Backend Setup
1. Navigate to the `polaris/` directory.
2. Install the required dependencies: `pip install -r requirements.txt` (or install FastAPI, Uvicorn, Python-docx, PDFPlumber, Google-GenAI, etc.).
3. Configure your `.env` file with necessary API keys (e.g., `GEMINI_API_KEY`, `NVIDIA_API_KEY`, `OPENROUTER_API_KEY`, etc.).
4. Run the Uvicorn server:
   ```bash
   python -m uvicorn main:app --host 0.0.0.0 --port 8000
   ```

### Frontend Setup
1. Navigate to the `frontend/` directory.
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the Vite dev server:
   ```bash
   npm run dev
   ```

## License
Proprietary / Confidential. All rights reserved.
