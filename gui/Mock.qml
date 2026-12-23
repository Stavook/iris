import QtQuick

Item {
    id: mock
    property var c: ({})
    property string accent: ""
    readonly property int unit: Math.max(8, Math.round(width / 76))

    function shade(role) {
        return (role === "accent" ? accent : c[role]) || "transparent";
    }

    component Fill: Rectangle {
        property string role
        color: mock.shade(role)
        Behavior on color { ColorAnimation { duration: Ui.slow } }
    }

    component Words: Text {
        property string role: "foreground"
        font.family: Ui.font
        font.pixelSize: mock.unit
        color: mock.shade(role)
        Behavior on color { ColorAnimation { duration: Ui.slow } }
    }

    component Pane: Fill {
        id: pane
        property string edge
        role: "background"
        border.width: Math.max(1, Math.round(mock.unit / 7))
        border.color: mock.shade(edge)
        Behavior on border.color { ColorAnimation { duration: Ui.slow } }
    }

    Fill {
        id: bar
        role: "background"
        width: parent.width
        height: mock.unit * 2

        Row {
            anchors.verticalCenter: parent.verticalCenter
            x: mock.unit
            spacing: mock.unit
            Repeater {
                model: 4
                delegate: Words {
                    required property int index
                    text: index + 1
                    role: index === 1 ? "accent" : index === 0 ? "foreground" : "muted"
                }
            }
        }

        Words {
            anchors.centerIn: parent
            text: "14:32"
        }

        Row {
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            anchors.rightMargin: mock.unit
            spacing: Math.round(mock.unit * 0.7)
            Repeater {
                model: 3
                delegate: Fill {
                    role: "foreground"
                    width: Math.round(mock.unit * 0.7)
                    height: width
                }
            }
        }
    }

    Pane {
        id: terminal
        edge: "accent"
        x: Math.round(parent.width * 0.05)
        y: bar.height + Math.round((parent.height - bar.height - height) / 2)
        width: lines.implicitWidth + mock.unit * 4
        height: lines.implicitHeight + mock.unit * 2

        Column {
            id: lines
            x: mock.unit
            y: mock.unit
            spacing: Math.round(mock.unit * 0.3)
            Repeater {
                model: [
                    [["color4", "~/pictures "], ["accent", "> "], ["foreground", "ls"]],
                    [["color4", "art/  "], ["color6", "latest  "], ["color2", "resize.sh"]],
                    [["color5", "dusk.png  waves.jpg  "], ["color1", "old.zip"]],
                    [["color4", "~/pictures "], ["accent", "> "], ["foreground", "git status"]],
                    [["foreground", "on branch "], ["color3", "main"]],
                    [["color2", "  new file:  dusk.png"]],
                    [["color1", "  deleted:   old.zip"]],
                    [["muted", "  2 files untracked"]]
                ]
                delegate: Row {
                    id: line
                    required property var modelData
                    Repeater {
                        model: line.modelData
                        delegate: Words {
                            required property var modelData
                            role: modelData[0]
                            text: modelData[1]
                        }
                    }
                }
            }
        }
    }

    Pane {
        edge: "muted"
        anchors.right: parent.right
        anchors.rightMargin: terminal.x
        y: bar.height + Math.round((parent.height - bar.height - height) / 2)
        width: mock.unit * 17
        height: menu.implicitHeight + mock.unit * 2

        Column {
            id: menu
            x: mock.unit
            y: mock.unit
            width: parent.width - mock.unit * 2

            Fill {
                role: "lighter_bg"
                width: parent.width
                height: Math.round(mock.unit * 1.9)
                Words {
                    anchors.verticalCenter: parent.verticalCenter
                    x: Math.round(mock.unit * 0.6)
                    text: "search"
                    role: "muted"
                }
            }

            Item { width: 1; height: Math.round(mock.unit * 0.5) }

            Repeater {
                model: ["browser", "files", "music", "terminal"]
                delegate: Fill {
                    id: row
                    required property string modelData
                    required property int index
                    readonly property bool lit: index === 1
                    role: lit ? "accent" : "background"
                    width: menu.width
                    height: Math.round(mock.unit * 1.9)
                    Words {
                        anchors.verticalCenter: parent.verticalCenter
                        x: Math.round(mock.unit * 0.6)
                        text: row.modelData
                        role: row.lit ? "background" : "foreground"
                    }
                }
            }
        }
    }
}
