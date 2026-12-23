import QtQuick

GridView {
    id: strip
    property var items: []
    property int index: 0
    property bool themes: false
    signal picked(int index)
    signal opened(int index)

    readonly property int rows: Math.max(1, Math.floor(height / 100))

    function sync() { currentIndex = items.length ? index : -1; }
    function step(dx, dy) {
        if (!items.length) return;
        if (rows === 1) {
            dx += dy;
            dy = 0;
        }
        let next = index + dy;
        if (dy && (next < 0 || Math.floor(next / rows) !== Math.floor(index / rows))) next = index;
        next += dx * rows;
        if (next < 0) next = index;
        if (next >= items.length) next = Math.floor(index / rows) < Math.floor((items.length - 1) / rows) || dy ? items.length - 1 : index;
        if (next !== index) picked(next);
    }

    clip: true
    model: items
    flow: GridView.FlowTopToBottom
    cellHeight: Math.floor(height / rows)
    cellWidth: Math.round((cellHeight - 6) * 16 / 9) + 6
    keyNavigationEnabled: false
    boundsBehavior: Flickable.StopAtBounds
    highlightMoveDuration: Ui.slow
    highlightRangeMode: GridView.ApplyRange
    preferredHighlightBegin: width * 0.3
    preferredHighlightEnd: width * 0.7
    onIndexChanged: Qt.callLater(sync)
    onItemsChanged: Qt.callLater(sync)
    Component.onCompleted: sync()

    highlight: Item {
        z: 2
        Rectangle {
            anchors.fill: parent
            anchors.margins: 1
            color: "transparent"
            border.width: 2
            border.color: Ui.accent
        }
    }

    WheelHandler {
        property real turned: 0
        acceptedDevices: PointerDevice.Mouse | PointerDevice.TouchPad
        onWheel: w => {
            turned += w.angleDelta.y || w.angleDelta.x;
            const steps = Math.trunc(turned / 120);
            turned -= steps * 120;
            if (steps) strip.step(-Math.sign(steps), 0);
        }
    }

    delegate: Item {
        id: tile
        required property var modelData
        required property int index
        readonly property bool sel: index === strip.index
        width: strip.cellWidth
        height: strip.cellHeight

        Item {
            anchors.fill: parent
            anchors.margins: 3
            clip: true
            opacity: tile.sel || mouse.containsMouse ? 1 : 0.6
            Behavior on opacity { NumberAnimation { duration: Ui.quick } }

            Picture {
                source: tile.modelData.thumb ? "file://" + tile.modelData.thumb : ""
            }

            Row {
                id: colors
                visible: strip.themes
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                height: 6
                Repeater {
                    model: strip.themes && tile.modelData.colors ? 8 : 0
                    delegate: Rectangle {
                        required property int index
                        width: colors.width / 8
                        height: colors.height
                        color: tile.modelData.colors["color" + (index === 0 ? 8 : index)]
                    }
                }
            }
        }

        MouseArea {
            id: mouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: strip.picked(tile.index)
            onDoubleClicked: strip.opened(tile.index)
        }
    }
}
