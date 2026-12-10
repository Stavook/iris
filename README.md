<p align="center">
  <img src="assets/banner.png" alt="iris: a rainbow palette drawn from a painting of the goddess Iris" width="100%">
</p>

<p align="center">
  <b>Pick a wallpaper. Get a whole desktop theme to match.</b><br>
  <sub>Terminal, bar, launcher, editor, Discord, icons: every app takes its colors from one picture.</sub>
</p>

---

In Greek myth Iris carried messages between the gods along the rainbow. This
iris carries the colors of your wallpaper to every corner of your desktop.

Open the app, choose an image and press Enter. iris reads the picture, builds
a balanced palette that's easy to read, writes it into each app's theme, sets
the wallpaper and saves the result as a theme you can switch back to anytime.

## ✦ Install

```sh
curl -fsSL https://raw.githubusercontent.com/Stavook/iris/main/install.sh | bash
```

That's all. It fetches iris, installs anything missing (Python with Pillow and
numpy, and Quickshell), adds **Iris** to your app launcher and creates a starter
config. Run the same command again to update.

From a clone, `./install.sh` does the same thing.

## ✦ Use

Open **Iris** from your launcher. The window has two lists, your wallpapers
and your saved themes.

| key | does |
|---|---|
| <kbd>←</kbd><kbd>↑</kbd><kbd>↓</kbd><kbd>→</kbd> or <kbd>h</kbd><kbd>j</kbd><kbd>k</kbd><kbd>l</kbd> | move |
| <kbd>Tab</kbd> | switch between wallpapers and themes |
| <kbd>Enter</kbd> | on a wallpaper: name it, then apply and save the theme · on a theme: apply it |
| <kbd>m</kbd> | dark or light |
| <kbd>a</kbd> / <kbd>A</kbd> | try the next or previous accent color |
| <kbd>i</kbd> | import images with the system file picker (dropping files on the window works too) |
| <kbd>x</kbd> or <kbd>Delete</kbd> twice | remove a saved theme |
| <kbd>r</kbd> | rescan the wallpaper folders |
| <kbd>Esc</kbd> or <kbd>q</kbd> | close |

Saved themes keep their own copy of the wallpaper, so a theme still works after
the original image is gone.

The wallpaper is set through hyprpaper, swww or awww, whichever is running, or
through a command of your choice.

## ✦ Configure

`~/.config/iris/config.toml`

```toml
templates = "~/.config/iris/templates"
theme = "~/.config/iris/theme"
wallpapers = ["~/Wallpapers", "~/Pictures"]
exclude = ["~/Pictures/screenshot-*"]
```

| key | what it is |
|---|---|
| `templates` | your app templates |
| `theme` | where rendered themes and `colors.toml` are written |
| `wallpapers` | folders to show; imported images go into the first |
| `exclude` | folders, files or globs to hide |
| `wallpaper_command` | optional, e.g. `["swaybg", "-i", "{path}"]` |

## ✦ Templates

Each app is a folder in `templates/` holding a template and a `config.json`:

```json
{ "template": "colors.css", "destination": "~/.config/app/colors.css" }
```

When a theme is applied, the template is rendered into the theme folder and
`destination` becomes a link to it. If a real file is already there, it's kept
as `.bak`. If the folder has a `post-apply.sh`, it runs afterwards, for example
to reload the app. Hooks get `IRIS_THEME_DIR`, `IRIS_WALLPAPER` and
`IRIS_MODE`, and their output goes to `~/.local/state/iris/hooks/`.

Write colors as placeholders:

| placeholder | becomes |
|---|---|
| `{accent}` | `#ac6768` |
| `{accent.strip}` | `ac6768` |
| `{accent.rgb}` | `172,103,104` |
| `{accent.rgba:0.5}` | `172,103,104,0.5` |
| `{accent.yaru}` | closest Yaru icon theme, e.g. `Yaru-red` |
| `{mode}` | `dark` or `light` |

<details>
<summary>All palette keys</summary>

`accent` `cursor` `foreground` `background` `selection_foreground`
`selection_background` `bg` `lighter_bg` `dark_bg` `darker_bg` `fg`
`light_fg` `bright_fg` `dark_fg` `muted` `selection` `red` `green` `yellow`
`blue` `magenta` `cyan` `orange` `brown`, the `bright_` version of each of the
six hues, and `color0` to `color15`.

</details>

A Vesktop theme comes built in.

## ✦ How the colors are chosen

1. **Listen to the image.** It's sampled in OKLab, a color space that matches
   how we see, and vivid pixels count extra, so a small red flower isn't lost
   in a grey sky.
2. **Find the ground.** The background comes from the image's darkest
   well-covered color (its lightest, for light themes). The text color comes
   from the other end and is lifted until it's comfortable to read.
3. **Choose the six colors together.** Red, green, yellow, blue, magenta and
   cyan are picked as one set. Each should look like it belongs in the
   picture, still read as its own hue, stay readable on the background and
   stand apart from the other five.
4. **Fill in the rest.** Bright colors, greys and shades follow from those. The
   accent is the image's most striking color, and the window offers the next
   few to choose from.

## ✦ Credits

The banner is *Iris, Goddess of the Rainbow* from the *Goddesses of the Greeks
and Romans* card series (Wm. S. Kimball & Co., 1889), in The Metropolitan
Museum of Art, released into the public domain (CC0). The palette around it was
extracted by iris.

