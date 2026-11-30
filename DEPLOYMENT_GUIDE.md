# Property-Mate — Hybrid Deployment Guide

## 1. Local CPU Development (Intel i7 8th Gen / 16 GB RAM)
- Runs without CUDA or external LLM APIs.
- **Unified Streamlit Workspace:**
  ```bat
  cd /d C:\Users\pavan\.gemini\antigravity\scratch\Property-Mate
  C:\Users\pavan\.gemini\antigravity\scratch\python_env\python.exe -m streamlit run app.py
  ```
- **FastAPI Backend Service:**
  ```bat
  C:\Users\pavan\.gemini\antigravity\scratch\python_env\python.exe -m uvicorn api.server:app --host 127.0.0.1 --port 8000
  ```

## 2. Optional Windows Tesseract OCR Setup (5 Languages)
Install Tesseract OCR for Windows (`C:\Program Files\Tesseract-OCR\tesseract.exe`) and select `eng`, `kan`, `hin`, `tam`, and `tel` language traineddata packs for scanned PDF/image recognition.

## 3. Docker Hybrid / Private On-Premises Deployment
The included `Dockerfile` bundles Python 3.13 + Tesseract OCR (`eng`, `kan`, `hin`, `tam`, `tel`):
```bash
docker build -t property-mate:latest .
docker run -p 8501:8501 property-mate:latest
```
For multi-user production scaling, configure PostgreSQL + encrypted private object storage + TLS reverse proxy while keeping `retention_policy` enforced via **Administration**.
