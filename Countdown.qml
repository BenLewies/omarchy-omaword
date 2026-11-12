import QtQuick
import QtQuick.Effects
import Quickshell.Io
import Quickshell
import Quickshell.Wayland

PanelWindow {
    id: root
    property string countdown: "5:00"
    property bool recording: false
    property var overlay: null
    readonly property var targetScreen: overlay ? Quickshell.screens.find(s => s.name === overlay.screen) || null : null
    screen: targetScreen
    visible: recording && overlay !== null && targetScreen !== null
    color: "transparent"
    implicitWidth: 240
    implicitHeight: 58
    anchors { top: true; left: true }
    margins {
        left: overlay ? Math.max(0, Math.round(overlay.x + overlay.width / 2 - root.implicitWidth / 2)) : 0
        top: overlay ? Math.max(0, Math.round(overlay.y - root.implicitHeight - 8)) : 0
    }
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "omaword-countdown"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    mask: Region {}
    // The same daemon audio frames used by VoxType's equaliser.
    property bool audioEnabled: true
    property real audioLevel: 0
    property var history: Array(32).fill(0)
    function acceptFrame(data) {
        try {
            const frame = JSON.parse(data)
            if (typeof frame.peak === "number" && typeof frame.rms === "number")
                audioLevel = Math.min(1, Math.max(0, Math.max(frame.rms * 10, frame.peak * 3)))
            else if (frame.status === "disconnected") audioLevel = 0
        } catch (e) {}
    }
    onRecordingChanged: {
        audioLevel = 0
        history = Array(32).fill(0)
    }
    Process {
        id: audioBridge
        command: ["voxtype-audio-bridge"]
        running: root.recording && root.audioEnabled
        stdout: SplitParser { onRead: data => root.acceptFrame(data) }
        onExited: if (root.recording && root.audioEnabled) reconnect.restart()
    }
    Timer {
        id: reconnect
        interval: 1000
        onTriggered: if (root.recording && root.audioEnabled) audioBridge.running = true
    }
    Timer {
        interval: 33
        repeat: true
        running: root.visible
        onTriggered: {
            const values = root.history.slice(1)
            values.push(root.audioLevel)
            root.history = values
            root.audioLevel *= 0.94
        }
    }
    Item {
        id: digits
        anchors.centerIn: parent
        width: glyphMask.implicitWidth
        height: 54
        // A subtle outline and dim fill keep every digit legible in pauses.
        Text {
            anchors.centerIn: parent
            textFormat: Text.PlainText
            text: root.countdown
            font.family: glyphMask.font.family
            font.pixelSize: glyphMask.font.pixelSize
            font.bold: true
            color: "#28ffffff"
            style: Text.Outline
            styleColor: "#70000000"
        }
        Item {
            id: equaliserFill
            anchors.fill: parent
            Repeater {
                model: 32
                Rectangle {
                    required property int index
                    width: Math.max(1, digits.width / 32 - 1)
                    x: index * digits.width / 32
                    height: 3 + root.history[index] * (digits.height - 3)
                    y: (digits.height - height) / 2
                    radius: width / 2
                    color: "#9ddbd3"
                }
            }
        }
        Text {
            id: glyphMask
            anchors.fill: parent
            textFormat: Text.PlainText
            text: root.countdown
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
            font.family: "sans-serif"
            font.pixelSize: 40
            font.bold: true
            color: "white"
        }
        ShaderEffectSource {
            id: equaliserTexture
            sourceItem: equaliserFill
            hideSource: true
            live: true
            visible: false
        }
        ShaderEffectSource {
            id: glyphTexture
            sourceItem: glyphMask
            hideSource: true
            live: true
            visible: false
        }
        MultiEffect {
            anchors.fill: parent
            source: equaliserTexture
            maskEnabled: true
            maskSource: glyphTexture
            maskThresholdMin: 0.1
            maskSpreadAtMin: 0.1
            opacity: 0.85
        }
    }
}
