import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.Commons
import qs.Ui as Ui

Ui.Panel {
    id: root
    moduleName: "bjl.omaword"
    ipcTarget: "bjl.omaword"
    Transcription {
        id: dictationOverlay
        recording: root.recordingState === "recording"
        processing: root.recordingState === "transcribing"
        countdown: root.recordingClock
    }
    ShellIpc {
        target: "bjl.omaword.overlay"
        function status(): string {
            return JSON.stringify({state: root.recordingState,
                recording: dictationOverlay.recording, processing: dictationOverlay.processing,
                active: dictationOverlay.active, visible: dictationOverlay.visible,
                screen: dictationOverlay.targetScreen ? dictationOverlay.targetScreen.name : null,
                countdown: dictationOverlay.countdown, audioLevel: dictationOverlay.audioLevel})
        }
    }
    property string recordingState: "idle"
    property int recordingLimit: 60
    property int recordingRemaining: 60
    property string recordingMessage: ""
    readonly property string recordingClock: Math.floor(recordingRemaining / 60) + ":" + (recordingRemaining % 60 < 10 ? "0" : "") + (recordingRemaining % 60)
    Process {
        id: recordingMonitor
        command: ["python3", "-B", Qt.resolvedUrl("recording.py").toString().replace("file://", "")]
        running: true
        stdout: SplitParser {
            onRead: data => {
                try {
                    var status = JSON.parse(data)
                    root.recordingState = status.state
                    root.recordingLimit = status.limit
                    root.recordingRemaining = status.remaining
                    if (!durationField.activeFocus) durationField.text = String(status.limit)
                } catch (e) {}
            }
        }
        onExited: { root.recordingState = "unavailable"; monitorRetry.restart() }
    }
    Timer { id: monitorRetry; interval: 2000; onTriggered: recordingMonitor.running = true }
    Process {
        id: recordingSave
        stdout: StdioCollector {
            onStreamFinished: {
                try { root.recordingMessage = JSON.parse(text).message }
                catch (e) { root.recordingMessage = "Could not change the recording limit." }
            }
        }
    }
    Process {
        id: shortcutSetup
        command: ["omarchy-launch-terminal", "python3", "-B", Qt.resolvedUrl("setup_shortcuts.py").toString().replace("file://", "")]
        onExited: (exitCode) => {
            if (exitCode !== 0) root.message = "Could not open shortcut setup. Run setup_shortcuts.py in a terminal."
        }
    }
    property var rows: []
    property string revision: ""
    property string selected: ""
    property string selectedMode: "exact"
    property bool wildcard: false
    property bool ignoreTab: false
    property bool collectionsTab: false
    property bool settingsTab: false
    property var collections: []
    property string expandedCollection: ""
    property string originalSource: ""
    property string originalTarget: ""
    property bool originalWildcard: false
    property var pendingAction: null
    property bool numberFormatting: false
    property bool connected: true
    readonly property bool dirty: sourceField.text !== originalSource || targetField.text !== originalTarget || wildcard !== originalWildcard
    readonly property bool canSave: !busy && revision !== "" && sourceField.text.trim() !== "" && (ignoreTab || targetField.text.trim() !== "") && dirty
    function guard(action) {
        if (busy) return
        if (dirty) pendingAction = action
        else action()
    }
    function switchTab(tab) {
        guard(function() {
            collectionsTab = tab === "collections"
            settingsTab = tab === "settings"
            ignoreTab = tab === "ignore"
            search.text = ""
            clearEditor()
            if (settingsTab) durationField.forceActiveFocus()
            else search.forceActiveFocus()
        })
    }
    function selectRow(row) {
        guard(function() {
            clearEditor()
            selected = row.source
            selectedMode = row.mode
            wildcard = originalWildcard = row.mode === "wildcard"
            sourceField.text = originalSource = row.source
            targetField.text = originalTarget = row.target
            sourceField.forceActiveFocus()
        })
    }
    function matchingEntries(c) {
        var query = search.text.trim().toLowerCase()
        if (c.name.toLowerCase().indexOf(query) >= 0) return c.entries
        query = query.replace(/\s+emoji$/, "")
        return c.entries.filter(function(e) {
            return !query || (e.name + " " + (e.short_name || "") + " " + (e.aliases || []).join(" ") + " " + e.emoji).toLowerCase().indexOf(query) >= 0
        })
    }
    readonly property var filteredCollections: collections.filter(function(c) {
        return c.name.toLowerCase().indexOf(search.text.toLowerCase()) >= 0 || root.matchingEntries(c).length > 0
    })
    property string message: ""
    property bool failed: false
    property bool deleting: false
    property string response: ""
    property string operation: "load"
    readonly property bool busy: bridge.running
    readonly property var filtered: rows.filter(function(row) {
        var query = search.text.toLowerCase()
        return (root.ignoreTab === (row.mode === "ignore")) && (row.source + " " + row.target).toLowerCase().indexOf(query) >= 0
    })
    implicitWidth: button.implicitWidth
    implicitHeight: button.implicitHeight

    function openTab(ignored) {
        if (!dirty) {
            collectionsTab = false
            settingsTab = false
            ignoreTab = ignored
            search.text = ""
            clearEditor()
        }
        if (opened && !busy) request("load")
        open()
    }
    IpcHandler {
        target: "bjl.omaword-tabs"
        function replacements(): void { root.openTab(false) }
        function ignore(): void { root.openTab(true) }
        function collections(): void { root.open(); root.switchTab("collections") }
        function settings(): void { root.open(); root.switchTab("settings") }
        function current(): string { return root.settingsTab ? "settings" : root.collectionsTab ? "collections" : root.ignoreTab ? "ignore" : "replacements" }
    }

    function request(action, collection, enabled) {
        if (busy) return
        operation = action
        response = ""
        message = action === "load" ? "Loading…" : "Saving…"
        failed = false
        bridge.command = ["python3", "-B", Qt.resolvedUrl("backend.py").toString().replace("file://", ""), JSON.stringify({
            action: action, revision: revision, old: selected, collection: collection, enabled: enabled,
            mode: ignoreTab ? "ignore" : (wildcard ? "wildcard" : "exact"), old_mode: selectedMode,
            source: sourceField.text, target: targetField.text
        })]
        bridge.running = true
    }
    function clearEditor() {
        selected = ""
        selectedMode = "exact"
        wildcard = false
        sourceField.text = ""
        targetField.text = ""
        deleting = false
        originalSource = ""
        originalTarget = ""
        originalWildcard = false
        pendingAction = null
    }
    function newPhrase() {
        if (busy || collectionsTab || settingsTab) return
        guard(function() { clearEditor(); sourceField.forceActiveFocus() })
    }
    onOpenedChanged: if (opened) {
        if (!busy) {
            request("load")
        }
        Qt.callLater(function() { if (root.opened) { if (root.settingsTab) durationField.forceActiveFocus(); else if (root.collectionsTab) search.forceActiveFocus(); else sourceField.forceActiveFocus() } })
    }

    Process {
        id: bridge
        stdout: StdioCollector { onStreamFinished: root.response = text }
        onExited: function(code) {
            try {
                var result = JSON.parse(root.response)
                root.failed = !result.ok
                root.message = result.message || "Ready for your next words."
                if (result.ok) {
                    root.numberFormatting = result.number_formatting === true
                    root.rows = result.rows
                    root.collections = result.collections || []
                    root.revision = result.revision
                    root.connected = result.connected !== false
                    if (root.operation !== "load") root.clearEditor()
                    Qt.callLater(function() { if (root.opened) { if (root.settingsTab) durationField.forceActiveFocus(); else if (root.collectionsTab) search.forceActiveFocus(); else sourceField.forceActiveFocus() } })
                }
            } catch (e) {
                root.failed = true
                root.message = "Could not read configuration. Check that Python 3 is available."
            }
        }
    }
    Ui.BarIconButton {
        id: button
        anchors.fill: parent
        bar: root.bar
        iconComponent: Component {
            Canvas {
                // Vector microphone with a lower-right sparkle badge.
                property color ink: button.foreground
                property color backing: Color.background
                onInkChanged: requestPaint()
                onBackingChanged: requestPaint()
                onWidthChanged: requestPaint()
                onHeightChanged: requestPaint()
                onPaint: {
                    var ctx = getContext("2d")
                    ctx.reset()
                    ctx.scale(width / 24, height / 24)
                    ctx.strokeStyle = ink
                    ctx.lineWidth = 1.8
                    ctx.lineCap = "round"
                    ctx.lineJoin = "round"
                    ctx.beginPath()
                    ctx.moveTo(7, 5)
                    ctx.bezierCurveTo(7, 1, 14, 1, 14, 5)
                    ctx.lineTo(14, 10)
                    ctx.bezierCurveTo(14, 14, 7, 14, 7, 10)
                    ctx.closePath()
                    ctx.stroke()
                    ctx.beginPath()
                    ctx.moveTo(4, 9)
                    ctx.lineTo(4, 10)
                    ctx.bezierCurveTo(4, 18, 17, 18, 17, 10)
                    ctx.lineTo(17, 9)
                    ctx.moveTo(10.5, 16)
                    ctx.lineTo(10.5, 21)
                    ctx.moveTo(7, 21)
                    ctx.lineTo(14, 21)
                    ctx.stroke()
                    ctx.fillStyle = backing
                    ctx.beginPath()
                    ctx.arc(18, 17.5, 7, 0, Math.PI * 2)
                    ctx.fill()
                    ctx.lineWidth = 1.6
                    ctx.beginPath()
                    ctx.moveTo(18, 11)
                    ctx.lineTo(19.5, 15.5)
                    ctx.lineTo(24, 17)
                    ctx.lineTo(19.5, 18.5)
                    ctx.lineTo(18, 23)
                    ctx.lineTo(16.5, 18.5)
                    ctx.lineTo(12, 17)
                    ctx.lineTo(16.5, 15.5)
                    ctx.closePath()
                    ctx.stroke()
                }
            }
        }
        active: root.recordingState === "recording" && root.recordingRemaining <= 10
        tooltipText: root.recordingState === "recording" ? "Dictation · " + root.recordingClock + " remaining" : "OmaWord · Your words. Your rules."
        onPressed: root.openTab(false)
    }
    Ui.KeyboardPanel {
        id: popup
        anchorItem: button
        owner: root
        bar: root.bar
        open: root.opened
        focusTarget: root.settingsTab ? durationField : root.collectionsTab ? search : sourceField
        contentWidth: fittedContentWidth(Style.space(660))
        contentHeight: fittedContentHeight(Style.space(700), Style.space(780))
        Controls.ScrollView {
            id: bodyScroll
            anchors.fill: parent
            contentWidth: availableWidth
            clip: true
        ColumnLayout {
            width: bodyScroll.availableWidth
            height: Math.max(bodyScroll.availableHeight, implicitHeight)
            spacing: Style.space(14)
            Keys.onEscapePressed: root.close()
            Shortcut { sequence: "Ctrl+N"; enabled: root.opened && !root.collectionsTab && !root.settingsTab; onActivated: root.newPhrase() }
            Shortcut { sequence: "Ctrl+S"; enabled: root.opened && !root.collectionsTab && !root.settingsTab && root.canSave; onActivated: root.request("save") }
            Shortcut { sequence: "Ctrl+F"; enabled: root.opened && !root.settingsTab; onActivated: search.forceActiveFocus() }
            Shortcut {
                sequence: "+"; enabled: root.opened && !root.collectionsTab && !root.settingsTab && !sourceField.activeFocus && !targetField.activeFocus && (!search.activeFocus || search.text === "")
                onActivated: root.newPhrase()
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: Style.space(12)
                Rectangle {
                    Layout.preferredWidth: Style.space(44); Layout.preferredHeight: width
                    radius: Style.space(12); color: Qt.alpha(Color.accent, 0.14)
                    Text { anchors.centerIn: parent; text: "W"; font.family: Style.font.family; font.pixelSize: Style.space(25); font.bold: true; color: Color.accent }
                }
                ColumnLayout {
                    Layout.fillWidth: true; spacing: Style.space(2)
                    Label { text: "OmaWord"; Layout.fillWidth: true; font.pixelSize: Style.space(24); font.bold: true }
                    Label { text: "Your words. Your rules."; Layout.fillWidth: true; muted: true; font.pixelSize: Style.space(12) }
                }
                Action { text: "↻"; font.pixelSize: Style.space(18); hint: "Reload configuration"; enabled: !root.busy; onClicked: root.guard(function() { root.clearEditor(); root.request("load") }); Accessible.name: hint }
                Action { text: "×"; font.pixelSize: Style.space(18); hint: "Close · Esc"; onClicked: root.close(); Accessible.name: "Close OmaWord" }
            }
            Rectangle {
                Layout.fillWidth: true; implicitHeight: Style.space(44)
                radius: Style.space(8); color: Qt.alpha(Color.foreground, 0.04)
                RowLayout {
                    anchors.fill: parent; anchors.margins: Style.space(4); spacing: Style.space(4)
                    Tab { text: "Phrases"; checked: !root.ignoreTab && !root.collectionsTab && !root.settingsTab; onClicked: root.switchTab("phrases") }
                    Tab { text: "Ignore list"; checked: root.ignoreTab && !root.collectionsTab && !root.settingsTab; onClicked: root.switchTab("ignore") }
                    Tab { text: "Collections"; checked: root.collectionsTab; onClicked: root.switchTab("collections") }
                    Tab {
                        id: settingsTabButton
                        checked: root.settingsTab
                        Layout.fillWidth: false; Layout.preferredWidth: Style.space(48)
                        hint: "Settings"; Accessible.name: "Settings"
                        onClicked: root.switchTab("settings")
                        contentItem: Item {
                            implicitWidth: Style.space(24); implicitHeight: Style.space(24)
                            Canvas {
                                anchors.centerIn: parent
                                width: Style.space(24); height: width
                                property color ink: settingsTabButton.checked ? Color.accent : Color.foreground
                                onInkChanged: requestPaint()
                                onWidthChanged: requestPaint()
                                onHeightChanged: requestPaint()
                                onPaint: {
                                    var ctx = getContext("2d")
                                    ctx.reset()
                                    ctx.scale(width / 24, height / 24)
                                    ctx.strokeStyle = ink
                                    ctx.lineWidth = 1.8
                                    ctx.lineJoin = "round"
                                    ctx.beginPath()
                                    // Eight broad teeth around a clearly visible central ring.
                                    for (var tooth = 0; tooth < 8; tooth++) {
                                        var offsets = [-0.5, -0.28, -0.22, 0.22, 0.28, 0.5]
                                        var radii = [8, 8, 10.5, 10.5, 8, 8]
                                        for (var point = 0; point < offsets.length; point++) {
                                            var angle = (tooth + offsets[point]) * Math.PI / 4
                                            var x = 12 + radii[point] * Math.cos(angle)
                                            var y = 12 + radii[point] * Math.sin(angle)
                                            if (tooth === 0 && point === 0) ctx.moveTo(x, y)
                                            else ctx.lineTo(x, y)
                                        }
                                    }
                                    ctx.closePath()
                                    ctx.stroke()
                                    ctx.beginPath()
                                    ctx.arc(12, 12, 3.4, 0, Math.PI * 2)
                                    ctx.stroke()
                                }
                            }
                        }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                Label {
                    text: "Make OmaWord a keystroke away."
                    Layout.fillWidth: true; wrapMode: Text.Wrap; muted: true
                }
                Action {
                    text: "Set up recommended shortcuts"
                    enabled: !shortcutSetup.running
                    Accessible.name: "Set up recommended shortcuts in a terminal"
                    onClicked: shortcutSetup.running = true
                }
            }
            ColumnLayout {
                visible: root.settingsTab; Layout.fillWidth: true; spacing: Style.space(14)
                Label { text: "Settings"; font.bold: true; font.pixelSize: Style.space(16) }
                RowLayout {
                    Layout.fillWidth: true
                    Label { text: "Numbers, dates and times"; Layout.fillWidth: true; textFormat: Text.PlainText }
                    Action {
                        text: root.numberFormatting ? "On" : "Off"
                        enabled: !root.busy && !root.dirty && root.revision !== ""
                        Accessible.name: "Toggle number, date and time formatting"
                        onClicked: root.request("set_number_formatting", "", !root.numberFormatting)
                    }
                }
                Label {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; muted: true
                    textFormat: Text.PlainText
                    text: "Local English formatting: 16 December, 25%, 14:30. Times without AM or PM keep their meaning. No background model."
                }
                RowLayout {
                    Layout.fillWidth: true
                    Label { text: "Recording limit (seconds)"; Layout.fillWidth: true }
                    Field {
                        id: durationField
                        text: "60"
                        Layout.preferredWidth: Style.space(85)
                        validator: IntValidator { bottom: 5; top: 3600 }
                        Accessible.name: "Maximum recording time in seconds, 5 to 3600"
                    }
                    Action {
                        text: "Apply"
                        enabled: durationField.acceptableInput && !recordingSave.running && !root.busy && !root.dirty && (root.recordingState === "idle" || root.recordingState === "stopped")
                        onClicked: {
                            root.recordingMessage = "Applying recording limit…"
                            recordingSave.command = ["python3", "-B", Qt.resolvedUrl("recording.py").toString().replace("file://", ""), "set", durationField.text, String(root.recordingLimit)]
                            recordingSave.running = true
                        }
                    }
                }
                Label {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; muted: true
                    textFormat: Text.PlainText
                    text: root.recordingMessage || "5–3600 seconds. Try 300 for five minutes. Apply when dictation is idle."
                }
            }
            Item { visible: root.settingsTab; Layout.fillWidth: true; Layout.fillHeight: true }
            RowLayout {
                visible: !root.settingsTab
                Layout.fillWidth: true
                Label {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; muted: true
                    text: root.collectionsTab ? "More ways to express yourself. Explore what you can say." : root.ignoreTab ? "Leave out the fillers. Keep what matters." : "Turn the words you say into the text you want."
                }
            }
            Rectangle {
                visible: root.pendingAction !== null
                Layout.fillWidth: true; implicitHeight: discardRow.implicitHeight + Style.space(20)
                radius: Style.space(8); color: Qt.alpha(Color.accent, 0.12)
                RowLayout {
                    id: discardRow; anchors.fill: parent; anchors.margins: Style.space(10)
                    Label { text: "You have an unsaved phrase."; Layout.fillWidth: true; wrapMode: Text.Wrap }
                    Action { text: "Keep editing"; onClicked: { root.pendingAction = null; sourceField.forceActiveFocus() } }
                    Action { text: "Discard"; onClicked: { var action = root.pendingAction; root.clearEditor(); action() } }
                }
            }
            RowLayout {
                visible: !root.settingsTab
                Layout.fillWidth: true; spacing: Style.space(8)
                Field {
                    id: search; objectName: "searchField"; Layout.fillWidth: true
                    placeholderText: root.collectionsTab ? "Find an emoji or collection…" : root.ignoreTab ? "Find an ignored phrase…" : "Find a phrase…"
                    Accessible.name: placeholderText
                }
                Action { text: "Clear"; visible: search.text.length > 0; onClicked: { search.clear(); search.forceActiveFocus() } }
                Label { visible: !root.collectionsTab && !root.settingsTab; text: root.filtered.length + (root.filtered.length === 1 ? " phrase" : " phrases"); muted: true; font.pixelSize: Style.space(11) }
                Action { text: "+ New"; visible: !root.collectionsTab && !root.settingsTab; hint: "New phrase · Ctrl+N"; enabled: !root.busy; onClicked: root.newPhrase() }
            }
            RowLayout {
                visible: !root.collectionsTab && !root.settingsTab; Layout.fillWidth: true
                Layout.leftMargin: Style.space(12); Layout.rightMargin: Style.space(12); spacing: Style.space(12)
                Label { text: root.ignoreTab ? "LEAVE OUT" : "WHEN I SAY"; muted: true; font.pixelSize: Style.space(10); font.letterSpacing: 1; Layout.fillWidth: true; Layout.preferredWidth: 1 }
                Label { text: "MATCH"; visible: !root.ignoreTab; muted: true; font.pixelSize: Style.space(10); font.letterSpacing: 1; Layout.preferredWidth: Style.space(120) }
                Label { text: "WRITE THIS"; visible: !root.ignoreTab; muted: true; font.pixelSize: Style.space(10); font.letterSpacing: 1; Layout.fillWidth: true; Layout.preferredWidth: 1 }
            }
            ListView {
                id: list; visible: !root.collectionsTab && !root.settingsTab
                Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: Style.space(72)
                clip: true; spacing: Style.space(4); model: root.filtered
                Controls.ScrollBar.vertical: Controls.ScrollBar {}
                delegate: Controls.ItemDelegate {
                    id: phraseRow
                    required property var modelData
                    readonly property bool chosen: root.selected === modelData.source && root.selectedMode === modelData.mode
                    width: list.width; height: Style.space(48); enabled: !root.busy
                    leftPadding: Style.space(12); rightPadding: Style.space(12)
                    readonly property string matchLabel: modelData.mode === "wildcard" ? "Match Pattern" : "Match Exactly"
                    Accessible.name: modelData.source + (root.ignoreTab ? ", ignored phrase" : ", " + matchLabel + ", becomes " + modelData.target)
                    background: Rectangle {
                        radius: Style.space(7)
                        color: phraseRow.chosen ? Qt.alpha(Color.accent, 0.15) : Qt.alpha(Color.foreground, phraseRow.hovered ? 0.08 : 0.025)
                        border.width: phraseRow.chosen || phraseRow.activeFocus ? 1 : 0
                        border.color: Color.accent
                    }
                    contentItem: RowLayout {
                        spacing: Style.space(12)
                        Label { text: phraseRow.modelData.source; Layout.fillWidth: true; Layout.preferredWidth: 1; elide: Text.ElideRight }
                        Label { text: phraseRow.matchLabel; visible: !root.ignoreTab; Layout.preferredWidth: Style.space(120); muted: true; font.pixelSize: Style.space(12) }
                        Label { text: phraseRow.modelData.target; visible: !root.ignoreTab; Layout.fillWidth: true; Layout.preferredWidth: 1; elide: Text.ElideRight; font.bold: true }
                    }
                    Controls.ToolTip.visible: hovered
                    Controls.ToolTip.text: modelData.source + (root.ignoreTab ? "" : " → " + modelData.target)
                    onClicked: root.selectRow(modelData)
                }
                ColumnLayout {
                    anchors.centerIn: parent; width: parent.width - Style.space(24); visible: list.count === 0
                    Label { Layout.alignment: Qt.AlignHCenter; text: search.text ? "No matching phrases" : root.ignoreTab ? "A little less “um”." : "Make your first phrase."; font.bold: true }
                    Label { Layout.fillWidth: true; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap; muted: true; text: search.text ? "Try another search or clear the filter." : root.ignoreTab ? "Add a word below to leave it out of your dictation." : "Try “my sign off” → “Kind regards, Ben”." }
                }
            }
            Controls.ScrollView {
                id: collectionsView; visible: root.collectionsTab
                Layout.minimumHeight: Style.space(150)
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                contentWidth: availableWidth
                ColumnLayout {
                    width: collectionsView.availableWidth; spacing: Style.space(12)
                    Rectangle {
                        visible: !root.connected; Layout.fillWidth: true
                        implicitHeight: connectRow.implicitHeight + Style.space(24)
                        radius: Style.space(8); color: Qt.alpha(Color.accent, 0.12)
                        RowLayout {
                            id: connectRow; anchors.fill: parent; anchors.margins: Style.space(12)
                            Label { text: "One last step: connect your collections to Voxtype."; Layout.fillWidth: true; wrapMode: Text.Wrap }
                            Action { text: "Activate"; primary: true; enabled: !root.busy; onClicked: root.request("apply_collections") }
                        }
                    }
                    Repeater {
                        model: root.filteredCollections
                        delegate: Rectangle {
                            id: collectionCard; required property var modelData
                            readonly property bool expanded: root.expandedCollection === modelData.id || search.text.trim() !== ""
                            readonly property var entries: root.matchingEntries(modelData)
                            Layout.fillWidth: true; implicitHeight: cardContent.implicitHeight + Style.space(28)
                            radius: Style.space(10); color: Qt.alpha(Color.foreground, 0.035)
                            border.width: 1; border.color: Qt.alpha(Color.foreground, 0.09)
                            ColumnLayout {
                                id: cardContent; anchors.fill: parent; anchors.margins: Style.space(14); spacing: Style.space(14)
                                RowLayout {
                                    Layout.fillWidth: true
                                    ColumnLayout {
                                        Layout.fillWidth: true; spacing: Style.space(5)
                                        Label { text: collectionCard.modelData.name; font.bold: true; font.pixelSize: Style.space(16); Layout.fillWidth: true; elide: Text.ElideRight }
                                        Label { text: collectionCard.modelData.entries.length + " emoji · just say the name + “emoji”"; muted: true; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                    }
                                    Controls.Switch {
                                        id: collectionSwitch
                                        checked: collectionCard.modelData.enabled
                                        enabled: !root.busy && root.revision !== ""
                                        Accessible.name: collectionCard.modelData.name
                                        text: checked ? "On" : "Off"
                                        onClicked: { root.request("set_collection", collectionCard.modelData.id, !collectionCard.modelData.enabled); checked = Qt.binding(function() { return collectionCard.modelData.enabled }) }
                                        indicator: Rectangle {
                                            implicitWidth: Style.space(40); implicitHeight: Style.space(24)
                                            x: collectionSwitch.leftPadding; y: (collectionSwitch.height - height) / 2
                                            radius: height / 2; color: collectionSwitch.checked ? Color.accent : Qt.alpha(Color.foreground, 0.2)
                                            border.width: collectionSwitch.activeFocus ? 2 : 0; border.color: Color.foreground
                                            Rectangle { width: Style.space(18); height: width; radius: width / 2; x: collectionSwitch.checked ? parent.width - width - Style.space(3) : Style.space(3); anchors.verticalCenter: parent.verticalCenter; color: collectionSwitch.checked ? Color.background : Color.foreground }
                                        }
                                        contentItem: Label { text: collectionSwitch.text; leftPadding: collectionSwitch.indicator.width + Style.space(8); verticalAlignment: Text.AlignVCenter }
                                    }
                                }
                                Action { text: collectionCard.expanded ? "Show fewer ↑" : "Explore all " + collectionCard.modelData.entries.length + " phrases ↓"; visible: search.text.trim() === ""; onClicked: root.expandedCollection = collectionCard.expanded ? "" : collectionCard.modelData.id }
                                ColumnLayout {
                                    Layout.fillWidth: true; spacing: Style.space(2)
                                    Repeater {
                                        model: collectionCard.expanded ? collectionCard.entries : collectionCard.modelData.entries.slice(0, 4)
                                        delegate: Rectangle {
                                            required property var modelData
                                            Layout.fillWidth: true; implicitHeight: entryContent.implicitHeight + Style.space(16)
                                            color: Qt.alpha(Color.foreground, 0.025); radius: Style.space(6)
                                            RowLayout {
                                                id: entryContent; anchors.fill: parent; anchors.margins: Style.space(8); spacing: Style.space(12)
                                                Label { text: modelData.emoji; font.pixelSize: Style.space(24); Layout.preferredWidth: Style.space(36) }
                                                ColumnLayout {
                                                    Layout.fillWidth: true; spacing: Style.space(3)
                                                    Label { text: (modelData.short_name || modelData.name) + " emoji"; Layout.fillWidth: true; wrapMode: Text.Wrap }
                                                    Label { text: "Also: " + (modelData.aliases || []).slice(0, 3).map(function(a) { return a + " emoji" }).join(" · "); visible: collectionCard.expanded && (modelData.aliases || []).length > 0; Layout.fillWidth: true; wrapMode: Text.Wrap; muted: true; font.pixelSize: Style.space(10) }
                                                }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                    Label { visible: root.filteredCollections.length === 0; text: "No matching emoji or collections. Try a different word."; muted: true; wrapMode: Text.Wrap; Layout.fillWidth: true }
                }
            }
            Rectangle {
                visible: !root.collectionsTab && !root.settingsTab; Layout.fillWidth: true
                implicitHeight: editorContent.implicitHeight + Style.space(28)
                radius: Style.space(10); color: Qt.alpha(Color.foreground, 0.04)
                border.width: 1; border.color: Qt.alpha(Color.foreground, 0.09)
                ColumnLayout {
                    id: editorContent; anchors.fill: parent; anchors.margins: Style.space(14); spacing: Style.space(12)
                    RowLayout {
                        Layout.fillWidth: true
                        Label { text: root.selected ? "Edit phrase" : root.ignoreTab ? "Leave out a phrase" : "Create a phrase"; font.bold: true; font.pixelSize: Style.space(14); Layout.fillWidth: true }
                        Label { text: "Unsaved"; visible: root.dirty; color: Color.accent; font.pixelSize: Style.space(11) }
                        Action { text: root.wildcard ? "Pattern ∗" : "Exact match"; visible: !root.ignoreTab; enabled: !root.busy; hint: "Switch between exact text and wildcard patterns"; onClicked: root.wildcard = !root.wildcard }
                    }
                    RowLayout {
                        Layout.fillWidth: true; spacing: Style.space(12)
                        ColumnLayout {
                            Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: Style.space(6)
                            Label { text: root.ignoreTab ? "Don't write" : "When I say"; muted: true; font.pixelSize: Style.space(11) }
                            Field { id: sourceField; objectName: "sourceField"; Layout.fillWidth: true; placeholderText: root.ignoreTab ? "e.g. um" : root.wildcard ? "e.g. Jakub*" : "e.g. my sign off"; readOnly: root.busy; Accessible.name: root.ignoreTab ? "Phrase to ignore" : "Spoken phrase"; onTextChanged: root.deleting = false; onAccepted: { if (root.ignoreTab && root.canSave) root.request("save"); else if (!root.ignoreTab) targetField.forceActiveFocus() } }
                        }
                        ColumnLayout {
                            visible: !root.ignoreTab; Layout.fillWidth: true; Layout.preferredWidth: 1; spacing: Style.space(6)
                            Label { text: "Write this"; muted: true; font.pixelSize: Style.space(11) }
                            Field { id: targetField; objectName: "targetField"; Layout.fillWidth: true; placeholderText: "e.g. Kind regards, Ben"; readOnly: root.busy; Accessible.name: "Replacement text"; onTextChanged: root.deleting = false; onAccepted: if (root.canSave) root.request("save") }
                        }
                    }
                    Label {
                        Layout.fillWidth: true; wrapMode: Text.Wrap; muted: true; font.pixelSize: Style.space(11)
                        text: root.ignoreTab ? "Whole words and phrases only. Capitalisation doesn't matter." : root.wildcard ? "* matches any letters or numbers; ? matches one. Both stay inside a word." : "Capitalisation doesn't matter. Your replacement keeps its formatting."
                    }
                    RowLayout {
                        Layout.fillWidth: true
                        Action { text: root.deleting ? "Confirm removal" : "Remove"; danger: true; visible: root.selected !== ""; enabled: !root.busy; onClicked: { if (root.deleting) root.request("delete"); else root.deleting = true } }
                        Action { text: "Cancel"; visible: root.deleting; onClicked: root.deleting = false }
                        Item { Layout.fillWidth: true }
                        Action { text: root.busy ? "Saving…" : "Save & apply"; primary: true; enabled: root.canSave; hint: "Save phrase · Ctrl+S"; onClicked: root.request("save") }
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true; spacing: Style.space(8)
                Rectangle { width: Style.space(6); height: width; radius: width / 2; color: root.failed ? Color.urgent : root.busy ? Color.accent : Qt.alpha(Color.foreground, 0.5) }
                Label { text: root.message; color: root.failed ? Color.urgent : Color.foreground; muted: !root.failed; font.pixelSize: Style.space(11); Layout.fillWidth: true; wrapMode: Text.Wrap }
            }
        }
    }
    }
    component Label: Text {
        property bool muted: false
        color: Color.foreground; opacity: muted ? 0.65 : 1
        font.family: Style.font.family; font.pixelSize: Style.space(13)
        textFormat: Text.PlainText
    }
    component Field: Controls.TextField {
        color: Color.foreground; placeholderTextColor: Qt.alpha(Color.foreground, 0.4)
        selectionColor: Color.accent; selectedTextColor: Color.background
        font.family: Style.font.family; font.pixelSize: Style.space(13)
        implicitHeight: Style.space(40); leftPadding: Style.space(12); rightPadding: Style.space(12)
        background: Rectangle {
            color: Qt.alpha(Color.background, 0.6); radius: Style.space(6)
            border.color: parent.activeFocus ? Color.accent : Qt.alpha(Color.foreground, 0.15)
            border.width: 1
        }
    }
    component Action: Controls.Button {
        id: control
        property bool primary: false
        property bool danger: false
        property string hint: ""
        font.family: Style.font.family; font.pixelSize: Style.space(12); font.bold: primary
        implicitHeight: Style.space(34)
        leftPadding: Style.space(12); rightPadding: Style.space(12)
        contentItem: Label { text: control.text; font: control.font; color: control.primary && control.enabled ? Color.background : control.danger ? Color.urgent : Color.foreground; opacity: control.enabled ? 1 : 0.35; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
        background: Rectangle {
            radius: Style.space(6)
            color: control.primary ? Qt.alpha(Color.accent, control.enabled ? (control.hovered ? 0.85 : 1) : 0.15) : Qt.alpha(control.danger ? Color.urgent : Color.foreground, control.hovered ? 0.12 : 0.055)
            border.width: control.activeFocus ? 1 : 0; border.color: Color.accent
        }
        Controls.ToolTip.visible: hovered && hint !== ""
        Controls.ToolTip.text: hint
    }
    component Tab: Action {
        Layout.fillWidth: true; Layout.preferredWidth: 1
        enabled: !root.busy
        checkable: false
        background: Rectangle { radius: Style.space(5); color: parent.checked ? Qt.alpha(Color.accent, 0.2) : parent.hovered ? Qt.alpha(Color.foreground, 0.06) : "transparent"; border.width: parent.activeFocus ? 1 : 0; border.color: Color.accent }
        contentItem: Label { text: parent.text; font.bold: parent.checked; color: parent.checked ? Color.accent : Color.foreground; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter }
        Accessible.role: Accessible.PageTab
        Accessible.selected: checked
    }
}
