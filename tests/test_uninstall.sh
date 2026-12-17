#!/usr/bin/env bash
# Usage: bash tests/test_uninstall.sh [REPO_ROOT]   (default: repo this file lives in)
# For each case: install.sh, then uninstall.sh, in a throwaway HOME. The result must equal the
# state before install, except for backup files the tools may create (AGENTS.md.bak-*,
# astra.config.toml.bak-*, ~/.agents/skills-backup/). Runs on Linux and macOS (bash 3.2, BSD tools).
# Empty folders the installer made (~/.agents/skills, ~/.codex) are left in place on purpose, so the
# comparison covers files and symlinks only.
#   A existing ~/.codex with AGENTS.md and config.toml, plus another skill and an old backup
#   B CODEX_HOME elsewhere                 C nothing existed before install
#   D user edited an installed skill       E user added lines after the block
#   F CRLF AGENTS.md                       G AGENTS.md is a symlink
#   H uninstall twice                      I HOME, CODEX_HOME and repo path with spaces
# Every case also runs uninstall a second time: it must change nothing and say nothing is installed.
set -u
REPO="${1:-$(dirname "$0")/..}"
REPO="$(cd "$REPO" && pwd)"
REAL_HOME="${HOME:-}"
BEGIN='<!-- BEGIN 101-percent-of-astra-6.3 -->'
END='<!-- END 101-percent-of-astra-6.3 -->'
PASSES=0
FAILS=0
CASE="-"
ROOT="$(mktemp -d "${TMPDIR:-/tmp}/astra-untest.XXXXXX")"
trap 'rm -rf "$ROOT"' EXIT
mkdir -p "$ROOT/logs"

ok()  { echo "PASS  [$CASE] $1"; PASSES=$((PASSES+1)); }
bad() { echo "FAIL  [$CASE] $1"; FAILS=$((FAILS+1)); }
check() { local d="$1"; shift; if "$@" >/dev/null 2>&1; then ok "$d"; else bad "$d"; fi; }

