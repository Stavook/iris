import QtQuick

Rectangle {
    id: sw
    property bool on: false

    width: 40
    height: 20
    color: on ? Ui.accent : "transparent"
    border.width: Ui.border
    border.color: on ? Ui.accent : Ui.muted

    Rectangle {
        x: sw.on ? parent.width - width - 4 : 4
        anchors.verticalCenter: parent.verticalCenter
        width: 14
        height: 12
        color: sw.on ? Ui.background : Ui.muted
    }
}
