import QtQuick

Rectangle {
    id: btn
    property string text
    property bool primary: false
    signal clicked

    implicitWidth: label.implicitWidth + 24
    implicitHeight: 32
    color: primary ? (mouse.containsMouse ? Ui.foreground : Ui.accent) : mouse.containsMouse ? Ui.surface : "transparent"

    Behavior on color { ColorAnimation { duration: Ui.quick } }

    Label {
        id: label
        anchors.centerIn: parent
        text: btn.text
        color: btn.primary ? Ui.background : Ui.foreground
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: btn.clicked()
    }
}
