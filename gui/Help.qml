import QtQuick

Dialog {
    id: help
    property var binds: []
    innerWidth: rows.implicitWidth
    innerHeight: rows.implicitHeight

    Column {
        id: rows
        spacing: 6

        Label {
            text: "keybinds"
            color: Ui.accent
            bottomPadding: 8
        }

        Repeater {
            model: help.binds
            delegate: Row {
                required property var modelData
                spacing: 20

                Label {
                    width: 180
                    text: modelData[0]
                    color: Ui.muted
                }

                Label { text: modelData[1] }
            }
        }
    }
}
