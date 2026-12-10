import QtQuick
import QtQuick.Layouts
import QtQuick.Dialogs
import Quickshell
import Quickshell.Io

ShellRoot {
    id: root

    readonly property string bin: Quickshell.env("IRIS_BIN") || "iris"
    property var walls: []
    property var preview: null
    property int accentIndex: 0
    property bool light: false
    property string currentWall: ""
    property string status: ""
    property bool busy: false

    readonly property var selected: grid.currentIndex >= 0 && grid.currentIndex < walls.length ? walls[grid.currentIndex] : null
    readonly property var accents: preview ? preview.accents : []
    readonly property string accent: accents.length ? accents[Math.min(accentIndex, accents.length - 1)] : ""

    function say(text) { status = text; }
    function refresh() { if (!listProc.running) listProc.running = true; }
    function extract() { extractTimer.restart(); }

    function apply() {
        if (!selected || applyProc.running) return;
        const args = [bin, "apply", selected.path, "--json"];
        if (light) args.push("--light");
        if (accent) args.push("--accent", accent);
        applyProc.command = args;
        busy = true;
        say("applying " + selected.name);
        applyProc.running = true;
    }

    function importFiles(paths) {
        const files = paths.map(p => decodeURIComponent(p.toString().replace(/^file:\/\//, ""))).filter(p => p !== "");
        if (!files.length) return;
        importProc.command = [bin, "import"].concat(files);
        say("importing " + files.length + " file(s)");
        importProc.running = true;
    }

    function cycleAccent(step) {
        if (!accents.length) return;
        accentIndex = (accentIndex + step + accents.length) % accents.length;
    }

    Process {
        id: currentProc
        running: true
        command: [root.bin, "current", "--json"]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const d = JSON.parse(text);
                    if (d.colors) Ui.c = d.colors;
                    root.currentWall = d.wallpaper ?? "";
                } catch (e) {}
            }
        }
    }

    Process {
        id: listProc
        running: true
        command: [root.bin, "list", "--json"]
        property string select: ""
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const prev = root.selected ? root.selected.path : "";
                    root.walls = JSON.parse(text);
                    const want = listProc.select || prev || root.currentWall;
                    const i = root.walls.findIndex(w => w.path === want);
                    grid.currentIndex = i >= 0 ? i : 0;
                    listProc.select = "";
                    root.extract();
                } catch (e) {
                    root.say("could not list wallpapers");
                }
            }
        }
    }

    Timer {
        id: extractTimer
        interval: 120
        onTriggered: {
            if (!root.selected) { root.preview = null; return; }
            extractProc.running = false;
            const args = [root.bin, "extract", root.selected.path, "--json"];
            if (root.light) args.push("--light");
            extractProc.command = args;
            extractProc.running = true;
        }
    }

    Process {
        id: extractProc
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    root.preview = JSON.parse(text);
                    root.accentIndex = 0;
                } catch (e) {
                    root.preview = null;
                }
            }
        }
    }

    Process {
        id: applyProc
        stdout: StdioCollector {
            onStreamFinished: {
                root.busy = false;
                try {
                    const r = JSON.parse(text);
                    const failed = Object.entries(r.hooks).filter(([n, s]) => s !== 0 && s !== "running").map(([n]) => n);
                    if (r.errors.length) root.say("errors: " + r.errors.join(", "));
                    else if (failed.length) root.say("applied, hooks failed: " + failed.join(", "));
                    else root.say("applied " + r.rendered.length + " files");
                } catch (e) {
                    root.say("apply failed");
                }
                currentProc.running = true;
            }
        }
    }

    Process {
        id: importProc
        stdout: StdioCollector {
            onStreamFinished: {
                const lines = text.trim().split("\n").filter(l => l !== "");
                root.say(lines.length ? "imported " + lines.length : "nothing imported");
                if (lines.length) listProc.select = lines[lines.length - 1];
                root.refresh();
            }
        }
        stderr: StdioCollector {
            onStreamFinished: if (text.trim() !== "") root.say(text.trim())
        }
    }

    FileDialog {
        id: picker
        title: "import wallpapers"
        fileMode: FileDialog.OpenFiles
        nameFilters: ["images (*.jpg *.jpeg *.png *.webp *.bmp)"]
        onAccepted: root.importFiles(selectedFiles)
    }

    FloatingWindow {
        id: win
        title: "iris"
        onVisibleChanged: if (!visible) Qt.quit()
        implicitWidth: 1180
        implicitHeight: 720
        color: Ui.background

        DropArea {
            anchors.fill: parent
            onDropped: d => { if (d.hasUrls) root.importFiles(d.urls); }
        }

        Item {
            anchors.fill: parent
            anchors.margins: Ui.gap
            focus: true

            Keys.onPressed: e => {
                const k = e.key;
                if (k === Qt.Key_Escape || k === Qt.Key_Q) Qt.quit();
                else if (k === Qt.Key_Return || k === Qt.Key_Enter) root.apply();
                else if (k === Qt.Key_M) { root.light = !root.light; root.extract(); }
                else if (k === Qt.Key_A) root.cycleAccent(e.modifiers & Qt.ShiftModifier ? -1 : 1);
                else if (k === Qt.Key_I) picker.open();
                else if (k === Qt.Key_R) root.refresh();
                else if (k === Qt.Key_H || k === Qt.Key_Left) grid.moveCurrentIndexLeft();
                else if (k === Qt.Key_L || k === Qt.Key_Right) grid.moveCurrentIndexRight();
                else if (k === Qt.Key_K || k === Qt.Key_Up) grid.moveCurrentIndexUp();
                else if (k === Qt.Key_J || k === Qt.Key_Down) grid.moveCurrentIndexDown();
                else return;
                e.accepted = true;
            }

            RowLayout {
                anchors.fill: parent
                spacing: Ui.gap

                Frame {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    padding: 8

                    GridView {
                        id: grid
                        anchors.fill: parent
                        clip: true
                        model: root.walls
                        cellWidth: Math.floor(width / Math.max(1, Math.floor(width / 250)))
                        cellHeight: cellWidth * 9 / 16 + 26
                        keyNavigationEnabled: false
                        highlightFollowsCurrentItem: false
                        boundsBehavior: Flickable.StopAtBounds
                        onCurrentIndexChanged: root.extract()

                        delegate: Item {
                            id: tile
                            required property var modelData
                            required property int index
                            readonly property bool sel: GridView.isCurrentItem
                            width: grid.cellWidth
                            height: grid.cellHeight

                            Rectangle {
                                anchors.fill: parent
                                anchors.margins: 4
                                color: "transparent"
                                border.width: tile.sel ? 2 : Ui.border
                                border.color: tile.sel ? Ui.accent : Ui.muted

                                Image {
                                    id: img
                                    anchors.fill: parent
                                    anchors.margins: tile.sel ? 2 : 1
                                    anchors.bottomMargin: 22
                                    source: tile.modelData.thumb ? "file://" + tile.modelData.thumb : ""
                                    fillMode: Image.PreserveAspectCrop
                                    asynchronous: true
                                    smooth: true
                                }

                                Rectangle {
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.bottom: parent.bottom
                                    anchors.margins: tile.sel ? 2 : 1
                                    height: 20
                                    color: tile.sel ? Ui.foreground : "transparent"

                                    Text {
                                        anchors.fill: parent
                                        anchors.leftMargin: 6
                                        anchors.rightMargin: 6
                                        verticalAlignment: Text.AlignVCenter
                                        text: (tile.modelData.path === root.currentWall ? "* " : "") + tile.modelData.name
                                        elide: Text.ElideMiddle
                                        font.family: Ui.font
                                        font.pixelSize: Ui.small
                                        color: tile.sel ? Ui.background : Ui.foreground
                                    }
                                }
                            }

                            MouseArea {
                                anchors.fill: parent
                                onClicked: grid.currentIndex = tile.index
                                onDoubleClicked: { grid.currentIndex = tile.index; root.apply(); }
                            }
                        }

                        Text {
                            anchors.centerIn: parent
                            visible: root.walls.length === 0 && !listProc.running
                            text: "no wallpapers, press i or drop images here"
                            font.family: Ui.font
                            font.pixelSize: Ui.fontSize
                            color: Ui.muted
                        }
                    }
                }

                Frame {
                    Layout.preferredWidth: 400
                    Layout.fillHeight: true
                    padding: 12

                    ColumnLayout {
                        anchors.fill: parent
                        spacing: Ui.gap

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: width * 9 / 16
                            color: root.preview ? root.preview.colors.background : Ui.surface
                            border.width: Ui.border
                            border.color: Ui.muted

                            Image {
                                anchors.fill: parent
                                anchors.margins: 1
                                source: root.selected && root.selected.thumb ? "file://" + root.selected.thumb : ""
                                fillMode: Image.PreserveAspectCrop
                                asynchronous: true
                            }
                        }

                        Text {
                            Layout.fillWidth: true
                            text: root.selected ? root.selected.name : ""
                            elide: Text.ElideMiddle
                            font.family: Ui.font
                            font.pixelSize: Ui.fontSize
                            color: Ui.foreground
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: sample.implicitHeight + 20
                            visible: root.preview !== null
                            color: root.preview ? root.preview.colors.background : "transparent"
                            border.width: Ui.border
                            border.color: root.accent || Ui.muted

                            Column {
                                id: sample
                                anchors.left: parent.left
                                anchors.right: parent.right
                                anchors.top: parent.top
                                anchors.margins: 10
                                spacing: 6

                                Text {
                                    text: "> iris apply"
                                    font.family: Ui.font
                                    font.pixelSize: Ui.fontSize
                                    color: root.preview ? root.preview.colors.foreground : "transparent"
                                }

                                Row {
                                    spacing: 0
                                    Repeater {
                                        model: 8
                                        delegate: Rectangle {
                                            required property int index
                                            width: (sample.width) / 8
                                            height: 22
                                            color: root.preview ? root.preview.colors["color" + index] : "transparent"
                                        }
                                    }
                                }

                                Row {
                                    spacing: 0
                                    Repeater {
                                        model: 8
                                        delegate: Rectangle {
                                            required property int index
                                            width: (sample.width) / 8
                                            height: 22
                                            color: root.preview ? root.preview.colors["color" + (index + 8)] : "transparent"
                                        }
                                    }
                                }

                                Rectangle {
                                    width: sample.width
                                    height: 24
                                    color: root.preview ? root.preview.colors.lighter_bg : "transparent"

                                    Rectangle {
                                        width: selText.implicitWidth + 16
                                        height: parent.height
                                        color: root.accent || "transparent"

                                        Text {
                                            id: selText
                                            anchors.centerIn: parent
                                            text: "selected"
                                            font.family: Ui.font
                                            font.pixelSize: Ui.small
                                            color: root.preview ? root.preview.colors.background : "transparent"
                                        }
                                    }
                                }
                            }
                        }

                        Text {
                            text: "accent"
                            font.family: Ui.font
                            font.pixelSize: Ui.small
                            color: Ui.muted
                        }

                        Flow {
                            Layout.fillWidth: true
                            spacing: 6

                            Repeater {
                                model: root.accents
                                delegate: Rectangle {
                                    required property string modelData
                                    required property int index
                                    width: 40
                                    height: 24
                                    color: modelData
                                    border.width: index === root.accentIndex ? 2 : 0
                                    border.color: Ui.foreground

                                    Rectangle {
                                        anchors.fill: parent
                                        anchors.margins: 2
                                        visible: index === root.accentIndex
                                        color: "transparent"
                                        border.width: 1
                                        border.color: Ui.background
                                    }

                                    MouseArea {
                                        anchors.fill: parent
                                        onClicked: root.accentIndex = index
                                    }
                                }
                            }
                        }

                        Item { Layout.fillHeight: true }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 6

                            Button {
                                text: "dark"
                                active: !root.light
                                onClicked: { root.light = false; root.extract(); }
                            }
                            Button {
                                text: "light"
                                active: root.light
                                onClicked: { root.light = true; root.extract(); }
                            }
                            Item { Layout.fillWidth: true }
                            Button {
                                text: "import"
                                onClicked: picker.open()
                            }
                            Button {
                                text: root.busy ? "..." : "apply"
                                onClicked: root.apply()
                            }
                        }

                        Text {
                            Layout.fillWidth: true
                            text: root.status ? "> " + root.status : ""
                            elide: Text.ElideRight
                            font.family: Ui.font
                            font.pixelSize: Ui.small
                            color: root.status.startsWith("errors") || root.status.includes("failed") ? Ui.red : Ui.muted
                        }
                    }
                }
            }
        }
    }
}
