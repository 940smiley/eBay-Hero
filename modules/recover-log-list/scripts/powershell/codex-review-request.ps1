if (!(Get-Command codex -ErrorAction SilentlyContinue)) {
  Write-Warning "Codex CLI not found in PATH."
  exit 1
}
codex exec "Review this repository for architecture, modularity, documentation quality, launch readiness, and top risks."
