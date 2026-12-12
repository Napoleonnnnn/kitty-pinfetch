# kitty-pinfetch shell setup for zsh (made by the installer)
pinfetch_bin="@PINFETCH@"

# fv = "full view": hide or show the panel. Not added if you already have an fv.
if ! (( $+functions[fv] || $+aliases[fv] || $+commands[fv] )); then
  fv() { "$pinfetch_bin" toggle "$@"; }
fi

# Open the panel in new kitty tabs (needs remote control).
if [[ -o interactive && -n "$KITTY_WINDOW_ID" && -n "$KITTY_LISTEN_ON" ]]; then
  ( "$pinfetch_bin" attach >/dev/null 2>&1 & )
fi
