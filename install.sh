#!/usr/bin/env bash
# Installs the GPT-6.3 Astra skills, the Codex profile and the AGENTS.md rules.
# Safe to run twice. Nothing of yours is overwritten: files are backed up first,
# and the AGENTS.md rules go in one marked block that is replaced on re-run.
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
skills_dir="${HOME}/.agents/skills"
codex_home="${CODEX_HOME:-${HOME}/.codex}"
stamp="$(date +%Y%m%d-%H%M%S)"
begin="<!-- BEGIN gpt-6.3-astra-skills -->"
end="<!-- END gpt-6.3-astra-skills -->"

mkdir -p "$skills_dir" "$codex_home"

echo "Skills -> $skills_dir"
for dir in "$here"/skills/*/; do
  name="$(basename "$dir")"
  if [ -e "$skills_dir/$name" ]; then
    # Backups go outside the skills dir, so Codex never loads two skills with one name.
    bk="${HOME}/.agents/skills-backup/$stamp"
    mkdir -p "$bk"
    mv "$skills_dir/$name" "$bk/$name"
    echo "  backed up old $name -> $bk/$name"
  fi
  cp -R "$dir" "$skills_dir/$name"
  echo "  + $name"
done

profile="$codex_home/astra.config.toml"
echo "Profile -> $profile"
if [ -e "$profile" ]; then
  cp "$profile" "$profile.bak-gpt-6.3-astra-skills-$stamp"
  echo "  backed up old profile -> $profile.bak-gpt-6.3-astra-skills-$stamp"
fi
cp "$here/config/astra.config.toml" "$profile"

agents="$codex_home/AGENTS.md"
echo "AGENTS.md rules -> $agents"
tmp="$(mktemp)"
if [ -e "$agents" ]; then
  cp "$agents" "$agents.bak-gpt-6.3-astra-skills-$stamp"
  echo "  backed up your AGENTS.md -> $agents.bak-gpt-6.3-astra-skills-$stamp"
  # Drop an old block from a previous run, keep everything else.
  awk -v b="$begin" -v e="$end" '{l=$0; sub(/\r$/,"",l)} l==b{skip=1;next} l==e{skip=0;next} !skip' "$agents" > "$tmp"
  # Trim trailing blank lines, then add one blank line before the block.
  kept="$(cat "$tmp")"
  if [ -n "$(printf '%s' "$kept" | tr -d '[:space:]')" ]; then
    printf '%s\n\n' "$kept" > "$tmp"
  else
    : > "$tmp"
  fi
fi
{ echo "$begin"; cat "$here/AGENTS.md"; echo "$end"; } >> "$tmp"
mv "$tmp" "$agents"
echo "  rules block written (your own lines are kept)"

echo
echo "Done. Start Codex with:  codex -p astra"
echo "First step:  \$astra-tune-instructions"
