import QtQuick

Rectangle {
    id: dialog
    property bool open: false
    property int innerWidth: 0
    property int innerHeight: 0
    default property alias content: frame.content
    signal dismissed

    readonly property int chrome: 2 * frame.padding + 2 * Ui.border + Ui.shadow

    color: Qt.rgba(0, 0, 0, 0.55)
    visible: opacity > 0
    opacity: open ? 1 : 0
    Behavior on opacity { NumberAnimation { duration: Ui.quick } }

    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        onClicked: dialog.dismissed()
        onWheel: w => w.accepted = true
    }

    Frame {
        id: frame
        anchors.centerIn: parent
        width: dialog.innerWidth + dialog.chrome
        height: dialog.innerHeight + dialog.chrome
        padding: 22

        MouseArea {
            anchors.fill: parent
            anchors.margins: -frame.padding
        }
    }
}
