#!/usr/bin/env bash
# Is anything installed on this Mac that ~/dotfiles doesn't know about (or the other way round)?
#   bash ~/dotfiles/setup/doctor.sh
# Read-only. Exit code 1 if it finds drift.
#
# Skills you keep on purpose only on this machine (work or private ones) go in
# ~/.config/dotfiles/local-skills.txt, one name per line. That file is not in the repo.
set -uo pipefail

DOT="$(cd "$(dirname "$0")/.." && pwd)"
SETUP="$DOT/setup"
LOCAL_SKILLS="$HOME/.config/dotfiles/local-skills.txt"
drift=0
ok()   { printf '  ok    %s\n' "$*"; }
warn() { printf '  DRIFT %s\n' "$*"; drift=1; }
manifest() { sed -e 's/#.*//' -e 's/[[:space:]]*$//' "$1" | grep -v '^$' || true; }

echo "Homebrew (setup/Brewfile)"
# Compare names directly. (brew bundle check can fail on unrelated local brew state.)
# Formulae: what you installed on purpose (brew leaves -r). Casks: everything installed.
names() { grep -E "^$1 \"" "$SETUP/Brewfile" | sed -E 's/^[a-z]+ "([^"]+)".*/\1/' | sed 's#.*/##' | sort -u; }
want_f=$(names brew); want_c=$(names cask)
have_f=$(brew leaves -r 2>/dev/null | sed 's#.*/##' | sort -u)
have_c=$(brew list --cask 2>/dev/null | sort -u)
all_f=$(brew list --formula 2>/dev/null | sort -u)
missing=$( { comm -23 <(echo "$want_f") <(echo "$all_f"); comm -23 <(echo "$want_c") <(echo "$have_c"); } | grep -v '^$' || true)
extra=$( { comm -13 <(echo "$want_f") <(echo "$have_f"); comm -13 <(echo "$want_c") <(echo "$have_c"); } | grep -v '^$' || true)
[ -z "$missing$extra" ] && ok "Brewfile matches what's installed"
[ -n "$missing" ] && warn "in the Brewfile but not installed (run: brew bundle --file=$SETUP/Brewfile): $(echo $missing)"
[ -n "$extra" ] && warn "installed but not in the Brewfile (run: brew bundle dump --file=$SETUP/Brewfile --force --tap --formula --cask): $(echo $extra)"

echo "Stow packages"
cd "$DOT"
for pkg in */; do
  pkg="${pkg%/}"; case "$pkg" in setup|docs) continue ;; esac
  out=$(stow -n -v "$pkg" 2>&1 | grep -vE '^WARNING: in simulation mode' || true)
  if [ -z "$out" ]; then ok "$pkg"; else warn "$pkg is not fully linked:"; echo "$out" | sed 's/^/        /' | head -5; fi
done

echo "Global skills (~/.claude/skills)"
python3 - "$SETUP/skills.txt" "$HOME/.agents/.skill-lock.json" "$LOCAL_SKILLS" "$DOT" <<'PY'
import json, os, re, sys
manifest, lockfile, localfile, dot = sys.argv[1:5]
# source -> the skill names chosen from it, or None for every skill ("*" or no names)
sources = {}
for line in open(manifest):
    line = re.sub(r"#.*", "", line).strip()
    if line:
        src, *names = line.split()
        sources[src.lower()] = None if not names or "*" in names else set(names)
lock = {}
if os.path.exists(lockfile):
    lock = json.load(open(lockfile)).get("skills", {})
local = set()
if os.path.exists(localfile):
    local = {l.strip() for l in open(localfile) if l.strip() and not l.startswith("#")}
managed_elsewhere = {"orchestration"}  # installed and updated by the Orca app
root = os.path.expanduser("~/.claude/skills")
drift = False
for name in sorted(os.listdir(root)):
    p = os.path.join(root, name)
    if name.startswith(".") or name == "synced" or not os.path.isdir(p):
        continue
    if os.path.islink(p) and os.path.realpath(p).startswith(os.path.realpath(dot) + os.sep):
        where = "stowed from dotfiles"
    elif os.path.islink(p) and name in managed_elsewhere:
        where = "managed by another app"
    elif (src := lock.get(name, {}).get("source", "").lower()) in sources and (
        sources[src] is None or name in sources[src]
    ):
        where = "from " + lock[name]["source"]
    elif name in local:
        where = "local only (local-skills.txt)"
    elif src in sources:
        print(f"  DRIFT {name}: installed from {src}, but skills.txt doesn't list it for that source")
        drift = True
        continue
    else:
        print(f"  DRIFT {name}: not in skills.txt, not stowed, not in {localfile}")
        drift = True
        continue
    print(f"  ok    {name} ({where})")
def installed(name, src):
    return lock.get(name, {}).get("source", "").lower() == src and os.path.isdir(os.path.join(root, name))
installed_sources = {v.get("source", "").lower() for v in lock.values()}
for s, names in sorted(sources.items()):
    if names is None:
        missing = [] if s in installed_sources else [s]
    else:
        missing = [f"{s} {n}" for n in sorted(names) if not installed(n, s)]
    for m in missing:
        print(f"  DRIFT {m} is in skills.txt but not installed (run bootstrap.sh)")
        drift = True
sys.exit(1 if drift else 0)
PY
[ $? -eq 0 ] || drift=1

echo "Claude Code plugins (setup/claude-plugins.txt)"
if command -v claude >/dev/null 2>&1; then
  want=$(manifest "$SETUP/claude-plugins.txt" | grep -v '^marketplace ' | sort)
  have=$(claude plugin list --json 2>/dev/null | python3 -c 'import json,sys;[print(p["id"]) for p in json.load(sys.stdin) if p.get("scope")=="user" and not p["id"].endswith("@builtin")]' | sort)
  missing=$(comm -23 <(echo "$want") <(echo "$have") | grep -v '^$' || true)
  extra=$(comm -13 <(echo "$want") <(echo "$have") | grep -v '^$' || true)
  [ -z "$missing$extra" ] && ok "plugins match"
  [ -n "$missing" ] && warn "in the file but not installed: $(echo $missing)"
  [ -n "$extra" ] && warn "installed but not in the file: $(echo $extra)"
else
  warn "claude is not installed"
fi

echo "Claude Code hooks (~/.claude/settings.json)"
if out=$(python3 "$SETUP/claude-hooks.py" --check); then ok "all hooks registered"; else warn "not registered (run: python3 $SETUP/claude-hooks.py): $(echo $out)"; fi

echo
if [ $drift -eq 0 ]; then echo "No drift. Your dotfiles describe this Mac."; else echo "Drift found (see DRIFT lines above)."; fi
exit $drift
