#!/usr/bin/env bash
# Set up a Mac from ~/dotfiles. Safe to run again: every step skips what is already done.
#   bash ~/dotfiles/setup/bootstrap.sh
set -euo pipefail

DOT="$(cd "$(dirname "$0")/.." && pwd)"
SETUP="$DOT/setup"
step() { printf '\n==> %s\n' "$*"; }

# Read a manifest: drop comments and blank lines.
manifest() { sed -e 's/#.*//' -e 's/[[:space:]]*$//' "$1" | grep -v '^$' || true; }

step "Homebrew"
if ! command -v brew >/dev/null 2>&1; then
  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
  eval "$(/opt/homebrew/bin/brew shellenv)"
fi
# The hiddenbar cask will not replace a Hidden Bar.app it did not install (e.g. the App Store copy).
if [ -d "/Applications/Hidden Bar.app" ] && ! brew list --cask hiddenbar >/dev/null 2>&1; then
  echo "  ! /Applications/Hidden Bar.app is not from Homebrew. Quit and trash it, then run again to get the hiddenbar cask."
fi
brew bundle --no-upgrade --file="$SETUP/Brewfile" || echo "  some brew installs failed; run 'brew bundle check --file=$SETUP/Brewfile --verbose'"

step "oh-my-zsh + custom plugins"
if [ ! -d "$HOME/.oh-my-zsh" ]; then
  RUNZSH=no CHSH=no KEEP_ZSHRC=yes \
    sh -c "$(curl -fsSL https://raw.githubusercontent.com/ohmyzsh/ohmyzsh/master/tools/install.sh)"
fi
ZSH_CUSTOM="${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}"
clone() { [ -d "$2" ] || git clone --depth 1 "$1" "$2"; }
clone https://github.com/zsh-users/zsh-autosuggestions "$ZSH_CUSTOM/plugins/zsh-autosuggestions"
clone https://github.com/zdharma-continuum/fast-syntax-highlighting "$ZSH_CUSTOM/plugins/fast-syntax-highlighting"

step "Stow packages"
# Create the real parent folders first. Otherwise stow would make ~/.config or ~/.claude
# itself a symlink into this repo, and every app would write its files into git.
mkdir -p "$HOME/.config" "$HOME/.claude/skills" "$HOME/.claude/hooks"
cd "$DOT"
for pkg in */; do
  pkg="${pkg%/}"
  case "$pkg" in setup|docs) continue ;; esac  # not stow packages
  if stow -n "$pkg" 2>/dev/null; then
    stow -v "$pkg"
  else
    echo "  ! $pkg has conflicts, skipped. See README 'Conflicts'. Details:"
    stow -n -v "$pkg" 2>&1 | sed 's/^/    /' | tail -5
  fi
done

step "Global skills (setup/skills.txt)"
manifest "$SETUP/skills.txt" | while read -r src names; do
  set -f  # keep "*" literal for the skills CLI instead of expanding it to filenames
  args=(-g -a claude-code -y)
  [ -n "$names" ] && args+=(-s $names)
  echo "  skills add $src ${names:-}"
  npx -y skills add "$src" "${args[@]}" -q </dev/null || echo "  ! failed: $src"
done

step "Local fixes to third-party skills"
bash "$SETUP/ffmpeg-static.sh" || true
python3 "$SETUP/skill-patches.py" || true

step "Claude Code plugins (setup/claude-plugins.txt)"
if command -v claude >/dev/null 2>&1; then
  manifest "$SETUP/claude-plugins.txt" | while read -r a b; do
    if [ "$a" = marketplace ]; then
      claude plugin marketplace add "$b" </dev/null || true
    else
      claude plugin install "$a" </dev/null || echo "  ! failed: $a"
    fi
  done
else
  echo "  claude not found. Install Claude Code, then run this script again."
fi

step "Claude Code hooks (from the claude package)"
python3 "$SETUP/claude-hooks.py"

step "Done. Check for drift with: bash $SETUP/doctor.sh"
