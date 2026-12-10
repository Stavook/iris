import QtQuick

Item {
    id: frame
    default property alias content: body.data
    property int padding: 10

    Rectangle {
        x: Ui.shadow
        y: Ui.shadow
        width: frame.width - Ui.shadow
        height: frame.height - Ui.shadow
        color: Ui.shadowColor
    }

    Rectangle {
        width: frame.width - Ui.shadow
        height: frame.height - Ui.shadow
        color: Ui.background
        border.width: Ui.border
        border.color: Ui.accent

        Item {
            id: body
            anchors.fill: parent
            anchors.margins: Ui.border + frame.padding
        }
    }
}
