pragma Singleton
import QtQuick
import Quickshell

Singleton {
    property var c: ({})
    property bool animate: false

    property color background: c.background ?? "#101010"
    property color foreground: c.foreground ?? "#e0e0e0"
    property color accent: c.accent ?? "#a0a0a0"
    property color muted: c.muted ?? "#606060"
    property color surface: c.lighter_bg ?? "#202020"
    property color shadowColor: c.darker_bg ?? "#000000"
    property color red: c.red ?? "#d04040"

    readonly property string font: "JetBrainsMono Nerd Font"
    readonly property int fontSize: 15
    readonly property int small: 12
    readonly property int big: 20
    readonly property int border: 1
    readonly property int shadow: 3
    readonly property int gap: 10
    readonly property int quick: 120
    readonly property int slow: 220

    Behavior on background { enabled: animate; ColorAnimation { duration: slow } }
    Behavior on foreground { enabled: animate; ColorAnimation { duration: slow } }
    Behavior on accent { enabled: animate; ColorAnimation { duration: slow } }
    Behavior on muted { enabled: animate; ColorAnimation { duration: slow } }
    Behavior on surface { enabled: animate; ColorAnimation { duration: slow } }
    Behavior on shadowColor { enabled: animate; ColorAnimation { duration: slow } }
    Behavior on red { enabled: animate; ColorAnimation { duration: slow } }
}
