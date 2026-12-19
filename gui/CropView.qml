import QtQuick

Item {
    id: view
    property real screenRatio: 0
    property real position: 0.5
    signal moved(real position)

    readonly property real ratio: height > 0 ? width / height : 0
    readonly property bool vertical: ratio < screenRatio
    readonly property bool croppable: ratio > 0 && screenRatio > 0 && Math.abs(ratio / screenRatio - 1) > 0.005
    readonly property real keptWidth: vertical ? width : height * screenRatio
    readonly property real keptHeight: vertical ? width / screenRatio : height
    readonly property real slack: vertical ? height - keptHeight : width - keptWidth

    Rectangle {
        width: view.vertical ? view.width : kept.x
        height: view.vertical ? kept.y : view.height
        color: Qt.rgba(0, 0, 0, 0.6)
    }

    Rectangle {
        x: view.vertical ? 0 : kept.x + kept.width
        y: view.vertical ? kept.y + kept.height : 0
        width: view.width - x
        height: view.height - y
        color: Qt.rgba(0, 0, 0, 0.6)
    }

    Rectangle {
        id: kept
        x: view.vertical ? 0 : view.slack * view.position
        y: view.vertical ? view.slack * view.position : 0
        width: view.keptWidth
        height: view.keptHeight
        color: "transparent"
        border.width: 2
        border.color: Ui.accent
    }

    MouseArea {
        anchors.fill: parent
        cursorShape: view.vertical ? Qt.SizeVerCursor : Qt.SizeHorCursor
        property real grab: 0

        function along(m) { return view.vertical ? m.y : m.x; }

        onPressed: m => {
            const start = view.slack * view.position;
            const size = view.vertical ? view.keptHeight : view.keptWidth;
            const at = along(m);
            grab = at >= start && at <= start + size ? at - start : size / 2;
            if (at < start || at > start + size) view.moved((at - grab) / view.slack);
        }
        onPositionChanged: m => view.moved((along(m) - grab) / view.slack)
        onDoubleClicked: view.moved(0.5)
    }
}
