param(
    [Parameter(Mandatory=$true)]
    [string]$Folder
)

$ErrorActionPreference = "Stop"
if (-not $PSBoundParameters.ContainsKey("Folder") -or
    -not $Folder -or
    $Folder.Trim() -eq "") {

    Write-Host "ERROR: Missing or empty -Folder parameter"
    exit 1
}
# ----- Basic validation -----
if (-not (Test-Path $Folder)) {
    Write-Host "ERROR: Folder does not exist: $Folder"
    exit 1
}

if (-not $Folder -or $Folder.Trim() -eq "") {
    Write-Host "ERROR: Missing or empty -Folder parameter"
    exit 1
}

# Require PowerShell 7+
if ($PSVersionTable.PSVersion.Major -lt 7) {
    Write-Host "ERROR: This script requires PowerShell 7+ (pwsh)."
    exit 1
}

# ----- Paths and setup -----
$timestamp   = Get-Date -Format "yyyy-MM-dd_HH-mm-ss"
$logRoot     = Join-Path $PSScriptRoot "logs"
$auditLog    = Join-Path $logRoot "audit.log"

New-Item -ItemType Directory -Path $logRoot   -Force | Out-Null

# Collect images once
$images = Get-ChildItem -Path $Folder -Recurse -File | Where-Object {
    $_.Extension -match "\.(jpg|jpeg|png|heic)$"
}

if (-not $images) {
    Write-Host "No images found in $Folder"
    exit 0
}

# ----- Central audit log -----
$auditHeader = @"
=== Run: $timestamp ===
Source folder : $Folder
Images        : $($images.Count)

"@
$auditHeader | Add-Content -Path $auditLog

# Remove metadata files (no backup needed)
Write-Host "Removing metadata files..."
$metadataFiles = Get-ChildItem -Path $Folder -Recurse -File | Where-Object { $_.Name -match "\.supplemental-metadata\.json$" }
foreach ($metadataFile in $metadataFiles) {
    Remove-Item -Path $metadataFile.FullName -Force
    Write-Host "Removed metadata: $($metadataFile.FullName)"
}

# ----- 2) AI enhancement (Python, parallel inside Python) -----
Write-Host "Running AI enhancement via ai_enhance.py ..."
$pythonLog = Join-Path $logRoot "ai_enhance_$timestamp.log"

python "$PSScriptRoot\ai_enhance.py" "$Folder" "$pythonLog"
if ($LASTEXITCODE -ne 0) {
    "AI enhancement reported non-zero exit code: $LASTEXITCODE" | Add-Content -Path $auditLog
} else {
    "AI enhancement completed successfully." | Add-Content -Path $auditLog
}

# ----- 3) ImageMagick enhancement (parallel, in-place) -----
Write-Host "Running ImageMagick enhancement (in-place, parallel) ..."
$magickLog = Join-Path $logRoot "magick_$timestamp.log"

# Refresh the list of images after Python processing (HEIC files may have been converted to JPG)
$refreshed_images = Get-ChildItem -Path $Folder -Recurse -File | Where-Object {
    $_.Extension -match "\.(jpg|jpeg|png)$"
}

foreach ($image in $refreshed_images) {
    $input = $image.FullName

    $startLine = "[$(Get-Date -Format o)] START  Magick: $input"
    $startLine | Add-Content -Path $magickLog

    try {
        magick "$input" `
            -auto-level `
            -contrast-stretch 0.1x0.1% `
            -sharpen 0x1.0 `
            "$input"

        $okLine = "[$(Get-Date -Format o)] OK     Magick: $input"
        $okLine | Add-Content -Path $magickLog
    }
    catch {
        $errLine = "[$(Get-Date -Format o)] ERROR  Magick: $input - $($_.Exception.Message)"
        $errLine | Add-Content -Path $magickLog
    }
}

"ImageMagick enhancement completed." | Add-Content -Path $auditLog
"Run complete.`n" | Add-Content -Path $auditLog

Write-Host "All processing complete."
Write-Host "Logs stored in    : $logRoot"
