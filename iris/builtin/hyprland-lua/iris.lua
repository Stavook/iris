hl.config({
    general = {
        col = {
            active_border = "rgba({accent.strip}ff)",
            inactive_border = "rgba({muted.strip}aa)",
        },
    },
    decoration = {
        shadow = {
            color = "rgba({dark_bg.strip}ee)",
        },
    },
})

hl.layer_rule({ name = "iris-wallpaper", match = { namespace = "^(iris-cover|hyprpaper)$" }, no_anim = true })
