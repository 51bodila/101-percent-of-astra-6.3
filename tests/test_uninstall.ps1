# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File tests/test_uninstall.ps1 [REPO_ROOT]
#        pwsh -NoProfile -File tests/test_uninstall.ps1 [REPO_ROOT]
# For each case: install.ps1, then uninstall.ps1, in a throwaway home. The result must equal the
# state before install, except for backup files the tools may create (AGENTS.md.bak-*,
# astra.config.toml.bak-*, .agents\skills-backup\). Empty folders the installer made are left in
# place on purpose, so the comparison covers files and symlinks only.
#   A existing .codex with AGENTS.md and config.toml, plus another skill and an old backup
#   B CODEX_HOME elsewhere                 C nothing existed before install
#   D user edited an installed skill (and the profile)   E user added lines after the block
#   F CRLF AGENTS.md with a BOM            G AGENTS.md is a symlink (skipped if links cannot be made)
#   H uninstall twice                      I home, CODEX_HOME and repo path with spaces
# Every case also runs uninstall a second time: it must change nothing and say nothing is installed.
# Isolation works as in test_install.ps1 (child gets USERPROFILE/HOMEDRIVE/HOMEPATH or HOME).
param([string]$Repo = (Join-Path $PSScriptRoot '..'))
$ErrorActionPreference = 'Stop'
$Repo = (Resolve-Path -LiteralPath $Repo).ProviderPath
$isWin = ($PSVersionTable.PSEdition -eq 'Desktop') -or ($env:OS -eq 'Windows_NT')
$exe = (Get-Process -Id $PID).Path
$begin = '<!-- BEGIN 101-percent-of-astra-6.3 -->'
$end = '<!-- END 101-percent-of-astra-6.3 -->'
$done = 'Done. Your own files were kept.'
$script:pass = 0; $script:fail = 0; $script:case = '-'
$utf8 = New-Object System.Text.UTF8Encoding $false

