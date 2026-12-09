-- Options are automatically loaded before lazy.nvim startup
-- Default options that are always set: https://github.com/LazyVim/LazyVim/blob/main/lua/lazyvim/config/options.lua
-- Add any additional options here

-- Only log LSP errors: on default (WARN) a noisy server grew lsp.log to 4.4 GB (cleared 2026-12-09)
vim.lsp.log.set_level(vim.log.levels.ERROR)
