# Uncomment this and the last line for profiling omz startup time
# zmodload zsh/zprof

# If you come from bash you might have to change your $PATH.
export PATH=$HOME/bin:/usr/local/bin:$PATH

# Path to your oh-my-zsh installation.
export ZSH="$HOME/.oh-my-zsh"

# Set name of the theme to load. If set to "random", it will
# load a random theme each time oh-my-zsh is loaded, in which case,
# to know which specific one was loaded, run: echo $RANDOM_THEME
# See https://github.com/ohmyzsh/ohmyzsh/wiki/Themes
ZSH_THEME="amuse"

# Uncomment the following line to use hyphen-insensitive completion.
# HYPHEN_INSENSITIVE="true"

# Disable automatic update check (was commented out, now enabled)
# Run `omz update` manually when you want to update.
zstyle ':omz:update' mode disabled

# Uncomment the following line if pasting URLs and other text is messed up.
# DISABLE_MAGIC_FUNCTIONS="true"

# Uncomment the following line to disable colors in ls.
# DISABLE_LS_COLORS="true"

# Uncomment the following line to disable auto-setting terminal title.
# DISABLE_AUTO_TITLE="true"

# Uncomment the following line to enable command auto-correction.
# ENABLE_CORRECTION="true"

# Uncomment the following line if you want to disable marking untracked files
# under VCS as dirty. This makes repository status check for large repositories
# much, much faster.
# DISABLE_UNTRACKED_FILES_DIRTY="true"

# Replaced zsh-syntax-highlighting with fast-syntax-highlighting
plugins=(git aliases zsh-autosuggestions fast-syntax-highlighting)

source $ZSH/oh-my-zsh.sh

# User configuration

# Preferred editor for local and remote sessions
# if [[ -n $SSH_CONNECTION ]]; then
#   export EDITOR='vim'
# else
#   export EDITOR='mvim'
# fi

# Open buffer line in editor
autoload -Uz edit-command-line
zle -N edit-command-line
bindkey '^x^e' edit-command-line

# Example aliases
alias vim=nvim
alias ll="ls -Alh"
alias ls='lsd --group-dirs first'
alias zshconf="nvim ~/.zshrc"
alias nvimconf="nvim ~/.config/nvim"
alias tmuxconf="nvim ~/.config/tmux"
alias rzsh="source ~/.zshrc"
alias rtmux="tmux source ~/.config/tmux/tmux.conf"
alias cls="clear"
alias tm="tmux"
alias tma="tmux attach"
alias nrd="npm run dev"
alias nrb="npm run build"
alias lg="lazygit"

# Set default $EDITOR as nvim
export EDITOR="nvim"

# Make macOS tools (lazygit, etc.) read ~/.config instead of ~/Library/Application Support
export XDG_CONFIG_HOME="$HOME/.config"

# Lazy load pyenv: defer the slow init until pyenv is actually called
export PYENV_ROOT="$HOME/.pyenv"
export PATH="$PYENV_ROOT/bin:$PATH"

pyenv() {
    unset -f pyenv
    eval "$(command pyenv init --path)"
    eval "$(command pyenv init - --no-rehash)"
    pyenv "$@"
}

# pnpm
export PNPM_HOME="$HOME/Library/pnpm"
case ":$PATH:" in
  *":$PNPM_HOME:"*) ;;
  *) export PATH="$PNPM_HOME:$PATH" ;;
esac
# pnpm end

# set terminal to 256 colors before changing to tmux
if [[ "$TERM" = xterm ]]; then
    TERM=xterm-256color
fi

# ngrok autocomplete
if command -v ngrok &>/dev/null; then
  eval "$(ngrok completion)"
fi

# enable zoxide https://github.com/ajeetdsouza/zoxide
eval "$(zoxide init zsh)"

# enable fnm for node version management https://github.com/Schniz/fnm
eval "$(fnm env --use-on-cd --shell zsh)"

# Mole shell completion
if output="$(mole completion zsh 2>/dev/null)"; then eval "$output"; fi

# uncomment this to run omz profiling
# zprof

# opencode
export PATH="$HOME/.opencode/bin:$PATH"

# ~/.local/bin (pipx, claude, etc.)
export PATH="$HOME/.local/bin:$PATH"

# Blood CLI shims (bdu, bjq with automatic upstream fallback)
export PATH="$HOME/.blood/shims:$PATH"

# Java 21 for Firebase emulators (knock-knock)
export PATH="/opt/homebrew/opt/openjdk@21/bin:$PATH"

# No Google Chrome here: point tools that look for it (motionmaxxing) at Playwright's newest Chromium
if [[ -z "$CHROME_PATH" && ! -d "/Applications/Google Chrome.app" ]]; then
  () { [[ -n "$1" ]] && export CHROME_PATH="$1"; } ~/Library/Caches/ms-playwright/chromium-<->/chrome-mac*/*.app/Contents/MacOS/*(N.nOn[1])
fi