function Ok($m) { Write-Host "PASS  [$script:case] $m"; $script:pass++ }
function Bad($m) { Write-Host "FAIL  [$script:case] $m"; $script:fail++ }
function Check($m, [bool]$c) { if ($c) { Ok $m } else { Bad $m } }
function Hash($p) { (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash }
function Txt($p) { if (Test-Path -LiteralPath $p -PathType Leaf) { [System.IO.File]::ReadAllText($p) } else { "<<missing file>>" } }
function Put($p, $s) { [System.IO.File]::WriteAllText($p, $s, $utf8) }
# pwsh keeps its own caches in the home (.cache/.local/.config on Linux and macOS, AppData on Windows). Not ours.
function Skip-Pwsh($rel) { $rel -match '[\\/]\.(cache|local|config)[\\/]powershell' -or $rel -match '[\\/]\.(cache|local|config)$' -or $rel -match '[\\/]AppData([\\/]|$)' }
# Full listing, directories too, backups included.
function SnapAll($root) {
  $r = (Resolve-Path -LiteralPath $root).ProviderPath
  @(Get-ChildItem -LiteralPath $r -Recurse -Force | Sort-Object FullName | ForEach-Object {
    $rel = $_.FullName.Substring($r.Length)
    if (Skip-Pwsh $rel) { return }
    if ($_.LinkType -eq 'SymbolicLink') { "L $rel -> $($_.Target)" }
    elseif ($_.PSIsContainer) { "D $rel" } else { "F $rel $(Hash $_.FullName)" }
  }) -join "`n"
}
# Files and symlinks only, minus the backups the tools may create.
function SnapF($root) {
  $r = (Resolve-Path -LiteralPath $root).ProviderPath
  @(Get-ChildItem -LiteralPath $r -Recurse -Force | Sort-Object FullName | ForEach-Object {
    $rel = ($_.FullName.Substring($r.Length)).Replace('\', '/')
    if (Skip-Pwsh $rel) { return }
    if ($rel -like '*.bak-101-percent-of-astra-6.3-*' -or $rel -like '*/.agents/skills-backup/*') { return }
    if ($_.LinkType -eq 'SymbolicLink') { "L $rel -> $($_.Target)" }
    elseif (-not $_.PSIsContainer) { "F $rel $(Hash $_.FullName)" }
  }) -join "`n"
}

function Invoke-Script($name, $repoDir, $home_, $codexHome, $outFile) {
  $save = @{}
  foreach ($n in 'HOME', 'USERPROFILE', 'HOMEDRIVE', 'HOMEPATH', 'CODEX_HOME') { $save[$n] = [Environment]::GetEnvironmentVariable($n) }
  try {
    if (-not $script:realHome) {
      if ($isWin) {
        $env:USERPROFILE = $home_
        $env:HOMEDRIVE = [System.IO.Path]::GetPathRoot($home_).TrimEnd('\')
        $env:HOMEPATH = $home_.Substring($env:HOMEDRIVE.Length)
      } else { $env:HOME = $home_ }
    }
    if ($codexHome) { $env:CODEX_HOME = $codexHome } else { Remove-Item Env:CODEX_HOME -ErrorAction SilentlyContinue }
    $a = @('-NoProfile')
    if ($isWin) { $a += @('-ExecutionPolicy', 'Bypass') }
    $a += @('-File', (Join-Path $repoDir $name))
    & $exe @a *> $outFile
    return $LASTEXITCODE
  } finally {
    foreach ($n in $save.Keys) { [Environment]::SetEnvironmentVariable($n, $save[$n]) }
  }
}

$work = Join-Path ([System.IO.Path]::GetTempPath()) ("astra-untest-" + [guid]::NewGuid().ToString('N').Substring(0, 8))
New-Item -ItemType Directory -Force $work | Out-Null
$script:realHome = $false

# Isolation probe.
$probeHome = Join-Path $work 'probe'
New-Item -ItemType Directory -Force $probeHome | Out-Null
$save = @{}
foreach ($n in 'HOME', 'USERPROFILE', 'HOMEDRIVE', 'HOMEPATH') { $save[$n] = [Environment]::GetEnvironmentVariable($n) }
if ($isWin) {
  $env:USERPROFILE = $probeHome
  $env:HOMEDRIVE = [System.IO.Path]::GetPathRoot($probeHome).TrimEnd('\')
  $env:HOMEPATH = $probeHome.Substring($env:HOMEDRIVE.Length)
} else { $env:HOME = $probeHome }
$seen = (& $exe -NoProfile -Command '$HOME' | Out-String).Trim()
foreach ($n in $save.Keys) { [Environment]::SetEnvironmentVariable($n, $save[$n]) }
if ($seen -ne $probeHome) {
  if ($env:CI -eq 'true') {
    Write-Host "NOTE  could not isolate HOME (child saw '$seen'); CI is true, using the runner's real, ephemeral home."
    $script:realHome = $true
  } else {
    Write-Host "REFUSING to run: cannot isolate HOME (child saw '$seen', wanted '$probeHome') and CI is not 'true'."
    Remove-Item -Recurse -Force $work
    exit 2
  }
}

$repoBefore = SnapAll $Repo
$userAgents = "# my rules`nkeep me`n"
$userCfg = "model = `"gpt-6.2-astra`"`n`n[profiles.mine]`nmodel = `"x`"`n"

function Run-Case($name) {
  $script:case = $name
  $T = Join-Path $work "case$name"
  $H = if ($script:realHome) { $HOME } else { Join-Path $T 'home' }
  $R = $Repo
  $CH = $null
  $CD = Join-Path $H '.codex'
  $hasCfg = $true; $emptyOk = $false
  $cfgRef = $userCfg; $orig = $userAgents
  New-Item -ItemType Directory -Force $T, $H | Out-Null
  switch ($name) {
    'B' { $CH = Join-Path $T 'elsewhere\codex-data'; $CD = $CH }
    'I' {
      $H = if ($script:realHome) { $HOME } else { Join-Path $T 'my home' }
      $CH = Join-Path $T 'my codex dir'; $CD = $CH; $R = Join-Path $T 'my repo'
      New-Item -ItemType Directory -Force $H, $R | Out-Null
      Get-ChildItem -LiteralPath $Repo -Force | Where-Object { $_.Name -ne '.git' } | ForEach-Object { Copy-Item -LiteralPath $_.FullName $R -Recurse -Force }
    }
  }
  if ($name -eq 'C') { $hasCfg = $false; $emptyOk = $true; $cfgRef = $null; $orig = $null }
  else {
    New-Item -ItemType Directory -Force $CD | Out-Null
    if ($name -eq 'F') { $orig = "# my rules`r`nkeep me`r`n"; $cfgRef = "model = `"gpt-6.2-astra`"`r`n" }
    if ($name -eq 'G') {
      $cfgRef = "model = `"gpt-6.2-astra`"`n"
      New-Item -ItemType Directory -Force (Join-Path $T 'elsewhere') | Out-Null
      $real = Join-Path $T 'elsewhere\real agents.md'
      Put $real $orig
      try { New-Item -ItemType SymbolicLink -Path (Join-Path $CD 'AGENTS.md') -Target $real | Out-Null }
      catch { Write-Host "SKIP  [G] cannot create symlinks here: $($_.Exception.Message)"; return }
    } elseif ($name -eq 'F') { [System.IO.File]::WriteAllText((Join-Path $CD 'AGENTS.md'), $orig, (New-Object System.Text.UTF8Encoding $true)) }  # CRLF and a BOM, as Notepad may save it
    else { Put (Join-Path $CD 'AGENTS.md') $orig }
    Put (Join-Path $CD 'config.toml') $cfgRef
  }
  if ($name -eq 'A') {
    $o = Join-Path $H '.agents\skills\my-own-skill'; New-Item -ItemType Directory -Force $o | Out-Null; Put (Join-Path $o 'SKILL.md') "mine`n"
    Put (Join-Path $CD 'AGENTS.md.bak-old') "old`n"
    Put (Join-Path $CD 'notes.txt') "keep`n"
  }
  if ($name -eq 'I') {
    $o = Join-Path $H '.agents\skills\my own skill'; New-Item -ItemType Directory -Force $o | Out-Null; Put (Join-Path $o 'SKILL.md') "mine`n"
  }
  $agents = Join-Path $CD 'AGENTS.md'
  $before = SnapF $T

  $rcI = Invoke-Script 'install.ps1' $R $H $CH (Join-Path $work "$name.i1")
  Check 'install ran (skills present before uninstall)' (Test-Path -LiteralPath (Join-Path $H '.agents\skills\astra-retro\SKILL.md'))
  Check 'install put the block in AGENTS.md' (@([System.IO.File]::ReadAllLines($agents) | Where-Object { $_ -ceq $begin }).Count -eq 1)

  if ($name -eq 'D') {
    Add-Content -LiteralPath (Join-Path $H '.agents\skills\astra-retro\SKILL.md') 'my edit'
    Put (Join-Path $H '.agents\skills\astra-retro\extra.txt') "extra`n"
    Add-Content -LiteralPath (Join-Path $CD 'astra.config.toml') '# my profile edit'
  }
  if ($name -eq 'E') { [System.IO.File]::AppendAllText($agents, "after one`nafter two`n", $utf8) }

  $out1 = Join-Path $work "$name.u1"; $out2 = Join-Path $work "$name.u2"
  $rc1 = Invoke-Script 'uninstall.ps1' $R $H $CH $out1
  $s1 = SnapAll $T
  $rc2 = Invoke-Script 'uninstall.ps1' $R $H $CH $out2
  $s2 = SnapAll $T
  Check 'exit 0 (run 1)' ($rc1 -eq 0)
  Check 'exit 0 (run 2)' ($rc2 -eq 0)
  if ($rc1 -ne 0) { Get-Content $out1 -Tail 5 | ForEach-Object { Write-Host "      $_" } }
  if ($rc2 -ne 0) { Get-Content $out2 -Tail 5 | ForEach-Object { Write-Host "      $_" } }
  Check 'second uninstall changed nothing at all' ($s1 -ceq $s2)
  Check 'second uninstall says nothing is installed' (Select-String -LiteralPath $out2 -SimpleMatch 'Nothing is installed' -Quiet)
  Check 'first uninstall does not say nothing is installed' (-not (Select-String -LiteralPath $out1 -SimpleMatch 'Nothing is installed' -Quiet))
  Check 'run 1 ends with the Done line' ((@(Get-Content -LiteralPath $out1))[-1] -ceq $done)
  Check 'run 2 ends with the Done line' ((@(Get-Content -LiteralPath $out2))[-1] -ceq $done)

  $after = SnapF $T
  if ($emptyOk) {
    Check 'AGENTS.md left as an empty file' ((Test-Path -LiteralPath $agents) -and ((Get-Item -LiteralPath $agents).Length -eq 0))
    $after = (@($after -split "`n" | Where-Object { $_ -notlike 'F /home/.codex/AGENTS.md *' }) -join "`n")
  }
  $bakAgents = @(Get-ChildItem -LiteralPath $CD -Filter 'AGENTS.md.bak-101-percent-of-astra-6.3-*' -Force)
  if ($name -eq 'E') {
    Check 'E AGENTS.md exists' (Test-Path -LiteralPath $agents)
    Check 'E lines after the block stay, rest as before' ((Txt $agents) -ceq ($orig + "after one`nafter two`n"))
    Check 'E no BEGIN marker left' (-not (Txt $agents).Contains($begin))
    Check 'E no END marker left' (-not (Txt $agents).Contains($end))
    Check 'E astra skills gone' (-not (Test-Path -LiteralPath (Join-Path $H '.agents\skills\astra-retro')) -and -not (Test-Path -LiteralPath (Join-Path $H '.agents\skills\astra-spec-first')))
    Check 'E profile gone' (-not (Test-Path -LiteralPath (Join-Path $CD 'astra.config.toml')))
  } elseif ($name -eq 'D') {
    $bk = @(Get-ChildItem -LiteralPath (Join-Path $H '.agents\skills-backup') -Directory -ErrorAction SilentlyContinue)
    $bkSkill = if ($bk.Count -ge 1) { Join-Path $bk[0].FullName 'astra-retro' } else { '' }
    Check 'D edited skill moved to skills-backup' ($bkSkill -and (Test-Path -LiteralPath (Join-Path $bkSkill 'extra.txt')))
    Check 'D backup keeps the edit' ($bkSkill -and ((Txt (Join-Path $bkSkill 'SKILL.md')).Contains('my edit')))
    Check 'D edited skill no longer in skills' (-not (Test-Path -LiteralPath (Join-Path $H '.agents\skills\astra-retro')))
    Check 'D output says the skill was moved' (Select-String -LiteralPath $out1 -SimpleMatch "astra-retro is not the same as this repo's copy" -Quiet)
    Check 'D untouched skills deleted, not backed up' ($bk.Count -eq 1 -and @(Get-ChildItem -LiteralPath $bk[0].FullName).Count -eq 1)
    $pb = @(Get-ChildItem -LiteralPath $CD -Filter 'astra.config.toml.bak-101-percent-of-astra-6.3-*' -Force)
    Check 'D edited profile renamed to .bak' ($pb.Count -eq 1 -and (Txt $pb[0].FullName).Contains('# my profile edit'))
    Check 'D edited profile no longer in place' (-not (Test-Path -LiteralPath (Join-Path $CD 'astra.config.toml')))
    Check 'D output says the profile was renamed' (Select-String -LiteralPath $out1 -SimpleMatch "astra.config.toml is not the same as this repo's copy" -Quiet)
    Check 'D rest of state as before install' ($before -ceq $after)
  } else {
    Check 'state equals the state before install' ($before -ceq $after)
    if ($before -cne $after) { Compare-Object ($before -split "`n") ($after -split "`n") | Select-Object -First 8 | ForEach-Object { Write-Host "      $($_.SideIndicator) $($_.InputObject)" } }
    Check 'no skills-backup created' (-not (Test-Path -LiteralPath (Join-Path $H '.agents\skills-backup')))
  }

  if ($name -ne 'D') {
    Check 'AGENTS.md backup made by uninstall holds the block' (@($bakAgents | Where-Object { (Txt $_.FullName).Contains($begin) }).Count -ge 1)
    Check 'no profile backup (profile was identical)' (@(Get-ChildItem -LiteralPath $CD -Force | Where-Object { $_.Name -like 'astra.config.toml*' }).Count -eq 0)
  }
  $cfg = Join-Path $CD 'config.toml'
  if ($hasCfg) {
    Check 'config.toml byte-identical' ((Txt $cfg) -ceq $cfgRef)
    Check 'no config.toml backup' (@(Get-ChildItem -LiteralPath $CD -Force | Where-Object { $_.Name -like 'config.toml.*' }).Count -eq 0)
  } else { Check 'config.toml still absent' (-not (Test-Path -LiteralPath $cfg)) }

  switch ($name) {
    'A' {
      Check 'A other skill kept' ((Txt (Join-Path $H '.agents\skills\my-own-skill\SKILL.md')) -ceq "mine`n")
      Check 'A old backup kept' ((Txt (Join-Path $CD 'AGENTS.md.bak-old')) -ceq "old`n")
      Check 'A other file kept' ((Txt (Join-Path $CD 'notes.txt')) -ceq "keep`n")
    }
    'B' { Check 'B default .codex not created' (-not (Test-Path -LiteralPath (Join-Path $H '.codex'))) }
    'F' {
      Check 'F CRLF kept byte for byte' ((Txt $agents) -ceq $orig)
      $b = [System.IO.File]::ReadAllBytes($agents)
      Check 'F BOM kept' ($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF)
    }
    'G' {
      Check 'G AGENTS.md still a symlink' ((Get-Item -LiteralPath $agents -Force -ErrorAction SilentlyContinue).LinkType -eq 'SymbolicLink')
      Check 'G target content restored' ((Txt (Join-Path $T 'elsewhere\real agents.md')) -ceq $orig)
    }
    'I' {
      Check 'I other skill with spaces kept' ((Txt (Join-Path $H '.agents\skills\my own skill\SKILL.md')) -ceq "mine`n")
      Check 'I default .codex not created' (-not (Test-Path -LiteralPath (Join-Path $H '.codex')))
    }
  }
}

try {
  foreach ($c in 'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I') { Run-Case $c }
  $script:case = '-'
  Check 'repo files unchanged' ((SnapAll $Repo) -ceq $repoBefore)
} finally {
  if (-not $script:realHome) { Remove-Item -Recurse -Force $work -ErrorAction SilentlyContinue }
}
Write-Host ''
Write-Host "PASS: $script:pass  FAIL: $script:fail"
if ($script:fail -eq 0) { Write-Host 'ALL PASS'; exit 0 } else { Write-Host 'FAILED'; exit 1 }
