# Cohere Setup Script for PowerShell
# Run this to set your Cohere API Key

Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "Hybrid RAG - Cohere Setup" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "Option 1: Interactive Setup (Recommended)" -ForegroundColor Yellow
Write-Host "==========================================" -ForegroundColor Yellow
Write-Host ""

$apiKey = Read-Host "Paste your Cohere API Key (from https://dashboard.cohere.ai/api-keys)"

if ([string]::IsNullOrWhiteSpace($apiKey)) {
    Write-Host ""
    Write-Host "[ERROR] API Key is empty. Setup cancelled." -ForegroundColor Red
    exit 1
}

# Set environment variable for current session
$env:COHERE_API_KEY = $apiKey
Write-Host "[OK] Cohere API Key set for current session" -ForegroundColor Green

# Set environment variable permanently (requires admin)
try {
    [System.Environment]::SetEnvironmentVariable("COHERE_API_KEY", $apiKey, "User")
    Write-Host "[OK] Cohere API Key saved permanently (User level)" -ForegroundColor Green
} catch {
    Write-Host "[WARN] Could not save permanently. API key set only for this session." -ForegroundColor Yellow
    Write-Host "       To save permanently, run PowerShell as Administrator" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host "Setup Complete!" -ForegroundColor Cyan
Write-Host "=====================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "To verify the key is set:" -ForegroundColor Yellow
Write-Host '  $env:COHERE_API_KEY' -ForegroundColor Gray
Write-Host ""

Write-Host "To start the web server:" -ForegroundColor Yellow
Write-Host '  python src/app_flask_hybrid.py' -ForegroundColor Gray
Write-Host ""

Write-Host "Or, use Option 2 to set it manually:" -ForegroundColor Yellow
Write-Host "`$env:COHERE_API_KEY = 'your-key-here'" -ForegroundColor Gray
Write-Host ""
