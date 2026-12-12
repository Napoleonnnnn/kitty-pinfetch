"""The `pinfetch` command."""

import argparse
import os
import shutil
import signal
import sys
from pathlib import Path

from pinfetch import __version__, config, image, kitty, layout, panel, paths, setup_files, sysinfo

REMOTE_TEXT = """\
Remote control
  Lets pinfetch open, size and close the panel inside kitty.
  It is turned on in "socket-only" mode: only programs of your own
  user account can use it, not the text that programs print.

  With remote control:
    - the panel is always the right height
    - fv can hide AND show the panel again
    - the panel also opens in new tabs
  Without it:
    - the panel opens only when kitty starts
    - fv can hide the panel, but not show it again
"""


# --- small helpers -----------------------------------------------------------

def say(text=""):
    print(text)


def ask(question, default=""):
    if not sys.stdin.isatty():
        return default
    hint = f" [{default}]" if default else ""
    try:
        answer = input(f"{question}{hint}: ").strip()
    except EOFError:
        return default
    return answer or default


def ask_yes(question, default=True):
    answer = ask(question + (" (Y/n)" if default else " (y/N)"), "")
    if not answer:
        return default
    return answer.lower().startswith("y")


def need_install():
    if not paths.LAUNCHER.exists():
        say("pinfetch is not installed yet. Run ./install.sh from the project folder first.")
        return True
    return False


# --- commands ---------------------------------------------------------------

def cmd_image(args):
    if args.path.lower() == "none":
        config.save({"image": ""})
        say("Image turned off.")
        return 0
    try:
        path, message = image.add(args.path)
    except (FileNotFoundError, ValueError) as exc:
        say(f"Could not use this image: {exc}")
        return 1
    config.save({"image": str(path)})
    say(message)
    say(f"Image set to {path}")
    return 0


def cmd_preset(args):
    if not args.name or args.name == "list":
        say("Presets:")
        for name, preset in layout.PRESETS.items():
            say(f"  {name:<8} {preset['about']}")
        say()
        say(f"Now using: {config.load()['content']}")
        return 0
    if args.name not in layout.PRESETS:
        say(f"No preset named '{args.name}'. Run 'pinfetch preset list' to see them.")
        return 1
    config.save({"content": f"preset:{args.name}"})
    say(f"Content set to preset:{args.name}")
    return 0


def cmd_content(args):
    spec = args.spec.strip()
    kind = spec.partition(":")[0]
    if kind not in ("preset", "fastfetch", "cmd"):
        say("Content must start with preset:, fastfetch: or cmd:")
        say('Examples:  preset:compact   fastfetch:~/my.jsonc   "cmd:cal"')
        return 1
    config.save({"content": spec})
    say(f"Content set to {spec}")
    return 0


def cmd_note(args):
    updates = {"note_text": args.text}
    if args.title:
        updates["note_title"] = args.title
    config.save(updates)
    say("Note saved.")
    return 0


def cmd_preview(_args):
    return panel.preview()


def cmd_panel(_args):
    return panel.run()


def _launch_header(me):
    kitty.rc("goto-layout", "--match", f"window_id:{me}", "splits")
    result = kitty.rc("launch", "--next-to", f"id:{me}", "--location", "hsplit", "--bias", "25",
                      "--keep-focus", "--var", kitty.HEADER_VAR, "--title", "pinfetch",
                      str(paths.LAUNCHER), "panel")
    if not result or result.returncode != 0:
        return None
    try:
        hid = int(result.stdout.strip())
    except ValueError:
        return None
    # The new panel opens below. Moving this (active) window to the bottom puts the panel on top.
    kitty.rc("action", "--match", f"id:{me}", "layout_action", "move_to_screen_edge", "bottom")
    return hid


def cmd_attach(args):
    """Open the panel above this window (used by the shell setup)."""
    if not kitty.socket_available() or need_install():
        return 1
    if not args.force and not config.is_yes(config.load().get("auto_start", "yes")):
        return 0
    me = kitty.window_id()
    tab = kitty.tab_of(kitty.ls(), me)
    if not tab or kitty.header_in(tab):
        return 0
    if not args.force and len(tab.get("windows", [])) > 1:
        return 0      # the user already split this tab, leave it alone
    return 0 if _launch_header(me) else 1


