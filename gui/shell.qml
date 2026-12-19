import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

ShellRoot {
    id: root

    readonly property string bin: Quickshell.env("IRIS_BIN") || "iris"
    property string view: "walls"
    property var walls: []
    property var saved: []
    property var apps: []
    property var toggles: []
    property var preview: null
    property int accentIndex: 0
    property bool light: false
    property string currentWall: ""
    property string status: "press ? for keybinds"
    property bool help: false
    property bool busy: false
    property bool naming: false
    property var pending: null
    property var offers: []
    property int offerIndex: 0
    readonly property bool choosing: offers.length > 0
    property string pendingDelete: ""
    property int wallIndex: 0
    property int themeIndex: 0
    property int appIndex: 0

    readonly property var binds: [
        ["\u2190 \u2191 \u2193 \u2192  h j k l", "move"],
        ["tab", "wallpapers / themes / apps"],
        ["enter", "apply, naming a new theme first"],
        ["space  enter", "turn an app on / off"],
        ["m", "dark / light"],
        ["a  A", "next / previous accent"],
        ["shift + move", "move the crop"],
        ["c", "center the crop"],
        ["i", "import images"],
        ["drop files", "import images"],
        ["x  del", "delete theme, press twice"],
        ["r", "rescan"],
        ["?", "keybinds"],
        ["esc  q", "close"]
    ]

    readonly property var items: view === "themes" ? saved : walls
    readonly property var app: view === "apps" && appIndex < apps.length ? apps[appIndex] : null
    readonly property var selected: view !== "apps" && grid.currentIndex >= 0 && grid.currentIndex < items.length ? items[grid.currentIndex] : null
    readonly property var accents: preview ? preview.accents : []
    readonly property string accent: accents.length ? accents[Math.min(accentIndex, accents.length - 1)] : ""
    readonly property string previewImage: selected && selected.thumb ? "file://" + selected.thumb : ""

    property var wallCrops: ({})
    property var themeCrops: ({})
    readonly property real crop: !selected ? 0.5 : (view === "themes" ? themeCrops[selected.slug] : wallCrops[selected.path]) ?? selected.crop ?? 0.5
    readonly property var screenArgs: win.screen ? ["--screen", win.screen.width + "x" + win.screen.height] : []

    function setCrop(v) {
        if (!selected || busy) return;
        const key = view === "themes" ? selected.slug : selected.path;
        const next = Object.assign({}, view === "themes" ? themeCrops : wallCrops);
        next[key] = Math.round(Math.max(0, Math.min(1, v)) * 1000) / 1000;
        if (view === "themes") themeCrops = next;
        else wallCrops = next;
    }

    function moveCrop(dx, dy) {
        if (!selected) return;
        if (!cropView.croppable) say("fits the screen, nothing to crop");
        else if (cropView.vertical ? dy : dx) setCrop(crop + 0.05 * (cropView.vertical ? dy : dx));
    }

    function say(text) { status = text; }
    function refreshWalls() { if (!listProc.running) listProc.running = true; }
    function refreshThemes() { if (!themesProc.running) themesProc.running = true; }

    function refreshApps() { if (!appsProc.running) appsProc.running = true; }

    function updatePreview() {
        pendingDelete = "";
        if (view === "apps") {
            extractTimer.stop();
            extractProc.running = false;
            preview = Ui.c.accent ? { mode: "", colors: Ui.c, accents: [Ui.c.accent] } : null;
            accentIndex = 0;
            return;
        }
        if (view === "themes") {
            extractTimer.stop();
            if (!selected || !selected.colors) { preview = null; return; }
            preview = { mode: selected.mode, colors: selected.colors, accents: [selected.colors.accent] };
            accentIndex = 0;
        } else {
            extractTimer.restart();
        }
    }

    function setView(v) {
        if (naming || v === view) return;
        if (view === "walls") wallIndex = grid.currentIndex;
        else if (view === "themes") themeIndex = grid.currentIndex;
        view = v;
        if (v === "walls") grid.currentIndex = Math.min(wallIndex, walls.length - 1);
        else if (v === "themes") grid.currentIndex = Math.min(themeIndex, saved.length - 1);
        updatePreview();
    }

    function cycleView(step) {
        const order = ["walls", "themes", "apps"];
        setView(order[(order.indexOf(view) + step + order.length) % order.length]);
    }

    function moveApp(step) {
        if (apps.length) appIndex = Math.max(0, Math.min(apps.length - 1, appIndex + step));
    }

    function toggleApp(i) {
        if (i < 0 || i >= apps.length) return;
        const on = !apps[i].enabled;
        const next = apps.slice();
        next[i] = Object.assign({}, apps[i], { enabled: on });
        apps = next;
        toggles = toggles.concat([{ name: apps[i].name, label: apps[i].label, on: on }]);
        nextToggle();
    }

    function nextToggle() {
        if (toggleProc.running || !toggles.length) return;
        toggleProc.item = toggles[0];
        toggles = toggles.slice(1);
        toggleProc.command = [bin, toggleProc.item.on ? "enable" : "disable", toggleProc.item.name, "--json"];
        say((toggleProc.item.on ? "turning on " : "turning off ") + toggleProc.item.label);
        toggleProc.running = true;
    }

    function problem(r) {
        if (r.errors.length) return "errors: " + r.errors.join(", ");
        const failed = Object.entries(r.failed);
        if (!failed.length) return "";
        return "failed: " + failed.map(([n, why]) => (apps.find(a => a.name === n)?.label ?? n) + ": " + why).join(", ");
    }

    function stem(name) {
        const i = name.lastIndexOf(".");
        return (i > 0 ? name.slice(0, i) : name).replace(/[-_]+/g, " ");
    }

    function startApply() {
        if (!selected || applyProc.running || pending) return;
        if (view === "themes") {
            prepare([bin, "apply", "--theme", selected.name, "--crop", crop, "--json"].concat(screenArgs), "applying " + selected.name);
            return;
        }
        nameInput.text = stem(selected.name);
        naming = true;
        nameInput.selectAll();
        nameInput.forceActiveFocus();
    }

    function finishApply() {
        const name = nameInput.text.trim();
        if (!name || !selected) return;
        const args = [bin, "apply", selected.path, "--name", name, "--crop", crop, "--json"].concat(screenArgs);
        if (light) args.push("--light");
        if (accent) args.push("--accent", accent);
        cancelName();
        prepare(args, "applying " + name);
    }

    function prepare(args, message) {
        pending = { args: args, message: message };
        busy = true;
        say(message);
        refreshApps();
    }

    function proceed() {
        if (!pending || choosing) return;
        offerIndex = 0;
        offers = apps.filter(a => a.offer).map(a => ({ name: a.name, label: a.label, on: true }));
        if (choosing) {
            help = false;
            say("choose which apps to theme");
            keys.forceActiveFocus();
            return;
        }
        const p = pending;
        pending = null;
        run(p.args, p.message);
    }

    function toggleOffer(i) {
        offers = offers.map((o, n) => n === i ? Object.assign({}, o, { on: !o.on }) : o);
    }

    function toggleAllOffers() {
        const on = !offers.every(o => o.on);
        offers = offers.map(o => Object.assign({}, o, { on: on }));
    }

    function confirmOffers() {
        const names = offers.filter(o => o.on).map(o => o.name);
        const p = pending;
        apps = apps.map(a => Object.assign({}, a, { offer: false, enabled: a.enabled || names.includes(a.name) }));
        offers = [];
        pending = null;
        run(p.args.concat(["--apps", names.join(",")]), p.message);
    }

    function cancelOffers() {
        offers = [];
        pending = null;
        busy = false;
        say("not applied");
    }

    function cancelName() {
        naming = false;
        keys.forceActiveFocus();
    }

    function run(args, message) {
        applyProc.command = args;
        busy = true;
        say(message);
        applyProc.running = true;
    }

    function importFiles(paths) {
        const files = paths.map(p => decodeURIComponent(p.toString().replace(/^file:\/\//, ""))).filter(p => p !== "");
        if (!files.length) return;
        importProc.command = [bin, "import"].concat(files);
        say("importing " + files.length + " file(s)");
        importProc.running = true;
    }

    function askDelete() {
        if (view !== "themes" || !selected) return;
        if (pendingDelete === selected.slug) {
            removeProc.command = [bin, "remove", selected.name];
            removeProc.running = true;
            say("deleted " + selected.name);
            pendingDelete = "";
        } else {
            pendingDelete = selected.slug;
            say("delete " + selected.name + "? press delete again");
        }
    }

    function cycleAccent(step) {
        if (view !== "walls" || !accents.length) return;
        accentIndex = (accentIndex + step + accents.length) % accents.length;
    }

    function setLight(v) {
        if (view !== "walls" || light === v) return;
        light = v;
        updatePreview();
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
                    if (root.view === "apps") root.updatePreview();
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
                    const prev = root.view === "walls" && root.selected ? root.selected.path : "";
                    root.walls = JSON.parse(text);
                    const want = listProc.select || prev || root.currentWall;
                    const i = Math.max(0, root.walls.findIndex(w => w.path === want));
                    listProc.select = "";
                    if (root.view === "walls") { grid.currentIndex = i; root.updatePreview(); }
                    else root.wallIndex = i;
                } catch (e) {
                    root.say("could not list wallpapers");
                }
            }
        }
    }

    Process {
        id: themesProc
        running: true
        command: [root.bin, "themes", "--json"]
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const prev = root.view === "themes" && root.selected ? root.selected.slug : "";
                    root.saved = JSON.parse(text);
                    root.themeCrops = ({});
                    if (root.view === "themes") {
                        grid.currentIndex = Math.max(0, root.saved.findIndex(t => t.slug === prev));
                        root.updatePreview();
                    }
                } catch (e) {
                    root.say("could not list themes");
                }
            }
        }
    }

    Process {
        id: appsProc
        running: true
        command: [root.bin, "apps", "--json"]
        stdout: StdioCollector {
            onStreamFinished: {
                if (toggleProc.running || root.toggles.length) return;
                try {
                    root.apps = JSON.parse(text);
                    root.appIndex = Math.max(0, Math.min(root.appIndex, root.apps.length - 1));
                } catch (e) {
                    root.say("could not list apps");
                }
                root.proceed();
            }
        }
    }

    Process {
        id: toggleProc
        property var item: null
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const r = JSON.parse(text);
                    const steps = root.apps.find(a => a.name === toggleProc.item.name)?.needs ?? [];
                    const problem = root.problem(r);
                    if (problem) root.say(problem);
                    else if (toggleProc.item.on && steps.length) root.say(toggleProc.item.label + " on, one step left: " + steps[0]);
                    else if (toggleProc.item.on && !Ui.c.accent) root.say(toggleProc.item.label + " on, apply a theme to color it");
                    else root.say(toggleProc.item.label + (toggleProc.item.on ? " on" : " off"));
                } catch (e) {
                    root.say("toggle failed");
                }
            }
        }
        stderr: StdioCollector {
            onStreamFinished: if (text.trim() !== "") root.say("errors: " + text.trim())
        }
        onExited: {
            if (root.toggles.length) Qt.callLater(root.nextToggle);
            else Qt.callLater(root.refreshApps);
        }
    }

    Timer {
        id: extractTimer
        interval: 120
        onTriggered: {
            if (!root.selected || root.view !== "walls") { root.preview = null; return; }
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
                if (root.view !== "walls") return;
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
                    const steps = root.apps.filter(a => a.enabled && a.needs.length).map(a => a.label);
                    const problem = root.problem(r);
                    if (problem) root.say(problem);
                    else if (steps.length) root.say("applied, see the apps tab to finish " + steps.join(", "));
                    else if (!root.apps.some(a => a.enabled)) root.say("applied, turn on some apps in the apps tab");
                    else root.say("applied");
                } catch (e) {
                    root.say("apply failed");
                }
                currentProc.running = true;
                root.refreshThemes();
                root.refreshApps();
            }
        }
        stderr: StdioCollector {
            onStreamFinished: if (text.trim() !== "") root.say(text.trim())
        }
    }

    Process {
        id: importProc
        stdout: StdioCollector {
            onStreamFinished: {
                const lines = text.trim().split("\n").filter(l => l !== "");
                root.say(lines.length ? "imported " + lines.length : "nothing imported");
                if (lines.length) {
                    listProc.select = lines[lines.length - 1];
                    root.setView("walls");
                }
                root.refreshWalls();
            }
        }
        stderr: StdioCollector {
            onStreamFinished: if (text.trim() !== "") root.say(text.trim())
        }
    }

    Process {
        id: pickProc
        command: [root.bin, "pick"]
        stdout: StdioCollector {
            onStreamFinished: {
                const files = text.trim().split("\n").filter(l => l !== "");
                if (files.length) root.importFiles(files);
                else root.say("");
            }
        }
        stderr: StdioCollector {
            onStreamFinished: if (text.trim() !== "") root.say(text.trim())
        }
    }

    Process {
        id: removeProc
        onExited: root.refreshThemes()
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
            id: keys
            anchors.fill: parent
            anchors.margins: Ui.gap
            focus: true

            Keys.onPressed: e => {
                const k = e.key;
                const shift = e.modifiers & Qt.ShiftModifier;
                const isHelp = k === Qt.Key_Question || k === Qt.Key_F1 || e.text === "?";
                if (root.help) {
                    if (isHelp || k === Qt.Key_Escape || k === Qt.Key_Q) root.help = false;
                    e.accepted = true;
                    return;
                }
                if (root.choosing) {
                    if (k === Qt.Key_Escape || k === Qt.Key_Q) root.cancelOffers();
                    else if (k === Qt.Key_Return || k === Qt.Key_Enter) root.confirmOffers();
                    else if (k === Qt.Key_Space) root.toggleOffer(root.offerIndex);
                    else if (k === Qt.Key_A) root.toggleAllOffers();
                    else if (k === Qt.Key_K || k === Qt.Key_Up) root.offerIndex = Math.max(0, root.offerIndex - 1);
                    else if (k === Qt.Key_J || k === Qt.Key_Down) root.offerIndex = Math.min(root.offers.length - 1, root.offerIndex + 1);
                    e.accepted = true;
                    return;
                }
                if (isHelp) root.help = true;
                else if (k === Qt.Key_Escape || k === Qt.Key_Q) Qt.quit();
                else if (k === Qt.Key_Tab) root.cycleView(1);
                else if (k === Qt.Key_Backtab) root.cycleView(-1);
                else if (root.view === "apps" && (k === Qt.Key_Space || k === Qt.Key_Return || k === Qt.Key_Enter)) root.toggleApp(root.appIndex);
                else if (root.view === "apps" && (k === Qt.Key_K || k === Qt.Key_Up)) root.moveApp(-1);
                else if (root.view === "apps" && (k === Qt.Key_J || k === Qt.Key_Down)) root.moveApp(1);
                else if (root.view === "apps" && [Qt.Key_H, Qt.Key_L, Qt.Key_Left, Qt.Key_Right].includes(k)) {}
                else if (k === Qt.Key_Return || k === Qt.Key_Enter) root.startApply();
                else if (shift && (k === Qt.Key_H || k === Qt.Key_Left)) root.moveCrop(-1, 0);
                else if (shift && (k === Qt.Key_L || k === Qt.Key_Right)) root.moveCrop(1, 0);
                else if (shift && (k === Qt.Key_K || k === Qt.Key_Up)) root.moveCrop(0, -1);
                else if (shift && (k === Qt.Key_J || k === Qt.Key_Down)) root.moveCrop(0, 1);
                else if (k === Qt.Key_C) root.setCrop(0.5);
                else if (k === Qt.Key_M) root.setLight(!root.light);
                else if (k === Qt.Key_A) root.cycleAccent(shift ? -1 : 1);
                else if (k === Qt.Key_I) { if (!pickProc.running) { root.say("choose images"); pickProc.running = true; } }
                else if (k === Qt.Key_R) { root.refreshWalls(); root.refreshThemes(); root.refreshApps(); }
                else if (k === Qt.Key_Delete || k === Qt.Key_X) root.askDelete();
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

                    ColumnLayout {
                        anchors.fill: parent
                        spacing: 8

                        RowLayout {
                            spacing: 6
                            Button {
                                text: "wallpapers"
                                active: root.view === "walls"
                                onClicked: root.setView("walls")
                            }
                            Button {
                                text: "themes"
                                active: root.view === "themes"
                                onClicked: root.setView("themes")
                            }
                            Button {
                                text: "apps"
                                active: root.view === "apps"
                                onClicked: root.setView("apps")
                            }
                        }

                        ListView {
                            id: appList
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            visible: root.view === "apps"
                            clip: true
                            spacing: 4
                            model: root.apps.length
                            currentIndex: root.appIndex
                            onCurrentIndexChanged: positionViewAtIndex(currentIndex, ListView.Contain)
                            highlightFollowsCurrentItem: false
                            keyNavigationEnabled: false
                            boundsBehavior: Flickable.StopAtBounds

                            delegate: Rectangle {
                                id: appRow
                                required property int index
                                readonly property var info: root.apps[index] ?? ({})
                                readonly property bool sel: index === root.appIndex
                                width: ListView.view.width
                                height: 34
                                color: sel ? Ui.surface : "transparent"
                                border.width: Ui.border
                                border.color: sel ? Ui.accent : Ui.muted

                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: root.appIndex = appRow.index
                                }

                                Text {
                                    anchors.left: parent.left
                                    anchors.leftMargin: 10
                                    anchors.right: hint.left
                                    anchors.rightMargin: 10
                                    anchors.verticalCenter: parent.verticalCenter
                                    text: appRow.info.label ?? ""
                                    elide: Text.ElideRight
                                    font.family: Ui.font
                                    font.pixelSize: Ui.fontSize
                                    color: appRow.info.installed ? Ui.foreground : Ui.muted
                                }

                                Text {
                                    id: hint
                                    anchors.right: toggle.left
                                    anchors.rightMargin: 12
                                    anchors.verticalCenter: parent.verticalCenter
                                    readonly property bool todo: !!appRow.info.installed && !!appRow.info.enabled && appRow.info.needs.length > 0
                                    text: !appRow.info.installed ? "not installed" : todo ? "needs a step" : appRow.info.builtin ? "" : "your template"
                                    font.family: Ui.font
                                    font.pixelSize: Ui.small
                                    color: todo ? Ui.accent : Ui.muted
                                }

                                Switch {
                                    id: toggle
                                    anchors.right: parent.right
                                    anchors.rightMargin: 8
                                    anchors.verticalCenter: parent.verticalCenter
                                    on: appRow.info.enabled ?? false

                                    MouseArea {
                                        anchors.fill: parent
                                        anchors.margins: -6
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: { root.appIndex = appRow.index; root.toggleApp(appRow.index); }
                                    }
                                }
                            }
                        }

                        GridView {
                            id: grid
                            visible: root.view !== "apps"
                            Layout.fillWidth: true
                            Layout.fillHeight: true
                            clip: true
                            model: root.items
                            cellWidth: Math.floor(width / Math.max(1, Math.floor(width / 250)))
                            cellHeight: cellWidth * 9 / 16 + 26
                            keyNavigationEnabled: false
                            highlightFollowsCurrentItem: false
                            boundsBehavior: Flickable.StopAtBounds
                            onCurrentIndexChanged: if (!root.naming) root.updatePreview()

                            delegate: Item {
                                id: tile
                                required property var modelData
                                required property int index
                                readonly property bool sel: GridView.isCurrentItem
                                readonly property bool isTheme: root.view === "themes"
                                width: grid.cellWidth
                                height: grid.cellHeight

                                Rectangle {
                                    anchors.fill: parent
                                    anchors.margins: 4
                                    color: tile.isTheme ? tile.modelData.colors.background : "transparent"
                                    border.width: tile.sel ? 2 : Ui.border
                                    border.color: tile.sel ? Ui.accent : Ui.muted

                                    Image {
                                        anchors.fill: parent
                                        anchors.margins: tile.sel ? 2 : 1
                                        anchors.bottomMargin: 22
                                        source: tile.modelData.thumb ? "file://" + tile.modelData.thumb : ""
                                        fillMode: Image.PreserveAspectCrop
                                        asynchronous: true
                                        smooth: true
                                    }

                                    Row {
                                        visible: tile.isTheme
                                        anchors.left: parent.left
                                        anchors.right: parent.right
                                        anchors.bottom: parent.bottom
                                        anchors.margins: tile.sel ? 2 : 1
                                        anchors.bottomMargin: 22
                                        height: 5
                                        Repeater {
                                            model: tile.isTheme ? 8 : 0
                                            delegate: Rectangle {
                                                required property int index
                                                width: parent.width / 8
                                                height: 5
                                                color: tile.modelData.colors["color" + (index === 0 ? 8 : index)]
                                            }
                                        }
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
                                            text: tile.isTheme ? tile.modelData.name
                                                : (tile.modelData.path === root.currentWall ? "* " : "") + tile.modelData.name
                                            elide: Text.ElideMiddle
                                            font.family: Ui.font
                                            font.pixelSize: Ui.small
                                            color: tile.sel ? Ui.background : Ui.foreground
                                        }
                                    }
                                }

                                MouseArea {
                                    anchors.fill: parent
                                    onClicked: { if (root.naming) root.cancelName(); grid.currentIndex = tile.index; }
                                    onDoubleClicked: { grid.currentIndex = tile.index; root.startApply(); }
                                }
                            }

                            Text {
                                anchors.centerIn: parent
                                visible: root.items.length === 0 && !listProc.running && !themesProc.running
                                text: root.view === "walls" ? "no wallpapers, press i or drop images here" : "no saved themes yet"
                                font.family: Ui.font
                                font.pixelSize: Ui.fontSize
                                color: Ui.muted
                            }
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
                            visible: root.view !== "apps"
                            color: root.preview ? root.preview.colors.background : Ui.surface
                            border.width: Ui.border
                            border.color: Ui.muted

                            Image {
                                id: previewPicture
                                anchors.fill: parent
                                anchors.margins: 1
                                source: root.previewImage
                                fillMode: Image.PreserveAspectFit
                                asynchronous: true
                            }

                            CropView {
                                id: cropView
                                anchors.centerIn: previewPicture
                                width: previewPicture.paintedWidth
                                height: previewPicture.paintedHeight
                                visible: previewPicture.status === Image.Ready && croppable
                                screenRatio: win.screen ? win.screen.width / win.screen.height : 0
                                position: root.crop
                                onMoved: p => root.setCrop(p)
                            }
                        }

                        Text {
                            Layout.fillWidth: true
                            text: root.app ? root.app.label : root.selected ? root.selected.name : ""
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

                                Row {
                                    spacing: 10
                                    Text {
                                        text: "foreground"
                                        font.family: Ui.font
                                        font.pixelSize: Ui.fontSize
                                        color: root.preview ? root.preview.colors.foreground : "transparent"
                                    }
                                    Text {
                                        text: "muted"
                                        font.family: Ui.font
                                        font.pixelSize: Ui.fontSize
                                        color: root.preview ? root.preview.colors.muted : "transparent"
                                    }
                                    Text {
                                        text: "accent"
                                        font.family: Ui.font
                                        font.pixelSize: Ui.fontSize
                                        color: root.accent || "transparent"
                                    }
                                }

                                Repeater {
                                    model: 2
                                    delegate: Row {
                                        id: swatchRow
                                        required property int index
                                        Repeater {
                                            model: 8
                                            delegate: Rectangle {
                                                required property int index
                                                width: sample.width / 8
                                                height: 22
                                                color: root.preview ? root.preview.colors["color" + (index + swatchRow.index * 8)] : "transparent"
                                            }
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
                            Layout.fillWidth: true
                            visible: root.app !== null && root.app.target !== ""
                            text: root.app ? root.app.target : ""
                            wrapMode: Text.WrapAnywhere
                            font.family: Ui.font
                            font.pixelSize: Ui.small
                            color: Ui.muted
                        }

                        Text {
                            Layout.fillWidth: true
                            visible: root.app !== null && root.app.note !== ""
                            text: root.app ? root.app.note : ""
                            wrapMode: Text.WordWrap
                            font.family: Ui.font
                            font.pixelSize: Ui.small
                            color: Ui.foreground
                        }

                        Repeater {
                            model: root.app ? root.app.needs : []
                            delegate: Rectangle {
                                id: step
                                required property string modelData
                                Layout.fillWidth: true
                                Layout.preferredHeight: stepText.implicitHeight + 16
                                color: Ui.surface
                                border.width: Ui.border
                                border.color: Ui.accent

                                Text {
                                    id: stepText
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.verticalCenter: parent.verticalCenter
                                    anchors.margins: 8
                                    text: "to do: " + step.modelData
                                    wrapMode: Text.WordWrap
                                    font.family: Ui.font
                                    font.pixelSize: Ui.small
                                    color: Ui.foreground
                                }
                            }
                        }

                        Text {
                            visible: root.view === "walls" && root.accents.length > 1
                            text: "accent"
                            font.family: Ui.font
                            font.pixelSize: Ui.small
                            color: Ui.muted
                        }

                        Flow {
                            Layout.fillWidth: true
                            visible: root.view === "walls" && root.accents.length > 1
                            spacing: 6

                            Repeater {
                                model: root.view === "walls" ? root.accents : []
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

                        Rectangle {
                            Layout.fillWidth: true
                            Layout.preferredHeight: 30
                            visible: root.naming
                            color: Ui.surface
                            border.width: Ui.border
                            border.color: Ui.accent

                            TextInput {
                                id: nameInput
                                anchors.fill: parent
                                anchors.leftMargin: 8
                                anchors.rightMargin: 8
                                verticalAlignment: TextInput.AlignVCenter
                                font.family: Ui.font
                                font.pixelSize: Ui.fontSize
                                color: Ui.foreground
                                selectionColor: Ui.foreground
                                selectedTextColor: Ui.background
                                clip: true
                                Keys.onReturnPressed: root.finishApply()
                                Keys.onEnterPressed: root.finishApply()
                                Keys.onEscapePressed: root.cancelName()
                            }
                        }

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 6

                            Button {
                                visible: root.view === "walls"
                                text: "dark"
                                active: !root.light
                                onClicked: root.setLight(false)
                            }
                            Button {
                                visible: root.view === "walls"
                                text: "light"
                                active: root.light
                                onClicked: root.setLight(true)
                            }
                            Button {
                                visible: root.view === "themes"
                                text: root.selected && root.pendingDelete === root.selected.slug ? "sure?" : "delete"
                                onClicked: root.askDelete()
                            }
                            Item { Layout.fillWidth: true }
                            Button {
                                text: "?"
                                active: root.help
                                onClicked: root.help = !root.help
                            }
                            Button {
                                visible: root.view !== "apps"
                                text: "import"
                                onClicked: if (!pickProc.running) { root.say("choose images"); pickProc.running = true; }
                            }
                            Button {
                                visible: root.view === "apps"
                                text: root.app && root.app.enabled ? "turn off" : "turn on"
                                onClicked: root.toggleApp(root.appIndex)
                            }
                            Button {
                                visible: root.view !== "apps"
                                text: root.busy ? "..." : root.naming ? "save" : "apply"
                                active: root.naming
                                onClicked: root.naming ? root.finishApply() : root.startApply()
                            }
                        }

                        Text {
                            Layout.fillWidth: true
                            text: root.status ? "> " + root.status : ""
                            wrapMode: Text.Wrap
                            maximumLineCount: 4
                            elide: Text.ElideRight
                            font.family: Ui.font
                            font.pixelSize: Ui.small
                            color: root.status.startsWith("errors") || root.status.includes("failed") ? Ui.red : Ui.muted
                        }
                    }
                }
            }
        }

        Rectangle {
            anchors.fill: parent
            visible: root.choosing
            color: Qt.rgba(0, 0, 0, 0.55)

            MouseArea { anchors.fill: parent }

            Frame {
                anchors.centerIn: parent
                width: 460
                height: offerCol.implicitHeight + 2 * padding + Ui.shadow + 2 * Ui.border
                padding: 20

                ColumnLayout {
                    id: offerCol
                    anchors.left: parent.left
                    anchors.right: parent.right
                    spacing: Ui.gap

                    Text {
                        text: "apps to theme"
                        font.family: Ui.font
                        font.pixelSize: Ui.fontSize
                        font.bold: true
                        color: Ui.accent
                    }

                    Text {
                        Layout.fillWidth: true
                        text: "Iris edits the config of the apps you leave on. Turning one off later in the apps tab puts your old config back."
                        wrapMode: Text.WordWrap
                        font.family: Ui.font
                        font.pixelSize: Ui.small
                        color: Ui.foreground
                    }

                    ListView {
                        Layout.fillWidth: true
                        Layout.preferredHeight: Math.max(34, Math.min(contentHeight, win.height - 240))
                        clip: true
                        spacing: 4
                        model: root.offers.length
                        currentIndex: root.offerIndex
                        onCurrentIndexChanged: positionViewAtIndex(currentIndex, ListView.Contain)
                        highlightFollowsCurrentItem: false
                        keyNavigationEnabled: false
                        boundsBehavior: Flickable.StopAtBounds

                        delegate: Rectangle {
                            id: offerRow
                            required property int index
                            readonly property var info: root.offers[index] ?? ({})
                            readonly property bool sel: index === root.offerIndex
                            width: ListView.view.width
                            height: 34
                            color: sel ? Ui.surface : "transparent"
                            border.width: Ui.border
                            border.color: sel ? Ui.accent : Ui.muted

                            Text {
                                anchors.left: parent.left
                                anchors.leftMargin: 10
                                anchors.right: offerSwitch.left
                                anchors.rightMargin: 10
                                anchors.verticalCenter: parent.verticalCenter
                                text: offerRow.info.label ?? ""
                                elide: Text.ElideRight
                                font.family: Ui.font
                                font.pixelSize: Ui.fontSize
                                color: Ui.foreground
                            }

                            Switch {
                                id: offerSwitch
                                anchors.right: parent.right
                                anchors.rightMargin: 8
                                anchors.verticalCenter: parent.verticalCenter
                                on: offerRow.info.on ?? false
                            }

                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: { root.offerIndex = offerRow.index; root.toggleOffer(offerRow.index); }
                            }
                        }
                    }

                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 6

                        Button {
                            text: root.offers.every(o => o.on) ? "none" : "all"
                            onClicked: root.toggleAllOffers()
                        }
                        Item { Layout.fillWidth: true }
                        Button {
                            text: "cancel"
                            onClicked: root.cancelOffers()
                        }
                        Button {
                            text: "apply"
                            active: true
                            onClicked: root.confirmOffers()
                        }
                    }

                    Text {
                        text: "space on / off   a all / none   enter apply   esc cancel"
                        font.family: Ui.font
                        font.pixelSize: Ui.small
                        color: Ui.muted
                    }
                }
            }
        }

        Rectangle {
            anchors.fill: parent
            visible: root.help
            color: Qt.rgba(0, 0, 0, 0.55)

            MouseArea {
                anchors.fill: parent
                onClicked: root.help = false
            }

            Frame {
                anchors.centerIn: parent
                width: helpCol.implicitWidth + 2 * padding + Ui.shadow + 2 * Ui.border
                height: helpCol.implicitHeight + 2 * padding + Ui.shadow + 2 * Ui.border
                padding: 20

                MouseArea { anchors.fill: parent }

                Column {
                    id: helpCol
                    spacing: 8

                    Text {
                        text: "keybinds"
                        font.family: Ui.font
                        font.pixelSize: Ui.fontSize
                        font.bold: true
                        color: Ui.accent
                        bottomPadding: 6
                    }

                    Repeater {
                        model: root.binds
                        delegate: Row {
                            required property var modelData
                            spacing: 16

                            Rectangle {
                                width: 190
                                height: 24
                                color: Ui.surface
                                border.width: Ui.border
                                border.color: Ui.muted

                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    anchors.left: parent.left
                                    anchors.leftMargin: 8
                                    text: modelData[0]
                                    font.family: Ui.font
                                    font.pixelSize: Ui.small
                                    color: Ui.foreground
                                }
                            }

                            Text {
                                anchors.verticalCenter: parent.verticalCenter
                                text: modelData[1]
                                font.family: Ui.font
                                font.pixelSize: Ui.fontSize
                                color: Ui.foreground
                            }
                        }
                    }

                    Text {
                        text: "? or esc to close"
                        font.family: Ui.font
                        font.pixelSize: Ui.small
                        color: Ui.muted
                        topPadding: 6
                    }
                }
            }
        }
    }
}
