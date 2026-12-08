# Sprint 1 setup: labels, issues QA-1 ... QA-8 and the project board.
# Requirements: GitHub CLI (gh) logged in with the "project" scope:
#   gh auth login
#   gh auth refresh -s project
# Run from the repository root:
#   powershell -ExecutionPolicy Bypass -File scripts\sprint-01\setup_sprint.ps1
# The script can be run again safely: existing labels are updated, existing issues are skipped.

$ErrorActionPreference = "Stop"
$Owner = "mdgg97"
$Repo = "$Owner/battery-fleet-test-automation"
$ProjectTitle = "Battery Fleet - Sprint 1"
$IssueDir = Join-Path $PSScriptRoot "issues"

function Invoke-Gh {
    $output = & gh @args
    if ($LASTEXITCODE -ne 0) { throw "gh $($args -join ' ') failed" }
    return $output
}

Write-Host "1/4 Checking GitHub login..." -ForegroundColor Cyan
Invoke-Gh auth status | Out-Null

Write-Host "2/4 Creating labels..." -ForegroundColor Cyan
$labels = @(
    @{ name = "story";    color = "1D76DB"; desc = "User story" },
    @{ name = "bug";      color = "D73A4A"; desc = "Something is not working" },
    @{ name = "ci";       color = "5319E7"; desc = "CI/CD and quality gates" },
    @{ name = "ai-agent"; color = "0E8A16"; desc = "AI agent work" },
    @{ name = "docs";     color = "C5DEF5"; desc = "Documentation" },
    @{ name = "must";     color = "B60205"; desc = "MoSCoW: must have" },
    @{ name = "stretch";  color = "FBCA04"; desc = "Stretch goal" },
    @{ name = "sprint-1"; color = "006B75"; desc = "Sprint 1" },
    @{ name = "SP-2";     color = "EDEDED"; desc = "Story points: 2" },
    @{ name = "SP-3";     color = "EDEDED"; desc = "Story points: 3" },
    @{ name = "SP-5";     color = "EDEDED"; desc = "Story points: 5" },
    @{ name = "SP-8";     color = "EDEDED"; desc = "Story points: 8" }
)
foreach ($l in $labels) {
    Invoke-Gh label create $l.name --repo $Repo --color $l.color --description $l.desc --force | Out-Null
    Write-Host "   label $($l.name)"
}

Write-Host "3/4 Creating issues..." -ForegroundColor Cyan
$existing = Invoke-Gh issue list --repo $Repo --state all --limit 200 --json "title,url" | ConvertFrom-Json
$issueUrls = @()
foreach ($i in 1..8) {
    $meta = Get-Content (Join-Path $IssueDir "QA-$i.meta")
    $title = $meta[0].Trim()
    $labelList = $meta[1].Trim()
    $found = $existing | Where-Object { $_.title -eq $title }
    if ($found) {
        Write-Host "   skip (exists) $title"
        $issueUrls += $found.url
        continue
    }
    $url = Invoke-Gh issue create --repo $Repo --title $title `
        --body-file (Join-Path $IssueDir "QA-$i.md") --label $labelList
    $issueUrls += ($url | Select-Object -Last 1)
    Write-Host "   created $title"
}

Write-Host "4/4 Creating the project board..." -ForegroundColor Cyan
$projects = Invoke-Gh project list --owner $Owner --format json | ConvertFrom-Json
$project = $projects.projects | Where-Object { $_.title -eq $ProjectTitle }
if (-not $project) {
    $project = Invoke-Gh project create --owner $Owner --title $ProjectTitle --format json | ConvertFrom-Json
    Write-Host "   created project #$($project.number)"
}
$ErrorActionPreference = "Continue"   # gh writes notes to stderr; check exit codes instead
& gh project link $project.number --owner $Owner --repo $Repo *> $null
if ($LASTEXITCODE -eq 0) { Write-Host "   linked project to $Repo" } else { Write-Host "   project already linked" }
$added = 0
foreach ($u in $issueUrls) {
    & gh project item-add $project.number --owner $Owner --url $u *> $null
    if ($LASTEXITCODE -eq 0) { $added++ } else { Write-Host "   could not add $u" -ForegroundColor Yellow }
}
Write-Host "   added $added of $($issueUrls.Count) issues to the board"

Write-Host ""
Write-Host "Done. Open the board: $($project.url)" -ForegroundColor Green
