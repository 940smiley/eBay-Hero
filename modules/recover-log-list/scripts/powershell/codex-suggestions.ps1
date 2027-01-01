if (!(Get-Command codex -ErrorAction SilentlyContinue)) {
  Write-Warning "Codex CLI not found in PATH."
  exit 1
}
codex exec "Suggest improvements, enhancements, extensibility ideas, and prioritized next steps for this repository."
