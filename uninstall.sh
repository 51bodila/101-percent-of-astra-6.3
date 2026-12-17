#!/usr/bin/env bash
# Removes what install.sh put in place: the Astra skills, the Codex profile and
# the AGENTS.md rules block. Nothing of yours is lost:
#  - a skill you edited is moved to ~/.agents/skills-backup/, not deleted
#  - a profile you edited is renamed to a .bak file
#  - AGENTS.md is backed up first; only our marked block is removed
# Your config.toml, your other skills and all backups are never touched.
# Safe to run twice: the second run changes nothing.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
skills_dir="${HOME}/.agents/skills"
codex_home="${CODEX_HOME:-${HOME}/.codex}"
stamp="$(date +%Y%m%d-%H%M%S)-$$"
begin="<!-- BEGIN 101-percent-of-astra-6.3 -->"
end="<!-- END 101-percent-of-astra-6.3 -->"
acted=0

echo "Skills -> $skills_dir"
for dir in "$here"/skills/*/; do
  [ -d "$dir" ] || continue
  name="$(basename "$dir")"
  dest="$skills_dir/$name"
  if [ ! -e "$dest" ] && [ ! -L "$dest" ]; then
    continue
  fi
  acted=1
  if [ ! -L "$dest" ] && [ -d "$dest" ] && diff -rq "$dir" "$dest" >/dev/null 2>&1; then
    rm -rf "$dest"
    echo "  - removed $name"
  else
    bk="${HOME}/.agents/skills-backup/$stamp"
    mkdir -p "$bk"
    mv "$dest" "$bk/$name"
    echo "  - $name is not the same as this repo's copy (you or an older version changed it), so it was moved to $bk/$name"
  fi
done

profile="$codex_home/astra.config.toml"
echo "Profile -> $profile"
if [ -e "$profile" ] || [ -L "$profile" ]; then
  acted=1
  if cmp -s "$here/config/astra.config.toml" "$profile"; then
    rm -f "$profile"
    echo "  - removed astra.config.toml"
  else
    mv "$profile" "$profile.bak-101-percent-of-astra-6.3-$stamp"
    echo "  - astra.config.toml is not the same as this repo's copy (you or an older version changed it), so it was renamed to $profile.bak-101-percent-of-astra-6.3-$stamp"
  fi
fi

agents="$codex_home/AGENTS.md"
echo "AGENTS.md rules -> $agents"
if [ -f "$agents" ]; then
  tmp="$(mktemp)"
  trap 'rm -f "$tmp"' EXIT
  # Drop each complete marked block plus the one blank line the installer put before it.
  # Everything else passes through byte for byte (CRLF stays CRLF). A BEGIN without an
  # END is left alone. A file that does not end in a newline keeps that.
  nonl=0
  if [ -s "$agents" ] && [ -n "$(tail -c 1 "$agents" | tr -d '\n')" ]; then nonl=1; fi
  # BINMODE=3 makes gawk in Git Bash on Windows keep CRLF; other awks ignore it.
  awk -v BINMODE=3 -v b="$begin" -v e="$end" -v nonl="$nonl" '
    function keep(s) { if (havepend) printf "%s\n", pend; pend = s; havepend = 1 }
    { l = $0; sub(/\r$/, "", l); lastkept = 1 }
    inblock {
      if (l == e) { inblock = 0; hn = 0; savedblank = 0; lastkept = 0 }
      else { hold[++hn] = $0; lastkept = 0 }
      next
    }
    l == b {
      inblock = 1; hn = 0; hold[++hn] = $0; lastkept = 0
      if (havepend && (pend == "" || pend == "\r")) { savedblank = 1; havepend = 0 }
      next
    }
    { keep($0) }
    END {
      if (inblock) {
        if (savedblank) keep("")
        for (i = 1; i <= hn; i++) keep(hold[i])
        lastkept = 1
      }
      if (havepend) { printf "%s", pend; if (!(nonl && lastkept)) printf "\n" }
    }' "$agents" > "$tmp"
  if cmp -s "$tmp" "$agents"; then
    : # no block: do nothing
  else
    acted=1
    cp "$agents" "$agents.bak-101-percent-of-astra-6.3-$stamp"
    echo "  backed up your AGENTS.md -> $agents.bak-101-percent-of-astra-6.3-$stamp"
    if [ ! -s "$tmp" ] && [ ! -L "$agents" ]; then
      # The file held only our block, so it did not exist before the install.
      rm -f "$agents"
      echo "  - removed AGENTS.md (it held only the rules block)"
    else
      # Write through, so a symlinked AGENTS.md stays a symlink.
      cat "$tmp" > "$agents"
      echo "  - removed the rules block (your own lines were kept)"
    fi
  fi
fi

echo
if [ "$acted" = 0 ]; then
  echo "Nothing is installed, so there was nothing to remove."
fi
echo "Done. Your own files were kept."
