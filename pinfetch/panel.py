"""The panel: draws the image and the content, and keeps them up to date.

`run()` is the program that lives in the top kitty window.
`preview()` prints the same thing once in a normal terminal.
"""

import os
import select
import signal
import sys
import termios
import time
from pathlib import Path

from pinfetch import config, image, kitty, layout, paths

LEFT = 2      # empty columns before the image
GAP = 3       # empty columns between the image and the content
IMAGE_ONLY_ROWS = 12   # image height when there is no text and image_size is auto


def _image_path(cfg):
    value = cfg.get("image", "").strip()
    if not value or value.lower() == "none":
        return None
    path = Path(os.path.expanduser(value))
    return path if path.is_file() else None


def _plan(cfg, lines, columns, rows):
    """Decide where the image and the text go.

    Returns (image, image_x, text_x, height). image is (path, cols, rows) or None.
    """
    height = len(lines)
    img = _image_path(cfg)
    if not img or not image.kitten_cmd():
        return None, 0, LEFT, max(1, height)

    size = cfg.get("image_size", "auto").strip().lower()
    img_cols = img_rows = 0
    if "x" in size:
        try:
            img_cols, img_rows = (int(v) for v in size.split("x"))
        except ValueError:
            pass
    if img_cols <= 0 or img_rows <= 0:
        img_rows = height or IMAGE_ONLY_ROWS
        cell_w, cell_h = image.cell_pixels(columns, rows)
        img_cols = image.box_for(img, img_rows, cell_w, cell_h)
    if img_cols <= 0 or img_rows <= 0:
        return None, 0, LEFT, max(1, height)

    position = cfg.get("image_position", "left").strip().lower()

    if not lines:                           # only the image
        img_cols = min(img_cols, columns - 2 * LEFT)
        if position == "center":
            img_x = max(0, (columns - img_cols) // 2)
        elif position == "right":
            img_x = max(0, columns - img_cols - LEFT)
        else:
            img_x = LEFT
        return (img, img_cols, img_rows), img_x, LEFT, img_rows

    content_w = max(layout.width(l) for l in lines)
    if LEFT + img_cols + GAP + content_w > columns:
        return None, 0, LEFT, height        # too narrow: hide the image
    if position == "right":
        img_x, text_x = LEFT + content_w + GAP, LEFT
    else:
        img_x, text_x = LEFT, LEFT + img_cols + GAP
    return (img, img_cols, img_rows), img_x, text_x, max(height, img_rows)


def _write(text):
    os.write(1, text.encode("utf-8", "replace"))


def _log(message):
    """Write a line to the file in $PINFETCH_LOG, if set. Handy when reporting bugs."""
    target = os.environ.get("PINFETCH_LOG")
    if target:
        with open(target, "a", encoding="utf-8") as f:
            f.write(time.strftime("%H:%M:%S ") + message + "\n")


def _draw_text(lines, x):
    out = []
    for i, line in enumerate(lines):
        out.append(f"\x1b[{i + 1};{x + 1}H{line}{layout.RESET}\x1b[K")
    _write("".join(out))


class Panel:
    def __init__(self):
        self.cfg = config.load()
        self.redraw_all = True
        self.last_plan = None
        self.stop = False
        self.pid_files = []

    # --- window size -------------------------------------------------------

    def fit_height(self, rows_needed):
        """Ask kitty to make this window exactly rows_needed rows tall."""
        for _ in range(5):
            current = os.get_terminal_size().lines
            if current == rows_needed:
                return
            result = kitty.rc("resize-window", "--self", "--axis", "vertical",
                              "--increment", str(rows_needed - current))
            if not result or result.returncode != 0:
                return
            time.sleep(0.08)

    # --- process id files, so `fv` can close the panel without remote control ---

    def write_pid_files(self, data):
        me = kitty.window_id()
        tab = kitty.tab_of(data, me)
        if not tab:
            return
        for win in kitty.others_in(tab, me):
            f = paths.runtime_dir() / f"header-for-{win['id']}"
            f.write_text(str(os.getpid()))
            self.pid_files.append(f)
        _log(f"pid files: {[f.name for f in self.pid_files]}")

    def remove_pid_files(self):
        for f in self.pid_files:
            try:
                f.unlink()
            except OSError:
                pass

    # --- drawing -------------------------------------------------------------

    def draw(self):
        self.cfg = config.load()
        lines = layout.render(self.cfg)
        size = os.get_terminal_size()
        img, img_x, x, height = _plan(self.cfg, lines, size.columns, size.lines)
        if (img, img_x, x, height) != self.last_plan:
            self.redraw_all = True          # the config or the content changed size

        if self.redraw_all:
            self.fit_height(height)
            size = os.get_terminal_size()
            img, img_x, x, height = _plan(self.cfg, lines, size.columns, size.lines)
            self.last_plan = (img, img_x, x, height)
            image.clear()
            _write("\x1b[2J")
        _draw_text(lines, x)
        if self.redraw_all and img:
            path, cols, rows = img
            image.place(path, cols, rows, img_x, 0)
        self.redraw_all = False
        self.height = height
        _log(f"draw: window {size.lines}x{size.columns}, panel height {height}, "
             f"image {f'{img[1]}x{img[2]} at column {img_x}' if img else 'no'}, "
             f"content starts at column {x}")

    # --- main loop -----------------------------------------------------------

    def run(self):
        signal.signal(signal.SIGWINCH, lambda *_: setattr(self, "redraw_all", True))
        signal.signal(signal.SIGTERM, lambda *_: setattr(self, "stop", True))
        signal.signal(signal.SIGHUP, lambda *_: setattr(self, "stop", True))

        old = _quiet_terminal()
        try:
            data = kitty.ls()
            self.write_pid_files(data)
            refresh = config.as_int(self.cfg, "refresh", 60)
            last_draw = 0.0
            last_check = time.monotonic()
            while not self.stop:
                now = time.monotonic()
                if self.redraw_all or (refresh > 0 and now - last_draw >= refresh):
                    self.draw()
                    last_draw = now
                if now - last_check >= 3:
                    last_check = now
                    if self._alone():
                        break
                time.sleep(0.25)
        finally:
            self.remove_pid_files()
            _restore_terminal(old)

    def _alone(self):
        """Close the panel when no other window is left in this tab."""
        data = kitty.ls()
        if data is None:
            return False
        tab = kitty.tab_of(data, kitty.window_id())
        return tab is not None and not kitty.others_in(tab, kitty.window_id())


def _quiet_terminal():
    """Hide the cursor, stop key echo and line wrap. Returns the old settings."""
    _write("\x1b[?25l\x1b[?7l")
    try:
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        new = termios.tcgetattr(fd)
        new[3] &= ~(termios.ECHO | termios.ICANON)
        termios.tcsetattr(fd, termios.TCSANOW, new)
        return old
    except (termios.error, ValueError, OSError):
        return None


def _restore_terminal(old):
    _write("\x1b[?25h\x1b[?7h")
    if old is not None:
        try:
            termios.tcsetattr(sys.stdin.fileno(), termios.TCSANOW, old)
        except (termios.error, OSError):
            pass


def run():
    Panel().run()
    return 0


def preview():
    """Print the panel once at the cursor, in any terminal."""
    cfg = config.load()
    lines = layout.render(cfg)
    try:
        size = os.get_terminal_size()
        columns, rows = size.columns, size.lines
    except OSError:
        columns, rows = 200, 50
    if sys.stdout.isatty():
        img, img_x, x, height = _plan(cfg, lines, columns, rows)
    else:
        img, img_x, x, height = None, 0, LEFT, len(lines)

    if img:
        path, cols, img_rows = img
        _write("\n" * height + f"\x1b[{height}A")   # make room so nothing scrolls later
        image.place(path, cols, img_rows, img_x, _cursor_row())
    for line in lines:
        _write(" " * x + line + layout.RESET + "\n")
    for _ in range(height - len(lines)):
        _write("\n")
    return 0


def _cursor_row():
    """Current cursor row (0-based), asked from the terminal."""
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        new = termios.tcgetattr(fd)
        new[3] &= ~(termios.ECHO | termios.ICANON)
        termios.tcsetattr(fd, termios.TCSANOW, new)
        _write("\x1b[6n")
        reply = b""
        deadline = time.monotonic() + 1
        while not reply.endswith(b"R"):
            left = deadline - time.monotonic()
            if left <= 0 or not select.select([fd], [], [], left)[0]:
                return 0
            reply += os.read(fd, 1)
        return int(reply.split(b"[")[1].split(b";")[0]) - 1
    except (ValueError, IndexError, OSError):
        return 0
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, old)
