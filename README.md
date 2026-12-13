# kitty-pinfetch

A pinned panel at the top of your [kitty](https://sw.kovidgoyal.net/kitty/) or [Ghostty](https://ghostty.org/) terminal.
It shows your system info and **stays in place**
while you work. Your commands and their output scroll below it, like frozen rows in a spreadsheet.
Both terminals can show a GIF, PNG or JPG alongside the system info.

https://github.com/user-attachments/assets/bb99b138-bf3c-46d5-9a79-61fc234f2088

*This is my own panel. Every part of it can be changed: the image, the boxes,
the text, or just the image with no boxes at all. Want this exact look? Use
[examples/my-setup.conf](examples/my-setup.conf). To make your own, see
[Your own boxes](#your-own-boxes).*

*GIF in the video: L from Death Note, by oyahidul on Tenor. It is not included in this repo.*

The basic layout:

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
- **Images.** Animated GIF, PNG, JPG, or no image at all. Big GIFs are made smaller for you.
- **Any content.** Built-in box layouts, your own boxes, your own fastfetch config, the output of any command, or nothing but the image.
- **Your own boxes.** Write boxes in a small text file: system info, any text, or any command, in as many columns as you like.
- **Your own note.** A small box for a goal, a reminder, or a quote.
- **Auto-fit.** The panel sizes itself to its content when the terminal has room.
- **Live info.** Time, uptime and memory update every minute.
- **Quick toggle.** Type `fv` (full view) to hide or show the panel. Kitty needs remote control to show it again.
- **Easy to undo.** Uninstall removes the program and its configuration blocks from your terminal and shell files.

## Requirements

Tested on Linux. macOS may work but is not tested yet.


- [kitty](https://sw.kovidgoyal.net/kitty/) (tested with 0.45), or [Ghostty](https://ghostty.org/) with [tmux](https://github.com/tmux/tmux) (tested with Ghostty 1.4 and tmux 3.6)
- Python 3.8 or newer (already on most Linux systems)
- [fastfetch](https://github.com/fastfetch-cli/fastfetch), for the built-in box layouts
- zsh or bash

Optional: [Pillow](https://pypi.org/project/pillow/) or ImageMagick, to make big GIFs smaller.

## Install

### Kitty

```sh
git clone https://github.com/Napoleonnnnn/kitty-pinfetch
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

### Ghostty

From the repo, run `./install.sh --terminal=ghostty --no-setup`. Open a new Ghostty shell
and run the command below.

```sh
~/.local/bin/pinfetch ghostty
```

This starts a dedicated tmux session with the text panel above your shell. Use `fv`
to hide or show it, and `exit` to return to your original shell. If `fv` is unavailable,
run `~/.local/bin/pinfetch toggle` inside the session. The `auto_start` setting controls
whether the panel opens when the session starts. Running `pinfetch ghostty` again inside
the session shows the panel if it's hidden. Run `pinfetch ghostty` in each new Ghostty
tab where you want a panel. Kitty's remote-control commands are exclusive to Kitty.

To show an image, install [`kitten icat`](https://sw.kovidgoyal.net/kitty/kittens/icat/)
and select a file from inside the session:

```sh
~/.local/bin/pinfetch image ~/Pictures/panel.gif
```

Pinfetch copies the file into its config directory and updates the open panel.
Animated playback requires [Ghostty 1.4 or later](https://ghostty.org/docs/install/release-notes/1-4-0#kitty-graphics-animation-and-relative-placements).

## Everyday use

| Command | What it does |
|---|---|
| `fv` | Hide or show the panel |
| `pinfetch setup` | Answer a few questions to set everything up again |
| `pinfetch image ~/Pictures/cat.gif` | Use another image (`none` for no image) |
| `pinfetch preset` | List the built-in layouts |
| `pinfetch preset minimal` | Use a built-in layout |
| `pinfetch boxes` | Make and edit your own boxes |
| `pinfetch content none` | Show only the image, no boxes |
| `pinfetch content "cmd:cal"` | Show the output of a command |
| `pinfetch content fastfetch:~/my.jsonc` | Show your own fastfetch config |
| `pinfetch note "Finish the thesis" --title Goal` | Change the note box |
| `pinfetch set image_position right` | Change one setting (see the config file below) |
| `pinfetch preview` | Print the panel once, in the current window |
| `pinfetch doctor` | Check that everything is in place |

Config changes show up automatically in an open panel. Custom boxes and live info
refresh every minute by default. Type `fv` twice to reload immediately in Ghostty or in
Kitty with remote control.

To clear the shell after toggling the panel, add `alias fv='fv && clear'` to your shell config.

### Built-in layouts

| Name | Looks like |
|---|---|
| `compact` | Two boxes (system, session) and a note. About 12 rows. |
| `minimal` | One small box. About 6 rows. |
| `full` | Four boxes (hardware, software, desktop, session) and a note. About 26 rows. |

The box colors come from your terminal theme.

### Your own boxes

Run `pinfetch boxes`. It makes `~/.config/pinfetch/boxes.conf` (a copy of the
layout you use now), opens it in your editor, and tells the panel to use it.
Save the file and the panel updates by itself.

```ini
[Today]
cmd  = date "+%A, %d %B"
text = RAM {memory}

[Todo]
tag   = TD
color = green
text  = Finish chapter 3
text  = Email the lecturer

---

[Goal]
text   = {note}
width  = 20
align  = center
```

- `[Title]` starts a box. `---` starts a new column to the right.
- `show = cpu, memory` adds system info, one row each.
- `text = ...` adds a row of text. Put info inside it with `{memory}`, `{uptime}` and so on.
- `cmd = ...` adds the output of a command.
- `tag`, `color`, `width`, `height`, `align` and `border = no` change how a box looks.

All the options and info names are listed at the top of the file. If something
looks wrong, `pinfetch doctor` points to the line with the mistake.

### Only the image

```sh
pinfetch content none
pinfetch set image_position center     # left, center or right
pinfetch set image_size 48x12          # or auto (12 rows tall)
```

## Config file

Everything is saved in `~/.config/pinfetch/config`. You can edit it by hand:

```ini
image = ~/.config/pinfetch/images/cat.gif
image_size = auto
image_position = left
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
| `image_position` | `left` or `right` of the boxes. `center` too, when there are no boxes. |
| `content` | `preset:NAME`, `boxes:PATH`, `fastfetch:PATH`, `cmd:COMMAND` or `none`. |
| `note_title`, `note_text` | The note box. Empty text hides the box. |
| `refresh` | Update the info every N seconds. `0` pauses periodic updates. |
| `auto_start` | `yes` opens the panel in new Kitty tabs (with remote control) or when starting a Ghostty panel session. |

## Kitty remote control

kitty can be controlled by other programs. This is called remote control.
pinfetch uses it to open, size and close the panel.

pinfetch turns it on in **socket-only** mode. This means only programs from your own user
account can use it. Text that programs print (for example, a file you `cat`) cannot.

| | With remote control | Without it |
|---|---|---|
| Panel opens | in every new tab | only when kitty starts |
| Panel height | fits when there is room | fits when there is room |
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
2. Restart Kitty after installing or after `pinfetch remote on/off`. In Ghostty,
   start a new session with `pinfetch ghostty`.
3. Start a fresh panel session with logging and include the log when opening an issue.

   ```sh
   PINFETCH_LOG=/tmp/pinfetch.log kitty
   PINFETCH_LOG=/tmp/pinfetch.log pinfetch ghostty
   ```

Common problems:

- **No image.** Check the image path and run `pinfetch doctor` to check for `kitten`.
- **Boxes show `n/a`.** fastfetch is not installed.
- **`pinfetch: command not found`.** `~/.local/bin` is not in your PATH. `fv` still works.
  To fix it, add `export PATH="$HOME/.local/bin:$PATH"` to your shell file.
- **The panel does not open in new tabs.** In Kitty, check remote control and restart
  the terminal. In Ghostty, run `pinfetch ghostty` in the new tab.

## How it works

Kitty uses the `splits` layout. Ghostty uses a dedicated tmux session with a
full-width pane at the top. In both terminals, the top area runs `pinfetch panel`,
which draws the boxes and shows the image with `kitten icat`. `clear`, `vim`,
`htop` and scrolling all work as usual in the shell below.

## Plans

- fish shell support
- Support for other terminals such as WezTerm
- Panel on the left or right side
- More layouts, shared by users
- A faster version written in Rust

## License

MIT. See [LICENSE](LICENSE).

The sample campfire GIF in `assets/` was made for this project (see `tools/make_sample_gif.py`)
and is under the same license. If you share screenshots with your own GIF, make sure you
are allowed to use it.
