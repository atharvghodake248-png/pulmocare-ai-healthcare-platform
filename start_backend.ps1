# Run PulmoCare AI Backend using Python 3.11 (where FastAPI, PyTorch, timm, and MySQL drivers are installed)
Set-Location -Path "$PSScriptRoot\backend"
& "C:\Program Files\Python311\python.exe" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
