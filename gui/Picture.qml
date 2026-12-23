import QtQuick

Image {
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