def cmd_toggle(_args):
    me = kitty.window_id()
    if me is None:
        say("This only works inside kitty.")
        return 1

    if kitty.socket_available():
        tab = kitty.tab_of(kitty.ls(), me)
        header = kitty.header_in(tab) if tab else None
        if header:
            kitty.rc("close-window", "--match", f"id:{header['id']}")
            return 0
        if need_install():
            return 1
        return 0 if _launch_header(me) else 1

    pid_file = paths.runtime_dir() / f"header-for-{me}"
    try:
        pid = int(pid_file.read_text().strip())
        os.kill(pid, signal.SIGTERM)
        pid_file.unlink()
        return 0
    except (OSError, ValueError):
        say("There is no panel to hide in this window.")
        say("To show it again, open a new kitty window.")
        say("Tip: with remote control on (pinfetch remote on), fv can also show it again.")
        return 1


def cmd_remote(args):
    if args.state not in ("on", "off"):
        say(f"Remote control is {'on' if setup_files.remote_is_on() else 'off'}.")
        say("Change it with: pinfetch remote on   or   pinfetch remote off")
        return 0
    setup_files.write_kitty(args.state == "on")
    say(f"Remote control turned {args.state}. Close kitty and open it again to use it.")
    return 0


def cmd_doctor(_args):
    problems = 0

    def check(ok, good, bad):
        nonlocal problems
        say(("  [ok] " + good) if ok else ("  [!!] " + bad))
        problems += 0 if ok else 1

    say(f"kitty-pinfetch {__version__}")
    check(shutil.which("kitty"), "kitty is installed", "kitty is not installed")
    check(image.kitten_cmd(), "kitten (part of kitty) found", "kitten not found, images will not show")
    check(sysinfo.fastfetch_path(), "fastfetch is installed",
          "fastfetch is not installed, presets will show n/a (install it from your package manager)")
    check(sys.version_info >= (3, 8), f"Python {sys.version.split()[0]}", "Python 3.8 or newer is needed")
    check(paths.LAUNCHER.exists(), f"pinfetch command at {paths.LAUNCHER}", "pinfetch is not installed (run ./install.sh)")
    on_path = str(paths.BIN_DIR) in os.environ.get("PATH", "").split(os.pathsep)
    check(on_path, f"{paths.BIN_DIR} is in PATH",
          f"{paths.BIN_DIR} is not in PATH, so 'pinfetch' may not be found (fv still works)")
    check(setup_files.has_block(paths.KITTY_CONF), "kitty.conf is set up", "kitty.conf has no pinfetch lines")
    shells = [s for s, f in paths.RC_FILES.items() if setup_files.has_block(f)]
    check(shells, "shell setup in: " + ", ".join(shells), "no shell rc file is set up")

    cfg = config.load()
    img = cfg.get("image", "")
    check(not img or Path(os.path.expanduser(img)).is_file(),
          f"image: {img or 'none'}", f"image file not found: {img}")
    remote = setup_files.remote_is_on()
    say(f"  [--] remote control in kitty.conf: {'on' if remote else 'off'}")
    if remote and os.environ.get("KITTY_WINDOW_ID") and not kitty.socket_available():
        say("       This kitty window was opened before it was turned on. Restart kitty.")
    for line in setup_files.conflicts_in_kitty_conf():
        say(f"  [!!] kitty.conf also has '{line}' outside the pinfetch lines. It may change how pinfetch works.")
        problems += 1
    say()
    say("Everything looks fine." if not problems else f"{problems} thing(s) to look at.")
    return 0 if not problems else 1


