import QtQuick

Rectangle {
    id: btn
    property string text
    property bool active: false
    signal clicked

    implicitWidth: label.implicitWidth + 20
    implicitHeight: 28
    color: active || mouse.containsMouse ? Ui.foreground : "transparent"
    border.width: Ui.border
    border.color: Ui.foreground

    Text {
        id: label
        anchors.centerIn: parent
        text: btn.text
        font.family: Ui.font
        font.pixelSize: Ui.fontSize
        color: btn.active || mouse.containsMouse ? Ui.background : Ui.foreground
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: btn.clicked()
    }
}
