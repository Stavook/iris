import QtQuick
import Quickshell
import Quickshell.Wayland

ShellRoot {
    id: root

    readonly property string picture: Quickshell.env("IRIS_COVER") || ""
    property int waiting: Quickshell.screens.length

    function done() {
        waiting -= 1;
        if (waiting === 0) hold.start();
    }

    Timer {
        id: hold
        interval: 450
        onTriggered: {
            console.log("covered");
            leave.start();
        }
    }

    Timer {
        id: leave
        interval: 3000
        onTriggered: Qt.quit()
    }

    Variants {
        model: Quickshell.screens

        PanelWindow {
            id: win
            required property var modelData
            property bool counted: false

            screen: modelData
            WlrLayershell.namespace: "iris-cover"
            WlrLayershell.layer: WlrLayer.Background
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
            exclusionMode: ExclusionMode.Ignore
            anchors { top: true; bottom: true; left: true; right: true }
            mask: Region {}
            color: "transparent"

            Image {
                anchors.fill: parent
                source: root.picture ? "file://" + root.picture : ""
                fillMode: Image.PreserveAspectCrop
                smooth: true
                mipmap: true
                onStatusChanged: if (status === Image.Error) Qt.quit()
            }

            FrameAnimation {
                running: !win.counted && win.backingWindowVisible
                onTriggered: {
                    win.counted = true;
                    root.done();
                }
            }
        }
    }
}
