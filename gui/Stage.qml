import QtQuick

Item {
    id: stage
    property string thumb: ""
    property string picture: ""
    property real position: 0.5
    property var colors: null
    property string accent: ""
    property bool mock: true
    signal moved(real position)

    property string last: ""
    property real lastPosition: 0.5
    readonly property var best: full.status === Image.Ready ? full : small
    readonly property real slackX: best.width - width
    readonly property real slackY: best.height - height
    readonly property bool vertical: slackY > slackX
    readonly property bool croppable: best.status === Image.Ready && height > 0 && Math.abs(best.ratio * height / width - 1) > 0.005
    readonly property bool adjusting: drag.pressed || settle.running

    function remember() {
        last = thumb;
        lastPosition = position;
    }

    clip: true
    onPositionChanged: {
        if (thumb === last) settle.restart();
        Qt.callLater(remember);
    }
    onThumbChanged: {
        settle.stop();
        before.source = last ? "file://" + last : "";
        before.crop = lastPosition;
        fade.restart();
        Qt.callLater(remember);
    }

    Timer {
        id: settle
        interval: 700
    }

    Picture {
        id: before
        asynchronous: false
    }

    Item {
        id: now
        anchors.fill: parent

        NumberAnimation {
            id: fade
            target: now
            property: "opacity"
            from: 0
            to: 1
            duration: Ui.slow
        }

        Picture {
            id: small
            asynchronous: false
            crop: stage.position
            source: stage.thumb ? "file://" + stage.thumb : ""
        }

        Picture {
            id: full
            crop: stage.position
            sourceSize.width: 2048
            source: stage.picture ? "file://" + stage.picture : ""
            opacity: status === Image.Ready ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: Ui.quick } }
        }
    }

    Mock {
        anchors.fill: parent
        visible: opacity > 0
        opacity: stage.mock && stage.colors && !stage.adjusting ? 1 : 0
        c: stage.colors ?? ({})
        accent: stage.accent
        Behavior on opacity { NumberAnimation { duration: Ui.slow } }
    }

    MouseArea {
        id: drag
        property real grab: 0
        property real start: 0

        function along(m) { return stage.vertical ? m.y : m.x; }

        anchors.fill: parent
        enabled: stage.croppable
        cursorShape: !enabled ? Qt.ArrowCursor : stage.vertical ? Qt.SizeVerCursor : Qt.SizeHorCursor
        onPressed: m => {
            grab = along(m);
            start = stage.position;
        }
        onPositionChanged: m => stage.moved(start - (along(m) - grab) / (stage.vertical ? stage.slackY : stage.slackX))
        onDoubleClicked: stage.moved(0.5)
    }
}
