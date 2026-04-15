# NSE Investment OS - Repository Deployment Script
# URL: https://github.com/Hope8188/nse-trader

Write-Host "--- INITIALIZING GITHUB HANDOVER (Model v3.5) ---" -ForegroundColor Cyan

# 1. Check for Git
if (!(Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Error "Git is not installed or not in your PATH. Please install Git and try again."
    exit
}

# 2. Local Repo Initialization
if (!(Test-Path .git)) {
    Write-Host "[*] Initializing local Git repository..."
    git init
}

# 3. Remote Configuration
Write-Host "[*] Configuring remote origin: https://github.com/Hope8188/nse-trader"
git remote remove origin 2>$null
git remote add origin https://github.com/Hope8188/nse-trader

# 4. Staging
Write-Host "[*] Staging files for commit..."
git add .

# 5. Commit
Write-Host "[*] Creating initial commit: 'Baseline v3.5 - Forensic Audit Hardening'"
git commit -m "Baseline v3.5 - Forensic Audit Hardening"

# 6. Push
Write-Host "[*] Pushing to main branch..."
Write-Host "Note: You may be prompted for your GitHub credentials." -ForegroundColor Yellow
git branch -M main
git push -u origin main

Write-Host "--- HANDOVER COMPLETE ---" -ForegroundColor Green
