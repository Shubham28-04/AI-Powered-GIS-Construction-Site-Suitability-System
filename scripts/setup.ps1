Set-Location C:\Users\HP\OneDrive\Desktop\gis-ai-project

Copy-Item backend\.env.example backend\.env -ErrorAction SilentlyContinue
Copy-Item frontend\.env.example frontend\.env -ErrorAction SilentlyContinue

ml_module\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt

Set-Location frontend
npm.cmd install
Set-Location ..
