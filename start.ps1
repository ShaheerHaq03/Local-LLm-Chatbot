Write-Host "Starting Local LLM Chat Application..." -ForegroundColor Green
Write-Host ""

# Check if Python is installed
try {
    python --version | Out-Null
    Write-Host "✓ Python is installed" -ForegroundColor Green
} catch {
    Write-Host "✗ Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.7+ from https://python.org" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# Check if Ollama is running
try {
    $response = Invoke-WebRequest -Uri "http://localhost:11434/api/tags" -TimeoutSec 5
    Write-Host "✓ Ollama is running" -ForegroundColor Green
} catch {
    Write-Host "✗ Ollama is not running" -ForegroundColor Red
    Write-Host "Please start Ollama with: ollama serve" -ForegroundColor Yellow
    Write-Host "You can download Ollama from: https://ollama.ai" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "Installing dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt

Write-Host ""
Write-Host "Starting the web application..." -ForegroundColor Yellow
Write-Host "The application will be available at: http://localhost:5000" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the application" -ForegroundColor Gray
Write-Host ""

python app.py 