import QtQuick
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
    property var palettes: ({})
    property var preview: null
    property int accentIndex: 0
    property bool light: false
    property bool mock: true
    property bool ready: false
    property string currentWall: ""
    property string status: "press ? for keybinds"
    property bool help: false
    property bool busy: false
    property bool naming: false
    property bool renaming: false
    property bool searching: false
    property string query: ""
    property var pending: null
    property var offers: []
    property int offerIndex: 0
    readonly property bool choosing: offers.length > 0
    property string pendingDelete: ""
    property var picked: ({ walls: "", themes: "", apps: "" })
    property var groups: ({})

    readonly property var binds: [
        ["\u2190 \u2191 \u2193 \u2192  h j k l", "move"],
        ["tab", "wallpapers / themes / apps"],
        ["/", "search"],
        ["enter", "apply, naming a new theme first"],
        ["space", "show / hide the sample desktop"],
        ["space  enter", "turn an app on / off"],
        ["m", "dark / light"],
        ["a  A", "next / previous accent"],
        ["drag  shift + move", "move the crop"],
        ["c", "center the crop"],
        ["i", "import images"],
        ["drop files", "import images"],
        ["e", "rename theme"],
        ["x  del", "delete theme, press twice"],
        ["r", "rescan"],
        ["?", "keybinds"],
        ["esc  q", "close"]
    ]

    readonly property var appRows: {
        const rows = apps.map(a => Object.assign({ group: groups[a.name] ?? groupOf(a) }, a));
        return [].concat(...[0, 1, 2, 3].map(g => rows.filter(a => a.group === g)));
    }
    readonly property var all: view === "themes" ? saved : view === "walls" ? walls : appRows
    readonly property var items: query.trim() ? all.filter(matches) : all
    readonly property int index: Math.max(0, items.findIndex(i => keyOf(i) === picked[view]))
    readonly property var selected: items[index] ?? null
    readonly property string selectedKey: selected ? view + ":" + keyOf(selected) : ""
    readonly property var app: view === "apps" ? selected : null
    readonly property var accents: preview ? preview.accents : []
    readonly property string accent: accents[Math.min(accentIndex, accents.length - 1)] ?? ""

    onSelectedKeyChanged: updatePreview()

    function keyOf(item) { return item.slug ?? item.path ?? item.name; }
    function matches(item) {
        const name = (item.label ?? item.name).toLowerCase();
        return query.trim().toLowerCase().split(/\s+/).every(word => name.includes(word));
    }
    function applied(item) { return item.current ?? item.path === currentWall; }

    function select(i) {
        if (!items[i]) return;
        if (naming) cancelName();
        pick(view, keyOf(items[i]));
    }

    function pick(where, key) { picked = Object.assign({}, picked, { [where]: key }); }
    function groupOf(a) { return !a.installed ? 3 : !a.enabled ? 2 : a.needs.length ? 0 : 1; }
    function regroup() { groups = apps.reduce((all, a) => Object.assign(all, { [a.name]: groupOf(a) }), {}); }

    property var wallCrops: ({})
    property var themeCrops: ({})
    readonly property real crop: !selected || app ? 0.5 : (view === "themes" ? themeCrops[selected.slug] : wallCrops[selected.path]) ?? selected.crop ?? 0.5
    readonly property var screenArgs: win.screen ? ["--screen", win.screen.width + "x" + win.screen.height] : []

    function setCrop(v) {
        if (!selected || app || busy) return;
        const key = view === "themes" ? selected.slug : selected.path;
        const next = Object.assign({}, view === "themes" ? themeCrops : wallCrops);
        next[key] = Math.round(Math.max(0, Math.min(1, v)) * 1000) / 1000;
        if (view === "themes") themeCrops = next;
        else wallCrops = next;
    }

    function moveCrop(dx, dy) {
        if (!selected) return;
        if (!stage.croppable) say("fits the screen, nothing to crop");
        else if (stage.vertical ? dy : dx) setCrop(crop + 0.05 * (stage.vertical ? dy : dx));
    }

    function say(text) { status = text; }
    function refreshWalls() { if (!listProc.running) listProc.running = true; }
    function refreshThemes() { if (!themesProc.running) themesProc.running = true; }

    function refreshApps() { if (!appsProc.running) appsProc.running = true; }

    function paletteKey() { return selected.path + (light ? " light" : " dark"); }

    function updatePreview() {
        if (pendingDelete) say("");
        pendingDelete = "";
        extractTimer.stop();
        if (!selected || app) {
            preview = null;
        } else if (view === "themes") {
            showPalette({ mode: selected.mode, colors: selected.colors, accents: [selected.colors.accent] });
        } else if (palettes[paletteKey()]) {
            showPalette(palettes[paletteKey()]);
        } else {
            extractTimer.restart();
        }
    }

    function showPalette(p) {
        if (p === preview) return;
        preview = p;
        accentIndex = 0;
    }

    function setView(v) {
        if (naming || v === view) return;
        if (v === "apps") regroup();
        endSearch();
        view = v;
        appear.restart();
    }

    function startSearch() {
        searching = true;
        searchInput.forceActiveFocus();
    }

    function keepSearch() {
        if (!query.trim()) {
            endSearch();
            return;
        }
        select(index);
        keys.forceActiveFocus();
    }

    function endSearch() {
        query = "";
        searching = false;
        keys.forceActiveFocus();
    }

    function cycleView(step) {
        const order = ["walls", "themes", "apps"];
        setView(order[(order.indexOf(view) + step + order.length) % order.length]);
    }

    function toggleApp() {
        if (!app) return;
        const name = app.name, on = !app.enabled;
        toggles = toggles.concat([{ name: name, label: app.label, on: on }]);
        apps = apps.map(a => a.name === name ? Object.assign({}, a, { enabled: on }) : a);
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
        if (!selected || app || applyProc.running || pending) return;
        if (view === "themes") {
            prepare([bin, "apply", "--theme", selected.name, "--crop", crop, "--json"].concat(screenArgs), "applying " + selected.name);
            return;
        }
        naming = true;
        side.ask(stem(selected.name));
    }

    function startRename() {
        if (view !== "themes" || !selected || busy || renameProc.running) return;
        renaming = true;
        naming = true;
        side.ask(selected.name);
    }

    function finishName() {
        const name = side.typed.trim();
        if (!name || !selected) return;
        if (renaming) {
            renameProc.command = [bin, "rename", selected.name, name];
            cancelName();
            renameProc.running = true;
            return;
        }
        const args = [bin, "apply", selected.path, "--name", name, "--crop", crop, "--json"].concat(screenArgs);
        if (light) args.push("--light");
        if (accent && preview === palettes[paletteKey()]) args.push("--accent", accent);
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
        renaming = false;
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

    function importPick() {
        if (pickProc.running) return;
        say("choose images");
        pickProc.running = true;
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
                    root.currentWall = d.wallpaper ?? "";
                    if (!root.picked.walls) root.pick("walls", root.currentWall);
                } catch (e) {}
                root.ready = true;
                Qt.callLater(() => Ui.animate = true);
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
                    root.walls = JSON.parse(text);
                    if (listProc.select) root.pick("walls", listProc.select);
                    listProc.select = "";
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
        property string select: ""
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    root.saved = JSON.parse(text);
                    root.themeCrops = ({});
                    if (themesProc.select) root.pick("themes", themesProc.select);
                    themesProc.select = "";
                    if (!root.picked.themes) root.pick("themes", root.saved.find(t => t.current)?.slug ?? "");
                    if (root.view === "themes") root.updatePreview();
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
                    const first = !root.apps.length;
                    root.apps = JSON.parse(text);
                    if (first) root.regroup();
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
            if (!root.selected || root.view !== "walls") return;
            extractProc.running = false;
            extractProc.key = root.paletteKey();
            extractProc.command = [root.bin, "extract", root.selected.path, "--json"].concat(root.light ? ["--light"] : []);
            extractProc.running = true;
        }
    }

    Process {
        id: extractProc
        property string key: ""
        stdout: StdioCollector {
            onStreamFinished: {
                if (text === "") return;
                root.palettes[extractProc.key] = JSON.parse(text);
                if (root.view === "walls" && root.selected && root.paletteKey() === extractProc.key) root.updatePreview();
            }
        }
        onExited: code => {
            if (code === 1 && root.view === "walls" && root.selected && root.paletteKey() === key) root.preview = null;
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
                    root.endSearch();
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
        id: renameProc
        stdout: StdioCollector {
            onStreamFinished: {
                if (text.trim() === "") return;
                themesProc.select = text.trim();
                root.say("renamed");
                root.endSearch();
                root.refreshThemes();
            }
        }
        stderr: StdioCollector {
            onStreamFinished: if (text.trim() !== "") root.say(text.trim().replace(/^iris rename: /, ""))
        }
    }

    Process {
        id: removeProc
        onExited: root.refreshThemes()
    }

    FloatingWindow {
        id: win
        title: "iris"
        visible: root.ready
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
            anchors.margins: 14
            focus: true

            readonly property real ratio: win.screen ? win.screen.width / win.screen.height : 16 / 9
            readonly property int chrome: Ui.shadow + 2 * Ui.border
            readonly property int below: header.height + Ui.gap
            readonly property int room: height - below
            readonly property int inner: Math.max(160, Math.min(width - 300 - Ui.gap - chrome, (room - 110 - Ui.gap - chrome) * ratio))
            readonly property int leftWidth: inner + chrome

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
                if (root.naming) return;
                if (isHelp) root.help = true;
                else if (k === Qt.Key_Escape && root.searching) root.endSearch();
                else if (k === Qt.Key_Escape || k === Qt.Key_Q) Qt.quit();
                else if (k === Qt.Key_Slash || e.text === "/") root.startSearch();
                else if (k === Qt.Key_Tab) root.cycleView(1);
                else if (k === Qt.Key_Backtab) root.cycleView(-1);
                else if (root.view === "apps" && (k === Qt.Key_Space || k === Qt.Key_Return || k === Qt.Key_Enter)) root.toggleApp();
                else if (root.view === "apps" && (k === Qt.Key_K || k === Qt.Key_Up)) root.select(root.index - 1);
                else if (root.view === "apps" && (k === Qt.Key_J || k === Qt.Key_Down)) root.select(root.index + 1);
                else if (root.view === "apps" && [Qt.Key_H, Qt.Key_L, Qt.Key_Left, Qt.Key_Right].includes(k)) {}
                else if (k === Qt.Key_Return || k === Qt.Key_Enter) root.startApply();
                else if (shift && (k === Qt.Key_H || k === Qt.Key_Left)) root.moveCrop(-1, 0);
                else if (shift && (k === Qt.Key_L || k === Qt.Key_Right)) root.moveCrop(1, 0);
                else if (shift && (k === Qt.Key_K || k === Qt.Key_Up)) root.moveCrop(0, -1);
                else if (shift && (k === Qt.Key_J || k === Qt.Key_Down)) root.moveCrop(0, 1);
                else if (k === Qt.Key_C) root.setCrop(0.5);
                else if (k === Qt.Key_E) root.startRename();
                else if (k === Qt.Key_M) root.setLight(!root.light);
                else if (k === Qt.Key_A) root.cycleAccent(shift ? -1 : 1);
                else if (k === Qt.Key_I) root.importPick();
                else if (k === Qt.Key_Space) root.mock = !root.mock;
                else if (k === Qt.Key_R) { root.palettes = ({}); root.regroup(); root.refreshWalls(); root.refreshThemes(); root.refreshApps(); }
                else if (k === Qt.Key_Delete || k === Qt.Key_X) root.askDelete();
                else if (k === Qt.Key_H || k === Qt.Key_Left) strip.step(-1, 0);
                else if (k === Qt.Key_L || k === Qt.Key_Right) strip.step(1, 0);
                else if (k === Qt.Key_K || k === Qt.Key_Up) strip.step(0, -1);
                else if (k === Qt.Key_J || k === Qt.Key_Down) strip.step(0, 1);
                else return;
                e.accepted = true;
            }

            Item {
                id: header
                width: parent.width
                height: 32

                Row {
                    x: 2
                    spacing: 26
                    Repeater {
                        model: [["walls", "wallpapers"], ["themes", "themes"], ["apps", "apps"]]
                        delegate: Tab {
                            required property var modelData
                            text: modelData[1]
                            active: root.view === modelData[0]
                            onClicked: root.setView(modelData[0])
                        }
                    }
                }

                Row {
                    anchors.right: parent.right

                    Rectangle {
                        visible: root.searching
                        width: 220
                        height: 32
                        color: Ui.surface

                        TextInput {
                            id: searchInput
                            anchors.fill: parent
                            anchors.leftMargin: 10
                            anchors.rightMargin: 10
                            verticalAlignment: TextInput.AlignVCenter
                            font.family: Ui.font
                            font.pixelSize: Ui.fontSize
                            color: Ui.foreground
                            selectionColor: Ui.accent
                            selectedTextColor: Ui.background
                            clip: true
                            text: root.query
                            onTextEdited: root.query = text
                            Keys.onReturnPressed: root.keepSearch()
                            Keys.onEnterPressed: root.keepSearch()
                            Keys.onEscapePressed: root.endSearch()
                        }
                    }

                    Button {
                        visible: !root.searching
                        text: "search"
                        onClicked: root.startSearch()
                    }
                    Button {
                        visible: root.view === "walls"
                        text: "import"
                        onClicked: root.importPick()
                    }
                    Button {
                        text: "?"
                        onClicked: root.help = !root.help
                    }
                }
            }

            Item {
                id: left
                y: keys.below
                width: keys.leftWidth
                height: keys.room

                NumberAnimation {
                    id: appear
                    target: left
                    property: "opacity"
                    from: 0
                    to: 1
                    duration: Ui.slow
                }

                Frame {
                    id: stageFrame
                    width: parent.width
                    height: Math.round(keys.inner / keys.ratio) + keys.chrome
                    padding: 0
                    visible: root.view !== "apps"

                    Stage {
                        id: stage
                        anchors.fill: parent
                        thumb: root.selected?.thumb ?? ""
                        picture: (root.view === "themes" ? root.selected?.wallpaper : root.selected?.path) ?? ""
                        position: root.crop
                        colors: root.preview?.colors ?? null
                        accent: root.accent
                        mock: root.mock
                        onMoved: p => root.setCrop(p)
                    }

                    Label {
                        anchors.centerIn: parent
                        visible: !root.selected && !listProc.running && !themesProc.running
                        text: root.query ? "nothing matches" : root.view === "walls" ? "no wallpapers, press i or drop images here" : "no saved themes yet"
                        color: Ui.muted
                    }
                }

                Strip {
                    id: strip
                    anchors.top: stageFrame.bottom
                    anchors.topMargin: Ui.gap
                    anchors.bottom: parent.bottom
                    width: parent.width
                    visible: root.view !== "apps"
                    items: root.view === "apps" ? [] : root.items
                    index: root.index
                    themes: root.view === "themes"
                    onPicked: i => root.select(i)
                    onOpened: i => {
                        root.select(i);
                        root.startApply();
                    }
                }

                Frame {
                    anchors.fill: parent
                    padding: 6
                    visible: root.view === "apps"

                    AppList {
                        anchors.fill: parent
                        apps: root.appRows
                        index: root.app ? root.index : 0
                        onPicked: i => root.select(i)
                        onToggled: root.toggleApp()
                    }

                    Label {
                        anchors.centerIn: parent
                        visible: root.query !== "" && !root.items.length
                        text: "nothing matches"
                        color: Ui.muted
                    }
                }
            }

            Side {
                id: side
                iris: root
                anchors.left: left.right
                anchors.leftMargin: Ui.gap
                anchors.right: parent.right
                y: keys.below
                height: keys.room
            }
        }

        Offers {
            anchors.fill: parent
            iris: root
            room: win.height - 260
        }

        Help {
            anchors.fill: parent
            open: root.help
            binds: root.binds
            onDismissed: root.help = false
        }
    }
}
