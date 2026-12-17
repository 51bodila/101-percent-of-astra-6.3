# Removes what install.ps1 put in place: the Astra skills, the Codex profile and
# the AGENTS.md rules block. Nothing of yours is lost:
#  - a skill you edited is moved to ~/.agents/skills-backup/, not deleted
#  - a profile you edited is renamed to a .bak file
#  - AGENTS.md is backed up first; only our marked block is removed
# Your config.toml, your other skills and all backups are never touched.
# Safe to run twice: the second run changes nothing.
$ErrorActionPreference = 'Stop'

$here = $PSScriptRoot
$skillsDir = Join-Path $HOME '.agents\skills'
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
$stamp = (Get-Date -Format 'yyyyMMdd-HHmmss') + "-$PID"
$begin = '<!-- BEGIN 101-percent-of-astra-6.3 -->'
$end = '<!-- END 101-percent-of-astra-6.3 -->'
$utf8 = New-Object System.Text.UTF8Encoding $false
$acted = $false

function Test-SameDir($a, $b) {
  if (-not (Test-Path -LiteralPath $b -PathType Container)) { return $false }
  $a = (Resolve-Path -LiteralPath $a).ProviderPath
  $b = (Resolve-Path -LiteralPath $b).ProviderPath
  $fa = @(Get-ChildItem -LiteralPath $a -Recurse -File -Force | ForEach-Object { $_.FullName.Substring($a.Length) } | Sort-Object)
  $fb = @(Get-ChildItem -LiteralPath $b -Recurse -File -Force | ForEach-Object { $_.FullName.Substring($b.Length) } | Sort-Object)
  if (($fa -join '|') -cne ($fb -join '|')) { return $false }
  foreach ($f in $fa) {
    if ((Get-FileHash -LiteralPath ($a + $f)).Hash -ne (Get-FileHash -LiteralPath ($b + $f)).Hash) { return $false }
  }
  return $true
}

Write-Host "Skills -> $skillsDir"
Get-ChildItem -LiteralPath (Join-Path $here 'skills') -Directory | ForEach-Object {
  $dest = Join-Path $skillsDir $_.Name
  $item = Get-Item -LiteralPath $dest -Force -ErrorAction SilentlyContinue
  if (-not $item) { return }
  $script:acted = $true
  # A link is never deleted through: it is moved aside like an edited skill.
  $isLink = [bool]($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)
  if ((-not $isLink) -and (Test-SameDir $_.FullName $dest)) {
    Remove-Item -LiteralPath $dest -Recurse -Force
    Write-Host "  - removed $($_.Name)"
  } else {
    $bk = Join-Path $HOME ".agents\skills-backup\$stamp"
    New-Item -ItemType Directory -Force $bk | Out-Null
    Move-Item -LiteralPath $dest (Join-Path $bk $_.Name)
    Write-Host "  - $($_.Name) is not the same as this repo's copy (you or an older version changed it), so it was moved to $(Join-Path $bk $_.Name)"
  }
}

$profileSrc = Join-Path $here 'config\astra.config.toml'
$profileFile = Join-Path $codexHome 'astra.config.toml'
Write-Host "Profile -> $profileFile"
if (Test-Path -LiteralPath $profileFile) {
  $acted = $true
  if ((Get-FileHash -LiteralPath $profileSrc).Hash -eq (Get-FileHash -LiteralPath $profileFile).Hash) {
    Remove-Item -LiteralPath $profileFile -Force
    Write-Host '  - removed astra.config.toml'
  } else {
    $bak = "$profileFile.bak-101-percent-of-astra-6.3-$stamp"
    Move-Item -LiteralPath $profileFile $bak
    Write-Host "  - astra.config.toml is not the same as this repo's copy (you or an older version changed it), so it was renamed to $bak"
  }
}

$agents = Join-Path $codexHome 'AGENTS.md'
Write-Host "AGENTS.md rules -> $agents"
if (Test-Path -LiteralPath $agents -PathType Leaf) {
  # Keep a UTF-8 BOM if the file has one.
  $bytes = [System.IO.File]::ReadAllBytes($agents)
  $enc = if ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) { New-Object System.Text.UTF8Encoding $true } else { $utf8 }
  $old = [System.IO.File]::ReadAllText($agents)
  # Split into lines that keep their own line endings, so CRLF stays CRLF byte for byte.
  $toks = @([regex]::Matches($old, '[^\n]*\n|[^\n]+') | ForEach-Object { $_.Value })
  $out = New-Object System.Collections.Generic.List[string]
  $hold = New-Object System.Collections.Generic.List[string]
  $inBlock = $false
  $savedBlank = $false
  foreach ($t in $toks) {
    $l = $t -replace '\r?\n$', ''
    if ($inBlock) {
      if ($l -ceq $end) { $inBlock = $false; $hold.Clear(); $savedBlank = $false } else { $hold.Add($t) }
      continue
    }
    if ($l -ceq $begin) {
      $inBlock = $true; $hold.Clear(); $hold.Add($t); $savedBlank = $false
      # the single blank line the installer added before the block
      if ($out.Count -gt 0 -and ($out[$out.Count - 1] -ceq "`n" -or $out[$out.Count - 1] -ceq "`r`n")) { $blank = $out[$out.Count - 1]; $out.RemoveAt($out.Count - 1); $savedBlank = $true }
      continue
    }
    $out.Add($t)
  }
  if ($inBlock) {
    # BEGIN without END: leave it exactly as it was.
    if ($savedBlank) { $out.Add($blank) }
    foreach ($h in $hold) { $out.Add($h) }
  }
  $new = -join $out
  if ($new -cne $old) {
    $acted = $true
    $bak = "$agents.bak-101-percent-of-astra-6.3-$stamp"
    Copy-Item -LiteralPath $agents $bak
    Write-Host "  backed up your AGENTS.md -> $bak"
    $isLinkAgents = [bool]((Get-Item -LiteralPath $agents -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint)
    if ($new.Length -eq 0 -and -not $isLinkAgents) {
      # The file held only our block, so it did not exist before the install.
      Remove-Item -LiteralPath $agents -Force
      Write-Host '  - removed AGENTS.md (it held only the rules block)'
    } else {
      # Write through, so a symlinked AGENTS.md stays a symlink.
      [System.IO.File]::WriteAllText($agents, $new, $enc)
      Write-Host '  - removed the rules block (your own lines were kept)'
    }
  }
}

Write-Host ''
if (-not $acted) { Write-Host 'Nothing is installed, so there was nothing to remove.' }
Write-Host 'Done. Your own files were kept.'
