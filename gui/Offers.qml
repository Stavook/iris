import QtQuick
import QtQuick.Layouts

Dialog {
    id: dialog
    required property var iris
    property int room: 400
    open: iris.choosing
    innerWidth: 420
    innerHeight: column.implicitHeight

    ColumnLayout {
        id: column
        width: dialog.innerWidth
        spacing: Ui.gap

        Label {
            text: "apps to theme"
            color: Ui.accent
        }

        Label {
            Layout.fillWidth: true
            text: "Iris edits the config of the apps you leave on. Turning one off later in the apps tab puts your old config back."
            wrapMode: Text.WordWrap
            font.pixelSize: Ui.small
        }

        ListView {
            Layout.fillWidth: true
            Layout.preferredHeight: Math.max(36, Math.min(contentHeight, dialog.room))
            clip: true
            model: dialog.iris.offers.length
            currentIndex: dialog.iris.offerIndex
            highlightMoveDuration: Ui.quick
            highlightMoveVelocity: -1
            keyNavigationEnabled: false
            boundsBehavior: Flickable.StopAtBounds

            delegate: Rectangle {
                id: row
                required property int index
                readonly property var info: dialog.iris.offers[index] ?? ({})
                width: ListView.view.width
                height: 36
                color: index === dialog.iris.offerIndex ? Ui.surface : "transparent"

                Label {
                    anchors.left: parent.left
                    anchors.leftMargin: 10
                    anchors.right: toggle.left
                    anchors.rightMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    text: row.info.label ?? ""
                }

                Switch {
                    id: toggle
                    anchors.right: parent.right
                    anchors.rightMargin: 10
                    anchors.verticalCenter: parent.verticalCenter
                    on: row.info.on ?? false
                }

                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    onClicked: {
                        dialog.iris.offerIndex = row.index;
                        dialog.iris.toggleOffer(row.index);
                    }
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: 6

            Button {
                text: dialog.iris.offers.every(o => o.on) ? "none" : "all"
                onClicked: dialog.iris.toggleAllOffers()
            }
            Item { Layout.fillWidth: true }
            Button {
                text: "cancel"
                onClicked: dialog.iris.cancelOffers()
            }
            Button {
                text: "apply"
                primary: true
                onClicked: dialog.iris.confirmOffers()
            }
        }
    }
}
