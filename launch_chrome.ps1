# This script launches a DEDICATED instance of Google Chrome for scraping.

# --- Instructions ---
# 1. Manually close all Chrome windows. For best results, use the Task Manager
#    (Ctrl+Shift+Esc) to end all "chrome.exe" processes.
# 2. Run this script.
# 3. A new, clean Chrome window will open. Use this to log in.
# 4. Run your Python scraper script.

Write-Host "Searching for Google Chrome..."

$chromePaths = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "$env:ProgramFiles(x86)\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
)

$chromeExe = $null
foreach ($path in $chromePaths) {
    if (Test-Path $path) {
        $chromeExe = $path
        break
    }
}

if ($chromeExe) {
    # Create a temporary profile directory inside the project folder
    $userDataDir = Join-Path $PSScriptRoot "chrome_temp_profile"

    Write-Host "Found Chrome at: $chromeExe"
    Write-Host "Launching a new, separate Chrome instance for scraping."
    Write-Host "Profile data will be stored in 'chrome_temp_profile'."

    # Launch Chrome with a dedicated user data directory to avoid conflicts
    $arguments = "--remote-debugging-port=9222 --user-data-dir=""$userDataDir"""
    Start-Process -FilePath $chromeExe -ArgumentList $arguments

    Write-Host "Chrome launched. You can now log in and then run your Python script."
} else {
    Write-Error "Google Chrome could not be found. Please add the correct path to this script."
}