def cmd_setup(_args):
    say("kitty-pinfetch setup")
    say("Press Enter to keep the value in [brackets].")
    say()
    cfg = config.load()

    sample = paths.SAMPLE_IMAGE
    default_img = cfg.get("image") or (str(sample) if sample.exists() else "none")
    while True:
        answer = ask("1. Image (path to a GIF/PNG/JPG, or 'none')", default_img)
        if answer.lower() == "none":
            config.save({"image": ""})
            break
        try:
            path, message = image.add(answer)
            config.save({"image": str(path)})
            say("   " + message)
            break
        except (FileNotFoundError, ValueError) as exc:
            say(f"   {exc} Try again.")

    say()
    say("2. What to show next to the image:")
    names = list(layout.PRESETS)
    for i, name in enumerate(names, 1):
        say(f"   {i}) {name:<8} {layout.PRESETS[name]['about']}")
    say(f"   {len(names) + 1}) my own fastfetch config")
    say(f"   {len(names) + 2}) the output of a command")
    current = cfg.get("content", "preset:compact")
    default_pick = str(names.index(current[7:]) + 1) if current[7:] in names else "1"
    pick = ask("   Pick a number", default_pick)
    if pick.isdigit() and 1 <= int(pick) <= len(names):
        config.save({"content": f"preset:{names[int(pick) - 1]}"})
    elif pick == str(len(names) + 1):
        config.save({"content": "fastfetch:" + ask("   Path to your fastfetch config", "~/.config/fastfetch/config.jsonc")})
    elif pick == str(len(names) + 2):
        config.save({"content": "cmd:" + ask("   Command", "cal")})

    content = config.load()["content"]
    preset = layout.PRESETS.get(content[7:]) if content.startswith("preset:") else None
    if preset and preset["note"]:
        say()
        title = ask("3. Note box title", cfg.get("note_title", "Note"))
        text = ask("   Note text (empty hides the box)", cfg.get("note_text", ""))
        config.save({"note_title": title, "note_text": text})

    say()
    say(f"Saved to {paths.CONFIG_FILE}")
    if os.environ.get("KITTY_WINDOW_ID") and sys.stdout.isatty():
        say("Preview:")
        say()
        panel.preview()
    return 0


def cmd_install(args):
    say(f"Installing kitty-pinfetch {__version__}")
    if not shutil.which("kitty"):
        say("  kitty was not found. Install kitty first: https://sw.kovidgoyal.net/kitty/")
        return 1
    if not sysinfo.fastfetch_path():
        say("  Note: fastfetch was not found. The presets need it. Install it from your package manager.")

    setup_files.copy_program()
    say(f"  Program copied to {paths.DATA_DIR}")
    say(f"  Command added: {paths.LAUNCHER}")

    if not paths.CONFIG_FILE.exists():
        sample = paths.DATA_DIR / "assets" / paths.SAMPLE_IMAGE.name
        config.save({"image": str(sample) if sample.exists() else ""})
        say(f"  Config created: {paths.CONFIG_FILE}")

    shells = args.shell.split(",") if args.shell != "auto" else [
        s for s in ("zsh", "bash") if paths.RC_FILES[s].exists() or os.environ.get("SHELL", "").endswith(s)
    ]
    for shell in shells or ["bash"]:
        setup_files.write_shell(shell)
        say(f"  Shell set up: {paths.RC_FILES[shell]}")

    say()
    if args.remote_control == "ask":
        say(REMOTE_TEXT)
        remote = ask_yes("Turn on remote control?", True)
    else:
        remote = args.remote_control == "yes"
    setup_files.write_kitty(remote)
    say(f"  kitty.conf set up (remote control {'on' if remote else 'off'}): {paths.KITTY_CONF}")
    for line in setup_files.conflicts_in_kitty_conf():
        say(f"  Warning: kitty.conf also has '{line}'.")
        say("           It can change how pinfetch works. If the panel looks wrong, remove that line.")
    say("  Backups of changed files end with .pinfetch-backup")

    if not args.no_setup and sys.stdin.isatty():
        say()
        cmd_setup(args)

    say()
    say("Done. Close kitty and open it again to see the panel.")
    say("Type fv to hide or show it. Run 'pinfetch help' for more.")
    return 0


