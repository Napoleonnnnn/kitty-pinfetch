# kitty-pinfetch

A pinned panel at the top of your [kitty](https://sw.kovidgoyal.net/kitty/) terminal.
It shows an animated GIF (or any image) next to your system info, and it **stays in place**
while you work. Your commands and their output scroll below it, like frozen rows in a spreadsheet.

<!-- Add a screenshot or a short recording here: docs/demo.gif -->

```
┌────────────┐  ┌──────────────System───────────────┐   ┌─────Note─────┐
│            │  │ □PC ThinkPad X1 Carbon            │   │              │
│  your GIF  │  │  ├─ Intel i7-1165G7 (8) @ 4.70 GHz│   │ Stay curious.│
│            │  │  ├─ 5.01 GiB / 15.4 GiB (32%)     │   │              │
│            │  │  └─ 120 GiB / 475 GiB (25%) ext4  │   │              │
│            │  └───────────────────────────────────┘   └──────────────┘
│            │  ┌──────────────Session──────────────┐
│            │  │ □OS Arch Linux                    │
│            │  │  ├─ 3 hours, 12 mins              │
│            │  │  ├─ 81% Charging                  │
│            │  │  └─ 13/12/2026 - 09:41 WIB        │
└────────────┘  └───────────────────────────────────┘
────────────────────────────────────────────────────────────────────────
~ > your commands go here, and only this part scrolls
```

## Features

- **Stays on top.** The panel never scrolls away.
- **Any image.** Animated GIF, PNG, JPG, or no image at all. Big GIFs are made smaller for you.
- **Any content.** Built-in box layouts, your own fastfetch config, or the output of any command.
- **Your own note.** A small box for a goal, a reminder, or a quote.
- **Right size, every time.** The panel is exactly as tall as its content.
- **Live info.** Time, uptime and memory update every minute.
- **One key to hide it.** Type `fv` (full view) to hide or show the panel.
- **Easy to undo.** One command removes everything and puts your files back.

## Requirements

Tested on Linux. macOS may work but is not tested yet.


- [kitty](https://sw.kovidgoyal.net/kitty/) (tested with 0.45)
- Python 3.8 or newer (already on most Linux systems)
- [fastfetch](https://github.com/fastfetch-cli/fastfetch), for the built-in box layouts
- zsh or bash

Optional: [Pillow](https://pypi.org/project/pillow/) or ImageMagick, to make big GIFs smaller.

## Install

```sh
git clone https://github.com/YOUR-NAME/kitty-pinfetch
cd kitty-pinfetch
./install.sh
```

The installer:

1. checks that kitty and Python are there,
2. copies pinfetch to `~/.local/share/kitty-pinfetch` and adds the `pinfetch` command to `~/.local/bin`,
3. adds a few lines to `kitty.conf` and to your `.zshrc` / `.bashrc` (a backup of each file is saved first),
4. asks if you want to turn on **remote control** (see below),
5. asks a few questions to set up your panel.

Then close kitty and open it again.

Installer options, if you do not want questions:

```sh
./install.sh --remote-control=yes --shell=zsh,bash --no-setup
```

## Everyday use

| Command | What it does |
|---|---|
| `fv` | Hide or show the panel |
| `pinfetch setup` | Answer a few questions to set everything up again |
| `pinfetch image ~/Pictures/cat.gif` | Use another image (`none` for no image) |
| `pinfetch preset` | List the built-in layouts |
| `pinfetch preset minimal` | Use a built-in layout |
| `pinfetch content "cmd:cal"` | Show the output of a command |
| `pinfetch content fastfetch:~/my.jsonc` | Show your own fastfetch config |
| `pinfetch note "Finish the thesis" --title Goal` | Change the note box |
| `pinfetch preview` | Print the panel once, in the current window |
| `pinfetch doctor` | Check that everything is in place |

Changes show up at the next update (every minute), or right away if you type `fv` twice.

### Built-in layouts

| Name | Looks like |
|---|---|
| `compact` | Two boxes (system, session) and a note. About 12 rows. |
| `minimal` | One small box. About 6 rows. |
| `full` | Four boxes (hardware, software, desktop, session) and a note. About 26 rows. |

The box colors come from your kitty theme, so they always match.

## Config file

Everything is saved in `~/.config/pinfetch/config`. You can edit it by hand:

```ini
image = ~/.config/pinfetch/images/cat.gif
image_size = auto
content = preset:compact
note_title = Note
note_text = Stay curious.
refresh = 60
auto_start = yes
```

| Key | Meaning |
|---|---|
| `image` | Path to a GIF, PNG or JPG. Empty means no image. |
| `image_size` | `auto` (as tall as the boxes) or a size in cells like `24x12`. |
| `content` | `preset:NAME`, `fastfetch:PATH` or `cmd:COMMAND`. |
| `note_title`, `note_text` | The note box. Empty text hides the box. |
| `refresh` | Update the info every N seconds. `0` turns updates off. |
| `auto_start` | `yes` opens the panel in every new tab (needs remote control). |

## Remote control

kitty can be controlled by other programs. This is called remote control.
pinfetch uses it to open, size and close the panel.

pinfetch turns it on in **socket-only** mode. This means only programs from your own user
account can use it. Text that programs print (for example, a file you `cat`) cannot.

| | With remote control | Without it |
|---|---|---|
| Panel opens | in every new tab | only when kitty starts |
| Panel height | always exact | always exact |
| `fv` hides the panel | yes | yes |
| `fv` shows it again | yes | no, open a new window instead |

Change it any time, then restart kitty:

```sh
pinfetch remote on
pinfetch remote off
```

## Uninstall

```sh
pinfetch uninstall
```

or `./uninstall.sh` from the project folder. This removes the pinfetch lines from
`kitty.conf` and your shell files, and removes the program. It asks if you want to keep
your config and images. Backups of your old files stay next to them as `*.pinfetch-backup`.

## Something is wrong?

1. Run `pinfetch doctor`. It lists what is missing.
2. Restart kitty after installing or after `pinfetch remote on/off`.
3. Still stuck? Start kitty with a log and open an issue with the log:

   ```sh
   PINFETCH_LOG=/tmp/pinfetch.log kitty
   ```

Common problems:

- **No image, only empty space.** Your terminal is not kitty, or the image path is wrong.
- **Boxes show `n/a`.** fastfetch is not installed.
- **`pinfetch: command not found`.** `~/.local/bin` is not in your PATH. `fv` still works.
  To fix it, add `export PATH="$HOME/.local/bin:$PATH"` to your shell file.
- **The panel does not open in new tabs.** Remote control is off, or kitty was not restarted.

## How it works

The kitty tab is split into two windows using kitty's `splits` layout. The top window runs
`pinfetch panel`, which draws the boxes and shows the image with `kitten icat`. Because it
is a separate window, nothing you do below can push it away. `clear`, `vim`, `htop` and
scrolling all work as usual in the bottom window.

## Plans

- fish shell support
- Other terminals that can show images (Ghostty, WezTerm)
- Panel on the left or right side
- More layouts, shared by users
- A faster version written in Rust

## License

MIT. See [LICENSE](LICENSE).

The sample campfire GIF in `assets/` was made for this project (see `tools/make_sample_gif.py`)
and is under the same license. If you share screenshots with your own GIF, make sure you
are allowed to use it.
