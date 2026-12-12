#!/usr/bin/env bash
# kitty-pinfetch uninstaller. Same as: pinfetch uninstall
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here"
exec python3 -m pinfetch uninstall "$@"
