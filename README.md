# dotfiles

My Mac setup: configs managed with [GNU Stow](https://www.gnu.org/software/stow/manual/stow.html), plus lists of everything I install globally (brew, agent skills, Claude Code plugins) so a new machine is one command.

## New machine

```sh
git clone git@github.com:souvikmishra/dotfiles.git ~/dotfiles
bash ~/dotfiles/setup/bootstrap.sh   # brew, oh-my-zsh, stow, skills, Claude plugins
bash ~/dotfiles/setup/doctor.sh      # should say "No drift"
```

`bootstrap.sh` is safe to run again any time. `doctor.sh` only reads: it tells you what is installed but not recorded here, and the other way round.

## How Stow works (the part I always forget)

**The one rule:** inside each package folder, the folders copy the path under `$HOME` exactly.
You run `stow <package>` **from `~/dotfiles`**, and stow links each file into the same place under `~`.

```
~/dotfiles/            <- run stow from here
  tmux/                <- package name (only a label, not part of the path)
    .config/tmux/      <- copies ~/.config/tmux
      tmux.conf        -> ~/.config/tmux/tmux.conf
  zsh/
    .zshrc             -> ~/.zshrc
  claude/
    .claude/skills/pr-shepherd/   -> ~/.claude/skills/pr-shepherd
```

Why it works: by default stow's target is the **parent of the folder you're in**. `~/dotfiles` is
in `~`, so the target is `~`. If you run it from somewhere else, add `-d ~/dotfiles -t ~`.

| What | Command (from `~/dotfiles`) |
|---|---|
| Preview, change nothing | `stow -n -v tmux` |
| Link a package | `stow tmux` |
| Re-link after adding files to a package | `stow -R tmux` |
| Remove a package's links | `stow -D tmux` |

The argument is the **package name**, never a path: `stow tmux`, not `stow tmux/.config/tmux`.

### Add a new config to the repo

Example: put `~/.config/ghostty` under Stow.

```sh
cd ~/dotfiles
mkdir -p ghostty/.config                 # package "ghostty", then the path under ~
mv ~/.config/ghostty ghostty/.config/    # move the real folder into the repo
stow -n -v ghostty                       # preview: LINK .config/ghostty => ...
stow ghostty                             # ~/.config/ghostty is now a symlink
```

For a file that lives directly in `~` (like `.zshrc`): `mkdir zsh && mv ~/.zshrc zsh/ && stow zsh`.

### Conflicts

`existing target is neither a link nor a directory` (or `... not owned by stow`) means a real file is
already where stow wants to put a link. Pick one:
- The repo copy is right: move the live file away (`mv ~/.zshrc ~/.zshrc.bak`), then `stow zsh`.
- The live file is right: `stow --adopt zsh` moves the live file **into the repo, overwriting the repo copy**, then links it. Check `git diff` afterwards and commit or revert.

### Folder links vs file links ("tree folding")

If a folder doesn't exist under `~` yet, stow links the **whole folder** (that's why `~/.config/nvim` is one symlink).
If it already exists, stow goes inside and links each item instead (that's why `~/.claude/skills` is a real
folder with one symlink per skill, next to skills installed by other tools).

So **create the real parent folder first** for folders that apps also write to. Otherwise stow makes
the whole folder a symlink and the app writes its files into this repo. `bootstrap.sh` already runs
`mkdir -p ~/.config ~/.claude/skills` before stowing.

## What's in here

| Package | Links to |
|---|---|
| `nvim`, `tmux`, `lazygit`, `skhd`, `yabai` | `~/.config/<name>` |
| `zsh` | `~/.zshrc` |
| `claude` | global Claude rules (`~/.claude/CLAUDE.md`), hooks (`~/.claude/hooks/`), my own skills (`~/.claude/skills/<name>`) |
| `setup/` | **not a package, never stow it.** Install lists and scripts. |
| `docs/` | **not a package.** [Skills cheat sheet](docs/skills.md) and the full playbook (`docs/skills-playbook.html`, open locally). |

Machine-only or private settings (work env vars, secrets, account routing) go in `~/.zshenv`, which is
not in this repo.

## Installed something globally? Record it

| You ran | Then |
|---|---|
| `brew install x` / `brew install --cask x` | `brew bundle dump --file=~/dotfiles/setup/Brewfile --force --tap --formula --cask` |
| `npx skills add owner/repo -g ...` | add a line to `setup/skills.txt`: `owner/repo [skill names or *]` |
| `claude plugin install name@marketplace` | add the id to `setup/claude-plugins.txt` |
| Wrote your own skill | put it in `claude/.claude/skills/<name>/`, then `stow -R claude` |
| Any new skill | add a row to "Pick skills by situation" in `claude/.claude/CLAUDE.md`, `docs/skills.md` and the playbook |
| A new Claude hook | put the script in `claude/.claude/hooks/`, add it to `HOOKS` in `setup/claude-hooks.py`, run that script |
| A work-only skill you don't want public | add its name to `~/.config/dotfiles/local-skills.txt` (not in the repo) |

Then run `bash setup/doctor.sh` and commit.
