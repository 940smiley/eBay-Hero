param([string]$PromptFile = ".\docs\PRODUCT_OVERVIEW.md")
if (!(Get-Command codex -ErrorAction SilentlyContinue)) {
  Write-Warning "Codex CLI not found in PATH."
  exit 1
}
$prompt = Get-Content $PromptFile -Raw
codex exec $prompt
