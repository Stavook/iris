<p align="center">
  <img src="assets/banner.png" alt="iris" width="100%">
</p>

<h1 align="center">Iris</h1>

<p align="center"><b>Pick a wallpaper. Get a whole desktop theme to match.</b></p>

<p align="center">A small Linux app that pulls a color palette from any image<br>and applies it to the apps you choose.</p>

<p align="center">
  <img src="assets/wallpapers.webp" alt="choosing a wallpaper and previewing its palette" width="49%">
  <img src="assets/apps.webp" alt="choosing which apps to theme" width="49%">
</p>

## Works on

Arch Linux and Arch-based distros, on Wayland. Built for Hyprland.

Sets the wallpaper through hyprpaper, swww or awww, or any command you configure. When an image doesn't match your screen, drag the frame in the preview to choose which part stays visible.

## Apps

kitty, Hyprland, GTK 3 and 4, Qt 6, KDE, icon theme, Zen Browser, Vesktop, Obsidian, LocalSend, cava, btop, MangoHud, Herdr.

All off until you turn them on in the **apps** tab. Turning one off puts your old config back.

For anything else, drop a file in `~/.config/iris/templates` with placeholders like `{background}`, `{accent}` or `{color4}`. Iris fills it in and writes it to `~/.config/iris/theme`.

## Switch themes

`iris switch` flips through your saved themes over the desktop. Arrows or scroll to move, <kbd>enter</kbd> to apply, <kbd>esc</kbd> to close. Bind it to a key, for example in `hyprland.lua`:

```lua
hl.bind("SUPER + SHIFT + T", hl.dsp.exec_cmd("~/.local/bin/iris switch"))
```

or in `hyprland.conf`:

```ini
bind = SUPER SHIFT, T, exec, ~/.local/bin/iris switch
```

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/Stavook/iris/main/install.sh | bash
```

Then open **Iris** from your launcher and press <kbd>?</kbd> for the keybinds.

## License

[MIT](LICENSE)
