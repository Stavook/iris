import QtQuick

ListView {
    id: list
    property var apps: []
    property int index: 0
    signal picked(int index)
    signal toggled

    readonly property var titles: ["needs a step", "on", "off", "not installed"]

    clip: true
    model: apps.length
    currentIndex: index
    highlightMoveDuration: Ui.slow
    highlightMoveVelocity: -1
    keyNavigationEnabled: false
    boundsBehavior: Flickable.StopAtBounds

    delegate: Column {
        id: row
        required property int index
        readonly property var info: list.apps[index] ?? ({})
        readonly property bool sel: index === list.index
        readonly property bool todo: !!info.installed && !!info.enabled && info.needs.length > 0
        width: ListView.view.width

        Label {
            visible: row.index === 0 || list.apps[row.index - 1]?.group !== row.info.group
            text: list.titles[row.info.group] ?? ""
            leftPadding: 12
            topPadding: row.index === 0 ? 8 : 20
            bottomPadding: 6
            font.pixelSize: Ui.small
            color: row.info.group === 0 ? Ui.accent : Ui.muted
        }

        Rectangle {
            width: parent.width
            height: 38
            color: row.sel ? Ui.surface : "transparent"
            Behavior on color { ColorAnimation { duration: Ui.quick } }

            MouseArea {
                anchors.fill: parent
                onClicked: list.picked(row.index)
            }

            Label {
                anchors.left: parent.left
                anchors.leftMargin: 12
                anchors.right: hint.left
                anchors.rightMargin: 10
                anchors.verticalCenter: parent.verticalCenter
                text: row.info.label ?? ""
                color: row.info.installed ? Ui.foreground : Ui.muted
            }

            Label {
                id: hint
                anchors.right: toggle.left
                anchors.rightMargin: 14
                anchors.verticalCenter: parent.verticalCenter
                text: row.todo && row.info.group !== 0 ? "needs a step" : row.info.builtin ? "" : "your template"
                font.pixelSize: Ui.small
                color: row.todo && row.info.group !== 0 ? Ui.accent : Ui.muted
            }

            Switch {
                id: toggle
                anchors.right: parent.right
                anchors.rightMargin: 12
                anchors.verticalCenter: parent.verticalCenter
                on: row.info.enabled ?? false

                MouseArea {
                    anchors.fill: parent
                    anchors.margins: -8
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        list.picked(row.index);
                        list.toggled();
                    }
                }
            }
        }
    }
}
