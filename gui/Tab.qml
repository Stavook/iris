import QtQuick

Item {
    id: tab
    property string text
    property bool active: false
    signal clicked

    implicitWidth: label.implicitWidth
    implicitHeight: 32

    Label {
        id: label
        anchors.centerIn: parent
        text: tab.text
        color: tab.active || mouse.containsMouse ? Ui.foreground : Ui.muted
        Behavior on color { ColorAnimation { duration: Ui.quick } }
    }

    Rectangle {
        anchors.bottom: parent.bottom
        anchors.horizontalCenter: parent.horizontalCenter
        width: tab.active ? parent.width : 0
        height: 2
        color: Ui.accent
        Behavior on width { NumberAnimation { duration: Ui.slow; easing.type: Easing.OutCubic } }
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        anchors.leftMargin: -8
        anchors.rightMargin: -8
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: tab.clicked()
    }
}
