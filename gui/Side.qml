import QtQuick
import QtQuick.Layouts

Frame {
    id: side
    required property var iris
    readonly property var item: iris.app ? null : iris.selected
    readonly property var app: iris.app
    readonly property string typed: input.text

    function ask(text) {
        input.text = text;
        input.selectAll();
        input.forceActiveFocus();
    }

    padding: 16

    component Heading: Label {
        color: Ui.muted
        font.pixelSize: Ui.small
        Layout.topMargin: 12
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: 8

        Label {
            Layout.fillWidth: true
            text: side.app ? side.app.label ?? "" : side.item ? (side.iris.applied(side.item) ? "* " : "") + side.item.name : ""
            elide: Text.ElideMiddle
            font.pixelSize: Ui.big
        }

        Label {
            Layout.fillWidth: true
            visible: !!side.app && side.app.target !== ""
            text: side.app?.target ?? ""
            wrapMode: Text.WrapAnywhere
            font.pixelSize: Ui.small
            color: Ui.muted
        }

        Label {
            Layout.fillWidth: true
            visible: !!side.app && side.app.note !== ""
            text: side.app?.note ?? ""
            wrapMode: Text.WordWrap
            font.pixelSize: Ui.small
        }

        Repeater {
            model: side.app ? side.app.needs : []
            delegate: Rectangle {
                required property string modelData
                Layout.fillWidth: true
                Layout.preferredHeight: need.implicitHeight + 20
                color: Ui.surface

                Label {
                    id: need
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.margins: 10
                    text: "to do: " + parent.modelData
                    wrapMode: Text.WordWrap
                    font.pixelSize: Ui.small
                }
            }
        }

        Row {
            visible: side.iris.view === "walls" && !!side.item
            spacing: 22

            Tab {
                text: "dark"
                active: !side.iris.light
                onClicked: side.iris.setLight(false)
            }
            Tab {
                text: "light"
                active: side.iris.light
                onClicked: side.iris.setLight(true)
            }
        }

        Heading {
            visible: accents.visible
            text: "accent"
        }

        Flow {
            id: accents
            Layout.fillWidth: true
            visible: side.iris.view === "walls" && side.iris.accents.length > 1
            spacing: 6

            Repeater {
                model: side.iris.view === "walls" ? side.iris.accents : []
                delegate: Item {
                    id: choice
                    required property string modelData
                    required property int index
                    width: 38
                    height: 32

                    Rectangle {
                        width: parent.width
                        height: 26
                        color: choice.modelData
                    }

                    Rectangle {
                        anchors.bottom: parent.bottom
                        anchors.horizontalCenter: parent.horizontalCenter
                        width: choice.index === side.iris.accentIndex ? parent.width : 0
                        height: 3
                        color: Ui.foreground
                        Behavior on width { NumberAnimation { duration: Ui.quick } }
                    }

                    MouseArea {
                        anchors.fill: parent
                        cursorShape: Qt.PointingHandCursor
                        onClicked: side.iris.accentIndex = choice.index
                    }
                }
            }
        }

        Heading {
            visible: colors.visible
            text: "colors"
        }

        Grid {
            id: colors
            Layout.fillWidth: true
            visible: !side.app && !!side.iris.preview
            columns: 8

            Repeater {
                model: 16
                delegate: Rectangle {
                    required property int index
                    width: colors.width / 8
                    height: 26
                    color: side.iris.preview?.colors["color" + index] ?? "transparent"
                    Behavior on color { ColorAnimation { duration: Ui.slow } }
                }
            }
        }

        Item { Layout.fillHeight: true }

        Label {
            visible: side.iris.naming
            text: side.iris.renaming ? "rename theme" : "save theme as"
            font.pixelSize: Ui.small
            color: Ui.muted
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 34
            visible: side.iris.naming
            color: Ui.surface

            TextInput {
                id: input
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
                Keys.onReturnPressed: side.iris.finishName()
                Keys.onEnterPressed: side.iris.finishName()
                Keys.onEscapePressed: side.iris.cancelName()
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 6

            Button {
                visible: side.iris.naming
                text: "cancel"
                onClicked: side.iris.cancelName()
            }
            Button {
                visible: side.iris.view === "themes" && !!side.item && !side.iris.naming
                text: "rename"
                onClicked: side.iris.startRename()
            }
            Button {
                visible: side.iris.view === "themes" && !!side.item && !side.iris.naming
                text: side.iris.pendingDelete !== "" ? "sure?" : "delete"
                onClicked: side.iris.askDelete()
            }
            Button {
                Layout.fillWidth: true
                visible: !!side.app || !!side.item
                primary: true
                text: side.app ? (side.app.enabled ? "turn off" : "turn on")
                    : side.iris.busy ? "applying" : side.iris.naming ? "save" : "apply"
                onClicked: {
                    if (side.app) side.iris.toggleApp();
                    else if (side.iris.naming) side.iris.finishName();
                    else side.iris.startApply();
                }
            }
        }

        Label {
            Layout.fillWidth: true
            text: side.iris.status
            wrapMode: Text.Wrap
            maximumLineCount: 4
            font.pixelSize: Ui.small
            color: text.startsWith("errors") || text.includes("failed") ? Ui.red : Ui.muted
        }
    }
}
