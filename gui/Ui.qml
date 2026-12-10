pragma Singleton
import QtQuick
import Quickshell

Singleton {
    property var c: ({})

    readonly property color background: c.background ?? "#101010"
    readonly property color foreground: c.foreground ?? "#e0e0e0"
    readonly property color accent: c.accent ?? "#a0a0a0"
    readonly property color muted: c.muted ?? "#606060"
    readonly property color surface: c.lighter_bg ?? "#202020"
    readonly property color shadowColor: c.darker_bg ?? "#000000"
    readonly property color red: c.red ?? "#d04040"

    readonly property string font: "JetBrainsMono Nerd Font"
    readonly property int fontSize: 15
    readonly property int small: 12
    readonly property int border: 1
    readonly property int shadow: 3
    readonly property int gap: 10
}
