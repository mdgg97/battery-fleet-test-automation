# QA-3: protect the main branch.
# After this, changes reach main only through a pull request whose checks are green:
# lint, unit tests, api tests, ui tests and coverage.
# Run from the repository root (needs the GitHub CLI, logged in):
#   powershell -ExecutionPolicy Bypass -File scripts\sprint-01\protect_main.ps1

$ErrorActionPreference = "Stop"
$Repo = "mdgg97/battery-fleet-test-automation"
$Rules = Join-Path $PSScriptRoot "branch_protection.json"

& gh api --method PUT "repos/$Repo/branches/main/protection" `
    -H "Accept: application/vnd.github+json" --input $Rules | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Could not set branch protection" }

Write-Host "main is protected. Required checks:" -ForegroundColor Green
& gh api "repos/$Repo/branches/main/protection/required_status_checks" --jq ".contexts[]"
