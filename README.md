# iris

Theme the desktop from a wallpaper: import an image, extract a palette from it,
apply it to every app template.

## Install

```
./install.sh
```

Links `iris` into `~/.local/bin` and adds a launcher entry. Needs Python with
Pillow and numpy, and Quickshell for the window.

## Use

```
iris gui                          the window
iris apply x.jpg --name "dusk"    extract, apply and save as a theme
                                  (--light, --accent '#hex', --save, --no-hooks, --no-wallpaper)
iris apply --theme dusk           apply a saved theme
iris apply --palette colors.toml  apply a palette file as is
iris themes | iris remove dusk    list or delete saved themes
iris extract x.jpg [--json]       print the palette without applying it
iris reapply                      render the templates again with the current palette
iris import FILE|URL ...          copy images into the first wallpaper folder
iris pick                         choose images with the system file picker
iris list | iris current
```

Applying also sets the wallpaper: through `hyprctl hyprpaper` when hyprpaper
runs, `swww`/`awww` when their daemon runs, or `wallpaper_command` from the
config. That change lasts until the wallpaper daemon restarts; to make it stick
across logins, have a hook write the daemon's config from
`$IRIS_WALLPAPER`.

Saved themes live in `~/.local/share/iris/themes/<name>/`: `theme.json` with
the palette and a copy of the wallpaper, so a theme still works after the
original image is gone.

The window has two lists, wallpapers and saved themes; Tab switches between
them. Arrows or hjkl move. On a wallpaper, Enter asks for a name, then
applies and saves the theme (Esc cancels); `m` switches dark/light and `a`/`A`
cycle the accent candidates first. On a saved theme, Enter applies it and
Delete (or `x`) twice removes it. `i` opens the system file picker to import
images (dropping files on the window works too), `r` rescans, Esc or `q`
quits.

## Config

`~/.config/iris/config.toml` (see `config.example.toml`):

| key | default | |
|---|---|---|
| `templates` | `~/.config/iris/templates` | app templates |
| `theme` | `~/.config/iris/theme` | where rendered files and `colors.toml` go |
| `wallpapers` | `["~/Wallpapers"]` | folders to list; imports go to the first |
| `exclude` | `[]` | folders, files or globs to hide from the list |
| `wallpaper_command` | auto | e.g. `["swaybg", "-i", "{path}"]` |

## Templates

Each app is a folder in `templates/` with a `config.json`:

```json
{ "template": "colors.css", "destination": "~/.config/app/colors.css" }
```

The template is rendered to `theme/<app>-<template>`, the destination becomes a
symlink to it (a real file already there is kept as `.bak`), and an optional
`post-apply.sh` in the folder runs afterwards. Hooks run in parallel with
`IRIS_THEME_DIR`, `IRIS_WALLPAPER` and `IRIS_MODE` set; their output goes to
`~/.local/state/iris/hooks/<app>.log`. A plain file at the top of `templates/`
is rendered to `theme/<name>` with no link; one named like a built-in
(`vencord.theme.css`) replaces it.

Placeholders, for any palette key:

| | output |
|---|---|
| `{accent}` | `#ac6768` |
| `{accent.strip}` | `ac6768` |
| `{accent.rgb}` | `172,103,104` |
| `{accent.rgba:0.5}` | `172,103,104,0.5` |
| `{accent.yaru}` | nearest Yaru icon variant, e.g. `Yaru-red` |
| `{mode}` | `dark` or `light` |

Anything else in braces is left as is.

Palette keys: `accent cursor foreground background selection_foreground
selection_background bg lighter_bg dark_bg darker_bg fg light_fg bright_fg
dark_fg muted selection red green yellow blue magenta cyan orange brown`, the
`bright_` versions of the six hues, and `color0`–`color15`.

## How the palette is made

The image is shrunk and clustered with k-means in OKLab. The darkest large
cluster becomes the background and the lightest the foreground; the most
saturated prominent clusters are the accent candidates. Each ANSI hue comes from
a cluster near that hue when the image has one, otherwise it is made at the
image's typical chroma and pulled a little toward the accent. Every color is
lightened (or darkened, for light mode) until it reads at 4.5:1 against the
background.

## Tests

```
python3 -m unittest discover -s tests -t .
```