def cmd_uninstall(args):
    if not args.yes and not ask_yes("Remove kitty-pinfetch?", False):
        say("Nothing changed.")
        return 0
    if setup_files.remove_block(paths.KITTY_CONF):
        say(f"  Removed pinfetch lines from {paths.KITTY_CONF}")
    for shell, rc_file in paths.RC_FILES.items():
        if setup_files.remove_block(rc_file):
            say(f"  Removed pinfetch lines from {rc_file}")
    setup_files.remove_program()
    say("  Removed the program files")

    keep = args.keep_config or (not args.yes and ask_yes(f"Keep your config and images ({paths.CONFIG_DIR})?", True))
    if not keep and paths.CONFIG_DIR.exists():
        shutil.rmtree(paths.CONFIG_DIR)
        say(f"  Removed {paths.CONFIG_DIR}")
    say()
    say("kitty-pinfetch is removed. Close kitty and open it again.")
    say("Your old files were also saved as *.pinfetch-backup, in case you need them.")
    return 0


def cmd_version(_args):
    say(f"kitty-pinfetch {__version__}")
    return 0


# --- argument parsing --------------------------------------------------------

HELP = """\
pinfetch - a pinned panel with an image and system info at the top of kitty

Everyday commands:
  fv                       hide or show the panel (same as: pinfetch toggle)
  pinfetch setup           answer a few questions to set everything up
  pinfetch image PATH      use another GIF/PNG/JPG ('none' for no image)
  pinfetch preset NAME     use a built-in layout (run 'pinfetch preset' to list them)
  pinfetch content SPEC    show your own fastfetch config or a command
                           (e.g. fastfetch:~/my.jsonc  or  "cmd:cal")
  pinfetch note TEXT       change the note text (add --title T for the title)
  pinfetch preview         print the panel once, here

Other:
  pinfetch remote on|off   turn kitty remote control on or off
  pinfetch doctor          check that everything is in place
  pinfetch uninstall       remove pinfetch
  pinfetch version
"""


def build_parser():
    parser = argparse.ArgumentParser(prog="pinfetch", add_help=False)
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("help")
    sub.add_parser("setup")
    p = sub.add_parser("image"); p.add_argument("path")
    p = sub.add_parser("preset"); p.add_argument("name", nargs="?")
    p = sub.add_parser("content"); p.add_argument("spec")
    p = sub.add_parser("note"); p.add_argument("text"); p.add_argument("--title")
    sub.add_parser("preview")
    sub.add_parser("toggle")
    p = sub.add_parser("remote"); p.add_argument("state", nargs="?")
    sub.add_parser("doctor")
    sub.add_parser("version")
    sub.add_parser("panel")
    p = sub.add_parser("attach"); p.add_argument("--force", action="store_true")
    p = sub.add_parser("install")
    p.add_argument("--remote-control", choices=["ask", "yes", "no"], default="ask")
    p.add_argument("--shell", default="auto", help="zsh, bash, zsh,bash or auto")
    p.add_argument("--no-setup", action="store_true")
    p = sub.add_parser("uninstall")
    p.add_argument("--yes", action="store_true")
    p.add_argument("--keep-config", action="store_true")
    return parser


COMMANDS = {
    "setup": cmd_setup, "image": cmd_image, "preset": cmd_preset, "content": cmd_content,
    "note": cmd_note, "preview": cmd_preview, "toggle": cmd_toggle, "remote": cmd_remote,
    "doctor": cmd_doctor, "version": cmd_version, "panel": cmd_panel, "attach": cmd_attach,
    "install": cmd_install, "uninstall": cmd_uninstall,
}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("help", "-h", "--help"):
        say(HELP)
        return 0
    if argv[0] in ("-v", "--version"):
        argv = ["version"]
    try:
        args = build_parser().parse_args(argv)
    except SystemExit:
        say("Run 'pinfetch help' to see the commands.")
        return 2
    try:
        return COMMANDS[args.command](args) or 0
    except KeyboardInterrupt:
        say()
        return 130
