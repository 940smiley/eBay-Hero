if (!(Get-Command codex -ErrorAction SilentlyContinue)) {
  Write-Warning "Codex CLI not found in PATH."
  exit 1
}

codex exec "Review this repository for extension points, plugin boundaries, module consistency, and the safest next architectural improvements."
