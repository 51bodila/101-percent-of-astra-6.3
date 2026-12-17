# Installs the GPT-6.3 Astra skills, the Codex profile and the AGENTS.md rules.
# Safe to run twice. Nothing of yours is overwritten: files are backed up first,
# and the AGENTS.md rules go in one marked block that is replaced on re-run.
$ErrorActionPreference = 'Stop'

$here = $PSScriptRoot
$skillsDir = Join-Path $HOME '.agents\skills'
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$begin = '<!-- BEGIN gpt-6.3-astra-skills -->'
$end = '<!-- END gpt-6.3-astra-skills -->'
$utf8 = New-Object System.Text.UTF8Encoding $false

New-Item -ItemType Directory -Force $skillsDir, $codexHome | Out-Null

Write-Host "Skills -> $skillsDir"
Get-ChildItem (Join-Path $here 'skills') -Directory | ForEach-Object {
  $dest = Join-Path $skillsDir $_.Name
  if (Test-Path $dest) {
    # Backups go outside the skills dir, so Codex never loads two skills with one name.
    $bk = Join-Path $HOME ".agents\skills-backup\$stamp"
    New-Item -ItemType Directory -Force $bk | Out-Null
    Move-Item $dest (Join-Path $bk $_.Name)
    Write-Host "  backed up old $($_.Name) -> $bk"
  }
  Copy-Item $_.FullName $dest -Recurse
  Write-Host "  + $($_.Name)"
}

$profileFile = Join-Path $codexHome 'astra.config.toml'
Write-Host "Profile -> $profileFile"
if (Test-Path $profileFile) {
  Copy-Item $profileFile "$profileFile.bak-gpt-6.3-astra-skills-$stamp"
  Write-Host "  backed up old profile -> $profileFile.bak-gpt-6.3-astra-skills-$stamp"
}
Copy-Item (Join-Path $here 'config\astra.config.toml') $profileFile

$agents = Join-Path $codexHome 'AGENTS.md'
Write-Host "AGENTS.md rules -> $agents"
$kept = ''
if (Test-Path $agents) {
  Copy-Item $agents "$agents.bak-gpt-6.3-astra-skills-$stamp"
  Write-Host "  backed up your AGENTS.md -> $agents.bak-gpt-6.3-astra-skills-$stamp"
  $lines = [System.IO.File]::ReadAllLines($agents)
  $out = New-Object System.Collections.Generic.List[string]
  $skip = $false
  foreach ($l in $lines) {
    if ($l -eq $begin) { $skip = $true; continue }
    if ($l -eq $end) { $skip = $false; continue }
    if (-not $skip) { $out.Add($l) }
  }
  $kept = ($out -join "`n").TrimEnd()
  if ($kept) { $kept += "`n`n" }
}
$rules = [System.IO.File]::ReadAllText((Join-Path $here 'AGENTS.md')).Replace("`r`n", "`n").TrimEnd()
[System.IO.File]::WriteAllText($agents, "$kept$begin`n$rules`n$end`n", $utf8)
Write-Host '  rules block written (your own lines are kept)'

Write-Host ''
Write-Host 'Done. Start Codex with:  codex -p astra'
Write-Host 'First step:  $astra-tune-instructions'
