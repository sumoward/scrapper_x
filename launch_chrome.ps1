$ErrorActionPreference = "Stop"

$chromePaths = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
)

$chromeExe = $null
foreach ($path in $chromePaths) {
    if (Test-Path -LiteralPath $path -PathType Leaf) {
        $chromeExe = $path
        break
    }
}

if (-not $chromeExe) {
    throw "Google Chrome could not be found in any of the standard install paths."
}

$userDataDir = Join-Path $env:LOCALAPPDATA "scrapper-x\chrome-profile"
$arguments = '--remote-debugging-address=127.0.0.1 --remote-debugging-port=9222 --user-data-dir="{0}"' -f $userDataDir
Start-Process -FilePath $chromeExe -ArgumentList $arguments
Write-Host "Launched a separate Chrome profile at $userDataDir. Close it after exporting."
