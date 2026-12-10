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

1. The image is scaled to 400px and sampled; saturated pixels count up to four
   times, so small vivid details survive. Median cut in OKLab gives 48
   dominant colors with their coverage.
2. Background: the darkest (or, for light, lightest) well-covered color,
   pushed to a usable lightness if it is mid-grey. Foreground: the opposite
   end, lifted until it reads at 7:1.
3. The six ANSI colors are chosen together. Each slot gets candidates made from
   the image's colors, each nudged a little or a lot toward the slot's hue,
   at a few lightness and chroma levels inside the range that reads at 4.5:1 on
   this background. A candidate's cost is how far it is from any color in the
   image, how far from its hue (red should be reddish), and how close it is to
   the other five slots; the slots are refined against each other until
   nothing improves.
4. Bright colors, the comment grey and the derived shades follow from those.
   The accent is the image's most salient color (coverage and chroma); the
   window offers the next few as alternatives.

`tools/bench.py` scores palettes on readability, distinctness, closeness to
the image and hue meaning:

```
python3 tools/bench.py list-of-images.txt [--light]
```

## Tests

```
python3 -m unittest discover -s tests -t .
```
