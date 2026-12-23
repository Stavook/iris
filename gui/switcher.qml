import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
    id: root

    readonly property string bin: Quickshell.env("IRIS_BIN") || "iris"
    property var themes: []
    property int index: 0
    property bool open: true
    property bool loaded: false
    property string empty: "no saved themes yet"
    property var queued: null

    function toggle() {
        if (open) {
            close();
            return;
        }
        loaded = false;
        open = true;
        listProc.running = true;
    }

    function close() {
        open = false;
        leave.restart();
    }

    function move(step) {
        if (themes.length) index = (index + step + themes.length) % themes.length;
    }

    function choose() {
        if (!themes.length) return;
        const name = themes[index].name;
        queued = { name: name, args: [bin, "apply", "--theme", name, "--screen", Math.round(win.width) + "x" + Math.round(win.height), "--json"] };
        close();
        applyNext();
    }

    function applyNext() {
        if (applyProc.running || !queued) return;
        applyProc.name = queued.name;
        applyProc.command = queued.args;
        queued = null;
        applyProc.running = true;
    }

    function warn(text) {
        Quickshell.execDetached(["notify-send", "-a", "iris", "iris: " + applyProc.name, text]);
    }

    IpcHandler {
        target: "switcher"
        function toggle(): void { root.toggle(); }
    }

    Timer {
        id: leave
        interval: 100
        onTriggered: if (!root.open && !applyProc.running) Qt.quit()
    }

    Process {
        id: listProc
        running: true
        command: [root.bin, "themes", "--json"]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    root.themes = JSON.parse(text);
                    root.index = Math.max(0, root.themes.findIndex(t => t.current));
                } catch (e) {
                    root.themes = [];
                    root.empty = "could not list themes";
                }
                root.loaded = true;
            }
        }
    }

    Process {
        id: applyProc
        property string name: ""
        stdout: StdioCollector {
            onStreamFinished: {
                if (text.trim() === "") return;
                const r = JSON.parse(text);
                const problems = r.errors.concat(Object.entries(r.failed).map(([app, why]) => app + ": " + why));
                if (problems.length) root.warn(problems.join("\n"));
            }
        }
        stderr: StdioCollector {
            onStreamFinished: if (text.trim() !== "") root.warn(text.trim())
        }
        onExited: {
            Qt.callLater(root.applyNext);
            leave.restart();
        }
    }

    component Picture: Image {
        property real crop: 0.5
        readonly property real ratio: implicitHeight > 0 ? implicitWidth / implicitHeight : 1
        width: Math.max(parent.width, parent.height * ratio)
        height: width / ratio
        x: (parent.width - width) * crop
        y: (parent.height - height) * crop
        asynchronous: true
        smooth: true
        mipmap: true
    }

    PanelWindow {
        id: win
        visible: root.open && root.loaded
        WlrLayershell.namespace: "iris-switcher"
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
        exclusionMode: ExclusionMode.Ignore
        anchors { top: true; bottom: true; left: true; right: true }
        color: Qt.rgba(0, 0, 0, 0.6)

        Item {
            id: strip
            anchors.fill: parent
            focus: true

            readonly property real ratio: height > 0 ? width / height : 1
            readonly property real big: Math.round(Math.min(width * 0.5, height * 0.6 * ratio))
            readonly property real small: Math.round(big * 0.6)
            readonly property real step: (big + small) / 2 + 40
            property real position: root.index

            Behavior on position {
                enabled: root.loaded
                NumberAnimation { duration: 220; easing.type: Easing.OutCubic }
            }

            Keys.onPressed: e => {
                const k = e.key;
                if (k === Qt.Key_Escape || k === Qt.Key_Q) root.close();
                else if (k === Qt.Key_Return || k === Qt.Key_Enter || k === Qt.Key_Space) root.choose();
                else if (k === Qt.Key_Left || k === Qt.Key_H || k === Qt.Key_Backtab) root.move(-1);
                else if (k === Qt.Key_Right || k === Qt.Key_L || k === Qt.Key_Tab) root.move(1);
                else return;
                e.accepted = true;
            }

            MouseArea {
                anchors.fill: parent
                property real turned: 0
                onClicked: root.close()
                onWheel: w => {
                    turned += w.angleDelta.y || w.angleDelta.x;
                    const steps = Math.trunc(turned / 120);
                    turned -= steps * 120;
                    if (steps) root.move(-Math.sign(steps));
                }
            }

            Repeater {
                model: root.themes
                delegate: Item {
                    id: slide
                    required property var modelData
                    required property int index
                    readonly property var c: modelData.colors
                    readonly property real offset: index - strip.position
                    readonly property real away: Math.min(1, Math.abs(offset))
                    readonly property bool near: Math.abs(offset) < 2.5

                    visible: near
                    width: Math.round(strip.big + (strip.small - strip.big) * away)
                    height: Math.round(width / strip.ratio) + 42
                    x: Math.round(strip.width / 2 + offset * strip.step - width / 2)
                    y: Math.round((strip.height - height) / 2)

                    Rectangle {
                        x: Ui.shadow
                        y: Ui.shadow
                        width: parent.width
                        height: parent.height
                        color: slide.c.darker_bg
                    }

                    Rectangle {
                        anchors.fill: parent
                        color: slide.c.background
                        border.width: Ui.border
                        border.color: slide.c.accent

                        Item {
                            id: picture
                            anchors.fill: parent
                            anchors.margins: Ui.border
                            anchors.bottomMargin: 42
                            clip: true

                            Picture {
                                crop: slide.modelData.crop
                                source: slide.near && slide.modelData.thumb ? "file://" + slide.modelData.thumb : ""
                            }

                            Picture {
                                crop: slide.modelData.crop
                                visible: status === Image.Ready
                                sourceSize.width: strip.big
                                source: slide.near && slide.modelData.wallpaper ? "file://" + slide.modelData.wallpaper : ""
                            }
                        }

                        Row {
                            id: colors
                            anchors.top: picture.bottom
                            anchors.left: picture.left
                            anchors.right: picture.right
                            height: 8
                            Repeater {
                                model: 8
                                delegate: Rectangle {
                                    required property int index
                                    width: colors.width / 8
                                    height: colors.height
                                    color: slide.c["color" + (index === 0 ? 8 : index)]
                                }
                            }
                        }

                        Text {
                            anchors.top: colors.bottom
                            anchors.bottom: parent.bottom
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.leftMargin: 12
                            anchors.rightMargin: 12
                            verticalAlignment: Text.AlignVCenter
                            text: (slide.modelData.current ? "* " : "") + slide.modelData.name
                            elide: Text.ElideMiddle
                            font.family: Ui.font
                            font.pixelSize: Ui.fontSize
                            color: slide.c.foreground
                        }
                    }

                    Rectangle {
                        width: parent.width + Ui.shadow
                        height: parent.height + Ui.shadow
                        color: Qt.rgba(0, 0, 0, 0.5 * slide.away)
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            if (slide.index === root.index) root.choose();
                            else root.index = slide.index;
                        }
                    }
                }
            }

            Frame {
                anchors.centerIn: parent
                visible: root.themes.length === 0
                width: note.implicitWidth + 60
                height: note.implicitHeight + 50

                Text {
                    id: note
                    anchors.centerIn: parent
                    text: root.empty
                    font.family: Ui.font
                    font.pixelSize: Ui.fontSize
                    color: Ui.foreground
                }
            }
        }
    }
}
