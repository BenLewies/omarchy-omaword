import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Hyprland
import Quickshell.Wayland
import qs.Commons as Commons

// A passive surface: it never takes focus or intercepts dictated text.
PanelWindow {
    id: root
    property bool processing: false
    property bool recording: false
    property string countdown: "5:00"
    property bool audioEnabled: true
    property real audioLevel: 0
    property var history: Array(22).fill(0)
    readonly property bool active: recording || processing
    readonly property string title: strings.t(recording ? "recording.title" : "transcription.title")
    property var overlay: null
    property var targetScreen: null
    property real phase: 0
    property real scanPhase: 0
    readonly property var heights: [12, 23, 38, 28, 51, 66, 42, 58, 31, 74, 49, 62, 34, 54, 70, 43, 59, 29, 46, 35, 22, 14]
    readonly property bool moving: processing && !recording && visible && !Commons.Style.reduceMotion

    function acceptFrame(data) {
        try {
            const frame = JSON.parse(data)
            if (typeof frame.peak === "number" && Number.isFinite(frame.peak)
                && typeof frame.rms === "number" && Number.isFinite(frame.rms))
                audioLevel = Math.min(1, Math.max(0, frame.rms * 10, frame.peak * 3))
            else if (frame.status === "disconnected") audioLevel = 0
        } catch (e) {}
    }
    onRecordingChanged: {
        audioLevel = 0
        history = Array(22).fill(0)
        if (!recording) reconnect.stop()
    }
    Process {
        id: audioBridge
        command: ["voxtype-audio-bridge"]
        running: root.recording && root.audioEnabled
        stdout: SplitParser { onRead: data => root.acceptFrame(data) }
        onExited: {
            root.audioLevel = 0
            if (root.recording && root.audioEnabled) reconnect.restart()
        }
    }
    Timer {
        id: reconnect
        interval: 1000
        onTriggered: audioBridge.running = Qt.binding(function() { return root.recording && root.audioEnabled })
    }
    Timer {
        interval: 33
        repeat: true
        running: root.recording && root.visible && !Commons.Style.reduceMotion
        onTriggered: {
            const samples = root.history.slice(1)
            samples.push(root.audioLevel)
            root.history = samples
            root.audioLevel *= 0.94
        }
    }

    function chooseScreen() {
        const name = overlay ? overlay.screen : Hyprland.focusedMonitor ? Hyprland.focusedMonitor.name : ""
        return Quickshell.screens.find(s => s.name === name) || Quickshell.screens[0] || null
    }
    onActiveChanged: {
        if (active) {
            targetScreen = chooseScreen()
            phase = 0
            scanPhase = 0
        }
    }
    Component.onCompleted: if (active) targetScreen = chooseScreen()
    Connections {
        target: Quickshell
        function onScreensChanged() {
            if (Quickshell.screens.indexOf(root.targetScreen) < 0)
                root.targetScreen = root.active ? root.chooseScreen() : null
        }
    }

    screen: targetScreen
    visible: targetScreen !== null && (active || surface.opacity > 0)
    color: "transparent"
    implicitWidth: Math.min(Commons.Style.space(340), targetScreen ? targetScreen.width : Commons.Style.space(340))
    implicitHeight: Commons.Style.space(204)
    anchors { top: true; left: true }
    margins {
        left: {
            const width = root.targetScreen ? root.targetScreen.width : root.implicitWidth
            const center = root.overlay && root.targetScreen && root.overlay.screen === root.targetScreen.name
                ? root.overlay.x + root.overlay.width / 2 : width / 2
            return Math.max(0, Math.min(width - root.implicitWidth, Math.round(center - root.implicitWidth / 2)))
        }
        top: {
            const height = root.targetScreen ? root.targetScreen.height : root.implicitHeight
            const y = root.overlay && root.targetScreen && root.overlay.screen === root.targetScreen.name
                ? root.overlay.y - root.implicitHeight + Commons.Style.space(48)
                : height - root.implicitHeight - Commons.Style.space(64)
            return Math.max(0, Math.min(height - root.implicitHeight, Math.round(y)))
        }
    }
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "omaword-transcription"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    mask: Region {}

    Commons.Translations { id: strings; directory: Qt.resolvedUrl("i18n") }
    NumberAnimation on phase {
        from: 0; to: Math.PI * 2
        duration: Commons.Style.duration(1650)
        loops: Animation.Infinite
        running: root.moving
    }
    NumberAnimation on scanPhase {
        from: 0; to: 1
        duration: Commons.Style.duration(2800)
        loops: Animation.Infinite
        running: root.moving
    }

    Rectangle {
        id: surface
        anchors.fill: parent
        anchors.margins: Commons.Style.space(2)
        radius: Commons.Style.cornerRadius
        color: Commons.Color.popups.background
        border.width: 1
        border.color: Commons.Color.popups.border
        opacity: root.active ? 1 : 0
        scale: root.active ? 1 : 0.97
        Behavior on opacity {
            NumberAnimation { duration: Commons.Style.duration(root.active ? 180 : 120); easing.type: Easing.OutCubic }
        }
        Behavior on scale {
            NumberAnimation { duration: Commons.Style.duration(root.active ? 180 : 120); easing.type: Easing.OutCubic }
        }
        Accessible.role: Accessible.Indicator
        Accessible.name: root.title
        Accessible.description: root.recording ? strings.t("recording.remaining").arg(root.countdown) : strings.t("transcription.stopped")

        Rectangle {
            x: Commons.Style.space(24); y: 0
            width: Commons.Style.space(28); height: Commons.Style.space(3)
            color: Commons.Color.accent
        }
        Item {
            id: content
            anchors.fill: parent
            anchors.margins: Commons.Style.space(22)
            Text {
                anchors.top: parent.top
                anchors.left: parent.left
                textFormat: Text.PlainText
                text: strings.t("transcription.mode")
                color: Commons.Color.muted
                font.family: Commons.Style.font.family
                font.pixelSize: Commons.Style.font.bodySmall
                font.letterSpacing: 1
            }
            Text {
                anchors.top: parent.top
                anchors.right: parent.right
                textFormat: Text.PlainText
                text: strings.t(root.recording ? "recording.status" : "transcription.processing")
                color: Commons.Color.muted
                font.family: Commons.Style.font.family
                font.pixelSize: Commons.Style.font.bodySmall
                font.letterSpacing: 1
            }
            Item {
                id: signal
                anchors.left: parent.left; anchors.right: parent.right
                y: Commons.Style.space(21)
                height: Commons.Style.space(84)
                clip: true
                Rectangle {
                    anchors.verticalCenter: parent.verticalCenter
                    width: parent.width; height: 1
                    color: Commons.Util.alpha(Commons.Color.popups.text, 0.13)
                }
                Repeater {
                    model: root.heights.length
                    Rectangle {
                        required property int index
                        objectName: "voice-bar-" + index
                        readonly property real pulse: root.recording ? root.history[index] : root.moving ? (Math.sin(root.phase - index * 0.33) + 1) / 2 : 0.55
                        width: Commons.Style.space(5)
                        height: Commons.Style.spaceReal(root.recording ? 3 + pulse * root.heights[index] : root.heights[index] * (0.3 + pulse * 0.7))
                        x: (signal.width - Commons.Style.spaceReal(215)) / 2 + index * Commons.Style.spaceReal(10)
                        y: (signal.height - height) / 2 + (root.moving ? Math.sin(root.phase * 2 - index * 0.33) * Commons.Style.spaceReal(6) : 0)
                        color: index % 3 === 2 ? Commons.Color.accent : Commons.Color.popups.text
                        opacity: 0.55 + pulse * 0.45
                        transform: Matrix4x4 {
                            matrix: Qt.matrix4x4(1, -0.249, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1)
                        }
                    }
                }
                Rectangle {
                    visible: root.processing && !root.recording && !Commons.Style.reduceMotion
                    x: -width + root.scanPhase * (signal.width + width)
                    width: Commons.Style.space(30); height: parent.height
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: Commons.Util.alpha(Commons.Color.accent, 0) }
                        GradientStop { position: 0.5; color: Commons.Util.alpha(Commons.Color.accent, 0.16) }
                        GradientStop { position: 1; color: Commons.Util.alpha(Commons.Color.accent, 0) }
                    }
                }
            }
            Text {
                objectName: "dictation-title"
                anchors.left: parent.left
                anchors.bottom: subtitle.top
                anchors.bottomMargin: Commons.Style.space(3)
                textFormat: Text.PlainText
                text: root.title
                color: Commons.Color.popups.text
                font.family: Commons.Style.font.family
                font.pixelSize: Commons.Style.font.heading
                font.weight: Font.Medium
            }
            Text {
                id: subtitle
                anchors.left: parent.left; anchors.bottom: parent.bottom
                textFormat: Text.PlainText
                text: strings.t(root.recording ? "recording.caption" : "transcription.stopped")
                color: Commons.Color.muted
                font.family: Commons.Style.font.family
                font.pixelSize: Commons.Style.font.body
            }
            Text {
                objectName: "dictation-countdown"
                anchors.right: parent.right; anchors.bottom: parent.bottom
                textFormat: Text.PlainText
                text: root.recording ? root.countdown : "↗"
                color: root.recording ? Commons.Color.accent : Commons.Color.muted
                font.family: Commons.Style.font.family
                font.pixelSize: Commons.Style.font.display
            }
        }
    }
}
