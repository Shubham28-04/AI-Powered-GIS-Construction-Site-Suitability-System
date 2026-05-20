Set-Location C:\Users\HP\OneDrive\Desktop\gis-ai-project\frontend
npm.cmd run build
Set-Location ..
ml_module\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
