#!/usr/bin/env bash
# kitty-pinfetch installer
#   ./install.sh                         ask questions
#   ./install.sh --remote-control=yes    turn remote control on without asking
#   ./install.sh --remote-control=no     keep remote control off
#   ./install.sh --shell=zsh,bash        choose shells (default: auto)
#   ./install.sh --no-setup              skip the setup questions
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is needed. Install it with your package manager, then run this again."
  exit 1
fi
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))'; then
  echo "Python 3.8 or newer is needed."
  exit 1
fi

cd "$here"
exec python3 -m pinfetch install "$@"