# Files and symlinks under $1 with checksums, minus the backups the tools may create.
snapf() {
  ( cd "$1" && find . \( -type f -o -type l \) | LC_ALL=C sort | while IFS= read -r p; do
      case "$p" in
        *.bak-101-percent-of-astra-6.3-*|*/.agents/skills-backup/*) continue ;;
      esac
      if [ -L "$p" ]; then echo "L $p -> $(readlink "$p")"
      else echo "F $p $(cksum < "$p")"; fi
    done )
}
snapall() { # everything, backups included, directories too
  ( cd "$1" && find . | LC_ALL=C sort | while IFS= read -r p; do
      if [ -L "$p" ]; then echo "L $p -> $(readlink "$p")"
      elif [ -d "$p" ]; then echo "D $p"
      else echo "F $p $(cksum < "$p")"; fi
    done )
}
# Only the paths the installers can write. Codex itself writes sessions and logs
# under ~/.codex all the time, so a snapshot of the whole folder would fail on any
# computer where Codex is running.
real_snap() {
  [ -n "$REAL_HOME" ] || return 0
  local p
  for p in "$REAL_HOME/.codex/AGENTS.md" "$REAL_HOME/.codex/AGENTS.override.md" \
           "$REAL_HOME/.codex/astra.config.toml" "$REAL_HOME/.codex/config.toml" \
           "$REAL_HOME"/.codex/*.bak-101-percent-of-astra-6.3-* \
           "$REAL_HOME"/.agents/skills/astra-* "$REAL_HOME/.agents/skills-backup"; do
    if [ -L "$p" ]; then echo "L $p -> $(readlink "$p") $(cksum < "$p" 2>/dev/null)"
    elif [ -d "$p" ]; then echo "D $p"; snapall "$p"
    elif [ -e "$p" ]; then echo "F $p $(cksum < "$p")"; fi
  done
}
repo_snap() { ( cd "$REPO" && find . -path ./.git -prune -o -type f -print | LC_ALL=C sort | while IFS= read -r p; do echo "$p $(cksum < "$p")"; done ); }

write_user_files() { # dir
  mkdir -p "$1"
  printf '# my rules\nkeep me\n' > "$1/AGENTS.md"
  printf 'model = "gpt-6.2-astra"\n\n[profiles.mine]\nmodel = "x"\n' > "$1/config.toml"
}

run_case() {
  CASE="$1"
  local T="$ROOT/case$CASE" H CD CH="" R="$REPO" HASCFG=1 EMPTY_OK=0
  H="$T/home"
  mkdir -p "$T/fakebin"
  printf '#!/bin/sh\necho "$@" >> "%s/logs/%s.sudo"\nexit 1\n' "$ROOT" "$CASE" > "$T/fakebin/sudo"
  chmod +x "$T/fakebin/sudo"
  CD="$H/.codex"
  local ORIG="$ROOT/logs/$CASE.orig-agents" CFGREF="$ROOT/logs/$CASE.orig-config"
  case "$CASE" in
    A) mkdir -p "$H"; write_user_files "$CD"
       mkdir -p "$H/.agents/skills/my-own-skill"; echo "mine" > "$H/.agents/skills/my-own-skill/SKILL.md"
       echo "old" > "$CD/AGENTS.md.bak-old"
       echo "keep" > "$CD/notes.txt" ;;
    B) mkdir -p "$H"; CH="$T/elsewhere/codex-data"; CD="$CH"; write_user_files "$CD" ;;
    C) mkdir -p "$H"; HASCFG=0; EMPTY_OK=1 ;;
    D) mkdir -p "$H"; write_user_files "$CD" ;;
    E) mkdir -p "$H"; write_user_files "$CD" ;;
    F) mkdir -p "$H" "$CD"
       printf '# my rules\r\nkeep me\r\n' > "$CD/AGENTS.md"
       printf 'model = "gpt-6.2-astra"\r\n' > "$CD/config.toml" ;;
    G) mkdir -p "$H" "$CD" "$T/elsewhere"
       printf '# my rules\nkeep me\n' > "$T/elsewhere/real agents.md"
       ln -s "$T/elsewhere/real agents.md" "$CD/AGENTS.md"
       if [ ! -L "$CD/AGENTS.md" ]; then echo "SKIP  [G] this system can't make symlinks"; return 0; fi
       printf 'model = "gpt-6.2-astra"\n' > "$CD/config.toml" ;;
    H) mkdir -p "$H"; write_user_files "$CD" ;;
    I) H="$T/my home"; CH="$T/my codex dir"; CD="$CH"; R="$T/my repo"
       mkdir -p "$H" "$R"
       ( cd "$REPO" && tar cf - --exclude=.git . ) | ( cd "$R" && tar xf - )
       write_user_files "$CD"
       mkdir -p "$H/.agents/skills/my own skill"; echo "mine" > "$H/.agents/skills/my own skill/SKILL.md" ;;
  esac
  [ -e "$CD/AGENTS.md" ] && cat "$CD/AGENTS.md" > "$ORIG"
  [ "$HASCFG" = 1 ] && cat "$CD/config.toml" > "$CFGREF"

  local before_real before_repo before after
  before_real="$(real_snap)"; before_repo="$(repo_snap)"
  before="$(snapf "$T")"

  runit() { # script n
    if [ -n "$CH" ]; then
      ( cd "$T" && env -i PATH="$T/fakebin:$PATH" ${TEMP:+"TEMP=$TEMP"} ${TMP:+"TMP=$TMP"} ${TMPDIR:+"TMPDIR=$TMPDIR"} HOME="$H" CODEX_HOME="$CH" bash "$R/$1" </dev/null >"$ROOT/logs/$CASE.$1.$2" 2>&1 )
    else
      ( cd "$T" && env -i PATH="$T/fakebin:$PATH" ${TEMP:+"TEMP=$TEMP"} ${TMP:+"TMP=$TMP"} ${TMPDIR:+"TMPDIR=$TMPDIR"} HOME="$H" bash "$R/$1" </dev/null >"$ROOT/logs/$CASE.$1.$2" 2>&1 )
    fi
  }
  local ilog="$ROOT/logs/$CASE.install.sh.1" ulog1="$ROOT/logs/$CASE.uninstall.sh.1" ulog2="$ROOT/logs/$CASE.uninstall.sh.2"
  runit install.sh 1
  check "install ran (skills present before uninstall)" test -f "$H/.agents/skills/astra-retro/SKILL.md"
  check "install put the block in AGENTS.md" grep -qxF "$BEGIN" "$CD/AGENTS.md"

  # case-specific changes made after install
  case "$CASE" in
    D) echo "my edit" >> "$H/.agents/skills/astra-retro/SKILL.md"
       echo "extra" > "$H/.agents/skills/astra-retro/extra.txt"
       echo "# my profile edit" >> "$CD/astra.config.toml" ;;
    E) printf 'after one\nafter two\n' >> "$CD/AGENTS.md" ;;
    F) sed 's/\r$//; s/$/\r/' "$CD/AGENTS.md" > "$ROOT/logs/crlf.tmp"; cat "$ROOT/logs/crlf.tmp" > "$CD/AGENTS.md" ;;
  esac

  local rc1 rc2 s1 s2
  runit uninstall.sh 1; rc1=$?
  s1="$(snapall "$T")"
  runit uninstall.sh 2; rc2=$?
  s2="$(snapall "$T")"
  [ "$rc1" = 0 ] && ok "exit 0 (run 1)" || bad "exit $rc1 (run 1): $(tail -n 3 "$ulog1" | tr '\n' ' ')"
  [ "$rc2" = 0 ] && ok "exit 0 (run 2)" || bad "exit $rc2 (run 2): $(tail -n 3 "$ulog2" | tr '\n' ' ')"
  check "second uninstall changed nothing at all" test "$s1" = "$s2"
  check "second uninstall says nothing is installed" grep -qF 'Nothing is installed' "$ulog2"
  check "first uninstall does not say nothing is installed" bash -c '! grep -qF "Nothing is installed" "$1"' _ "$ulog1"
  check "run 1 ends with the Done line" test "$(tail -n 1 "$ulog1")" = "Done. Your own files were kept."
  check "run 2 ends with the Done line" test "$(tail -n 1 "$ulog2")" = "Done. Your own files were kept."

  # state equals the state before install (except backups)
  after="$(snapf "$T")"
  if [ "$EMPTY_OK" = 1 ]; then
    check "AGENTS.md removed (it held only the block)" test ! -e "$CD/AGENTS.md"
  fi
  if [ "$CASE" = E ]; then
    check "E lines after the block stay, rest as before" test "$(cat "$CD/AGENTS.md"; echo x)" = "$(cat "$ORIG"; printf 'after one\nafter two\n'; echo x)"
    check "E no BEGIN marker left" bash -c '! grep -qF "$1" "$2"' _ "$BEGIN" "$CD/AGENTS.md"
    check "E no END marker left" bash -c '! grep -qF "$1" "$2"' _ "$END" "$CD/AGENTS.md"
    check "E astra skills gone" test ! -e "$H/.agents/skills/astra-retro" -a ! -e "$H/.agents/skills/astra-spec-first"
    check "E profile gone" test ! -e "$CD/astra.config.toml"
  elif [ "$CASE" = D ]; then
    local bkdir; bkdir="$(ls -d "$H"/.agents/skills-backup/*/astra-retro 2>/dev/null | head -n 1)"
    check "D edited skill moved to skills-backup" test -n "$bkdir" -a -f "$bkdir/extra.txt"
    check "D backup keeps the edit" grep -qx 'my edit' "$bkdir/SKILL.md"
    check "D edited skill no longer in skills/" test ! -e "$H/.agents/skills/astra-retro"
    check "D output says the skill was moved" grep -qF "astra-retro is not the same as this repo's copy" "$ulog1"
    check "D untouched skills deleted, not backed up" test "$(ls "$H"/.agents/skills-backup/*/ | grep -c astra-)" = 1
    check "D edited profile renamed to .bak" grep -qx '# my profile edit' "$CD"/astra.config.toml.bak-101-percent-of-astra-6.3-*
    check "D edited profile no longer in place" test ! -e "$CD/astra.config.toml"
    check "D output says the profile was renamed" grep -qF "astra.config.toml is not the same as this repo's copy" "$ulog1"
    check "D rest of state as before install" test "$before" = "$after"
  else
    check "state equals the state before install" test "$before" = "$after"
    if ! [ "$before" = "$after" ]; then diff <(echo "$before") <(echo "$after") | head -n 8; fi
    check "no skills-backup created" test ! -e "$H/.agents/skills-backup"
  fi

  # uninstaller's own backups
  if [ "$CASE" != D ]; then
    check "AGENTS.md backup made by uninstall holds the block" bash -c 'grep -lF "$1" "$2"/AGENTS.md.bak-101-percent-of-astra-6.3-* >/dev/null 2>&1' _ "$BEGIN" "$CD"
  fi
  if [ "$CASE" != D ]; then check "no profile backup (profile was identical)" test -z "$(ls "$CD" 2>/dev/null | grep '^astra.config.toml')"; fi
  if [ "$HASCFG" = 1 ]; then
    check "config.toml byte-identical" cmp -s "$CFGREF" "$CD/config.toml"
    check "no config.toml backup" test -z "$(ls "$CD" | grep '^config.toml.')"
  else
    check "config.toml still absent" test ! -e "$CD/config.toml"
  fi
  check "never called sudo" test ! -e "$ROOT/logs/$CASE.sudo"
  check "real HOME .codex/.agents untouched" test "$before_real" = "$(real_snap)"
  check "repo files unchanged" test "$before_repo" = "$(repo_snap)"

  case "$CASE" in
    A) check "A other skill kept" grep -qx mine "$H/.agents/skills/my-own-skill/SKILL.md"
       check "A old backup kept" grep -qx old "$CD/AGENTS.md.bak-old"
       check "A other file kept" grep -qx keep "$CD/notes.txt" ;;
    B) check "B default ~/.codex not created" test ! -e "$H/.codex" ;;
    F) check "F CRLF kept byte for byte" cmp -s "$ORIG" "$CD/AGENTS.md"
       check "F line 1 still ends in CR" bash -c 'head -n 1 "$1" | od -c | grep -q "\\\\r"' _ "$CD/AGENTS.md" ;;
    G) check "G AGENTS.md still a symlink" test -L "$CD/AGENTS.md"
       check "G symlink target unchanged" test "$(readlink "$CD/AGENTS.md")" = "$T/elsewhere/real agents.md"
       check "G target content restored" cmp -s "$ORIG" "$T/elsewhere/real agents.md" ;;
    I) check "I other skill with spaces kept" grep -qx mine "$H/.agents/skills/my own skill/SKILL.md"
       check "I default ~/.codex not created" test ! -e "$H/.codex" ;;
  esac
}

[ -f "$REPO/uninstall.sh" ] || { echo "FAIL  uninstall.sh not found in $REPO"; exit 1; }
for c in A B C D E F G H I; do run_case "$c"; done
echo
echo "PASS: $PASSES  FAIL: $FAILS"
if [ "$FAILS" -eq 0 ]; then echo "ALL PASS"; exit 0; else echo "FAILED"; exit 1; fi
