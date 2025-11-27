# Start the Flask backend server
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Crop Disease Backend Server" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Starting server on http://localhost:5001" -ForegroundColor Yellow
Write-Host "Note: Model loading may take 30-60 seconds on first run" -ForegroundColor Yellow
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

Set-Location backend_1
python app.py

