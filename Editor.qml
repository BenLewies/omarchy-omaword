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
    property var rows: []
    property string revision: ""
    property string selected: ""
    property string selectedMode: "exact"
    property bool wildcard: false
    property bool ignoreTab: false
    property bool collectionsTab: false
    property var collections: []
    readonly property var filteredCollections: collections.filter(function(c) {
        return c.name.toLowerCase().indexOf(search.text.toLowerCase()) >= 0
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
        collectionsTab = false
        ignoreTab = ignored
        search.text = ""
        clearEditor()
        if (opened && !busy) request("load")
        open()
    }
    IpcHandler {
        target: "bjl.omaword-tabs"
        function replacements(): void { root.openTab(false) }
        function ignore(): void { root.openTab(true) }
        function collections(): void { root.openTab(false); root.collectionsTab = true }
        function current(): string { return root.collectionsTab ? "collections" : root.ignoreTab ? "ignore" : "replacements" }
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
    }
    function newPhrase() {
        if (busy || collectionsTab) return
        clearEditor()
        sourceField.forceActiveFocus()
    }
    onOpenedChanged: if (opened) {
        if (!busy) {
            clearEditor()
            request("load")
        }
        Qt.callLater(function() { if (root.opened) { if (root.collectionsTab) search.forceActiveFocus(); else sourceField.forceActiveFocus() } })
    }

    Process {
        id: bridge
        stdout: StdioCollector { onStreamFinished: root.response = text }
        onExited: function(code) {
            try {
                var result = JSON.parse(root.response)
                root.failed = !result.ok
                root.message = result.message || "Matching ignores capitalization. Select a rule to edit."
                if (result.ok) {
                    root.rows = result.rows
                    root.collections = result.collections || []
                    root.revision = result.revision
                    root.clearEditor()
                    Qt.callLater(function() { if (root.opened) { if (root.collectionsTab) search.forceActiveFocus(); else sourceField.forceActiveFocus() } })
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
        tooltipText: "OmaWord · Your words. Your rules."
        onPressed: root.openTab(false)
    }
    Ui.KeyboardPanel {
        id: popup
        anchorItem: button
        owner: root
        bar: root.bar
        open: root.opened
        focusTarget: root.collectionsTab ? search : sourceField
        contentWidth: fittedContentWidth(Style.space(590))
        contentHeight: fittedContentHeight(Style.space(590), Style.space(700))
        ColumnLayout {
            anchors.fill: parent
            spacing: Style.space(10)
            Keys.onEscapePressed: root.close()
            Shortcut {
                sequence: "Ctrl+N"
                context: Qt.WindowShortcut
                enabled: root.opened && !root.busy && !root.collectionsTab
                autoRepeat: false
                onActivated: root.newPhrase()
            }
            Shortcut {
                sequence: "+"
                context: Qt.WindowShortcut
                // Keep literal plus signs available while editing phrases.
                enabled: root.opened && !root.busy && !root.collectionsTab && !sourceField.activeFocus
                    && !targetField.activeFocus && (!search.activeFocus || search.text === "")
                autoRepeat: false
                onActivated: root.newPhrase()
            }
            RowLayout {
                Layout.fillWidth: true
                Text {
                    text: "OmaWord"
                    color: Color.foreground
                    font.family: Style.font.family
                    font.pixelSize: Style.font.title
                    font.bold: true
                    Layout.fillWidth: true
                }
                Action { text: "Apply collections"; visible: root.collectionsTab; enabled: !root.busy; onClicked: root.request("apply_collections") }
                Action { text: "Reload"; enabled: !root.busy; onClicked: root.request("load") }
                Action { text: "×"; onClicked: root.close(); Accessible.name: "Close" }
            }
            RowLayout {
                Action { text: "Phrases"; enabled: !root.busy && (root.ignoreTab || root.collectionsTab); onClicked: { root.collectionsTab = false; root.ignoreTab = false; search.text = ""; root.clearEditor() } }
                Action { text: "Ignore list"; enabled: !root.busy && (!root.ignoreTab || root.collectionsTab); onClicked: { root.collectionsTab = false; root.ignoreTab = true; search.text = ""; root.clearEditor() } }
                Action { text: "Collections"; enabled: !root.busy && !root.collectionsTab; onClicked: { root.collectionsTab = true; search.text = ""; root.clearEditor(); search.forceActiveFocus() } }
            }
            Field { id: search; placeholderText: root.collectionsTab ? "Search collections…" : "Search phrases or replacements…"; Layout.fillWidth: true }
            ListView {
                id: list
                visible: !root.collectionsTab
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: Style.space(4)
                model: root.filtered
                Controls.ScrollBar.vertical: Controls.ScrollBar {}
                delegate: Controls.ItemDelegate {
                    required property var modelData
                    width: ListView.view.width
                    height: Style.space(52)
                    enabled: !root.busy
                    background: Rectangle {
                        radius: Style.cornerRadius
                        color: root.selected === modelData.source && root.selectedMode === modelData.mode ? Qt.alpha(Color.accent, 0.22) : (parent.hovered ? Qt.alpha(Color.foreground, 0.08) : "transparent")
                    }
                    contentItem: RowLayout {
                        Text { text: modelData.mode === "ignore" ? "−" : (modelData.mode === "wildcard" ? "∗" : "="); color: Color.accent; font.bold: true; Layout.preferredWidth: Style.space(14) }
                        Text { text: modelData.source; textFormat: Text.PlainText; color: Color.foreground; Layout.fillWidth: true; Layout.preferredWidth: 1; elide: Text.ElideRight; font.family: Style.font.family }
                        Text { text: "→"; color: Color.accent; visible: !root.ignoreTab }
                        Text { text: modelData.target; visible: !root.ignoreTab; textFormat: Text.PlainText; color: Color.foreground; Layout.fillWidth: true; Layout.preferredWidth: 1; elide: Text.ElideRight; font.family: Style.font.family }
                    }
                    onClicked: {
                        root.selected = modelData.source
                        root.selectedMode = modelData.mode
                        root.wildcard = modelData.mode === "wildcard"
                        sourceField.text = modelData.source
                        targetField.text = modelData.target
                        root.deleting = false
                        sourceField.forceActiveFocus()
                    }
                }
                Text {
                    anchors.centerIn: parent
                    visible: list.count === 0
                    text: root.ignoreTab ? "No ignored phrases. Add one below." : "No matching replacements"
                    color: Color.foreground
                    font.family: Style.font.family
                }
            }
            ListView {
                id: collectionList
                visible: root.collectionsTab
                Layout.fillWidth: true
                Layout.fillHeight: true
                clip: true
                spacing: Style.space(8)
                model: root.filteredCollections
                Controls.ScrollBar.vertical: Controls.ScrollBar {}
                delegate: Rectangle {
                    id: collectionRow
                    required property var modelData
                    width: collectionList.width
                    height: Style.space(88)
                    radius: Style.cornerRadius
                    color: Qt.alpha(Color.foreground, 0.04)
                    RowLayout {
                        anchors.fill: parent
                        anchors.margins: Style.space(12)
                        spacing: Style.space(12)
                        ColumnLayout {
                            Layout.fillWidth: true
                            Text {
                                text: collectionRow.modelData.name
                                textFormat: Text.PlainText
                                color: Color.foreground
                                font.family: Style.font.family
                                font.bold: true
                                Layout.fillWidth: true
                                elide: Text.ElideRight
                            }
                            Text {
                                text: collectionRow.modelData.entries.length + " replacements"
                                color: Color.foreground
                                opacity: 0.65
                                font.pixelSize: Style.font.caption
                            }
                        }
                        Controls.Switch {
                            id: collectionSwitch
                            checked: collectionRow.modelData.enabled
                            enabled: !root.busy && root.revision !== ""
                            Accessible.name: collectionRow.modelData.name
                            text: checked ? "On" : "Off"
                            onClicked: {
                                root.request("set_collection", collectionRow.modelData.id, !collectionRow.modelData.enabled)
                                checked = Qt.binding(function() { return collectionRow.modelData.enabled })
                            }
                            indicator: Rectangle {
                                implicitWidth: Style.space(44)
                                implicitHeight: Style.space(24)
                                x: collectionSwitch.leftPadding
                                y: (collectionSwitch.height - height) / 2
                                radius: height / 2
                                color: collectionSwitch.checked ? Color.accent : Qt.alpha(Color.foreground, 0.2)
                                border.color: collectionSwitch.activeFocus ? Color.foreground : "transparent"
                                Rectangle {
                                    width: Style.space(18)
                                    height: width
                                    radius: width / 2
                                    x: collectionSwitch.checked ? parent.width - width - Style.space(3) : Style.space(3)
                                    anchors.verticalCenter: parent.verticalCenter
                                    color: collectionSwitch.checked ? Color.background : Color.foreground
                                }
                            }
                            contentItem: Text {
                                text: collectionSwitch.text
                                leftPadding: collectionSwitch.indicator.width + collectionSwitch.spacing
                                verticalAlignment: Text.AlignVCenter
                                color: Color.foreground
                                font.family: Style.font.family
                            }
                        }
                    }
                }
                Text {
                    anchors.centerIn: parent
                    visible: collectionList.count === 0
                    text: "No matching collections"
                    color: Color.foreground
                }
            }
            ColumnLayout {
                visible: !root.collectionsTab
                Layout.fillWidth: true
            Rectangle { Layout.fillWidth: true; height: 1; color: Qt.alpha(Color.foreground, 0.2) }
            RowLayout {
                Text { text: root.ignoreTab ? (root.selected ? "Edit ignored phrase" : "New ignored phrase") : (root.selected ? "Edit phrase" : "New phrase"); color: Color.foreground; font.bold: true; Layout.fillWidth: true }
                Action {
                    text: "New (+)"
                    enabled: !root.busy
                    onClicked: root.newPhrase()
                    Controls.ToolTip.visible: hovered
                    Controls.ToolTip.text: "New phrase: + or Ctrl+N"
                }
            }
            RowLayout {
                Layout.fillWidth: true
                Action {
                    visible: !root.ignoreTab
                    text: root.wildcard ? "Matching: Wildcard" : "Matching: Exact"
                    enabled: !root.busy
                    onClicked: { root.wildcard = !root.wildcard; root.deleting = false }
                    Accessible.name: "Toggle exact or wildcard matching"
                }
                Text {
                    Layout.fillWidth: true
                    text: root.ignoreTab ? "Remove whole words or phrases, ignoring capitalization" : root.wildcard ? "* = any letters/numbers · ? = one (within a word)" : "Matches the literal phrase, ignoring capitalization"
                    wrapMode: Text.Wrap
                    color: Color.foreground
                    opacity: 0.75
                    font.pixelSize: Style.font.caption
                }
            }
            RowLayout {
                Layout.fillWidth: true
                ColumnLayout {
                    Layout.fillWidth: true
                    Text { text: root.ignoreTab ? "Ignore phrase" : "Spoken phrase"; color: Color.foreground }
                    Field { id: sourceField; Layout.fillWidth: true; placeholderText: root.ignoreTab ? "um" : root.wildcard ? "Якуб*" : "omar key"; readOnly: root.busy; onAccepted: if (root.ignoreTab && text.trim()) root.request("save") }
                }
                Text { text: "→"; color: Color.accent; visible: !root.ignoreTab }
                ColumnLayout {
                    Layout.fillWidth: true
                    visible: !root.ignoreTab
                    Text { text: "Replace with"; color: Color.foreground }
                    Field { id: targetField; Layout.fillWidth: true; placeholderText: "Omarchy"; readOnly: root.busy; onAccepted: if (sourceField.text.trim() && text.trim()) root.request("save") }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                Action { text: root.deleting ? "Confirm delete" : "Delete"; visible: root.selected !== ""; enabled: !root.busy; onClicked: { if (root.deleting) root.request("delete"); else root.deleting = true } }
                Action { text: "Cancel"; visible: root.deleting; onClicked: root.deleting = false }
                Item { Layout.fillWidth: true }
                Action { text: root.busy ? "Working…" : "Save & apply"; enabled: !root.busy && root.revision !== "" && sourceField.text.trim() !== "" && (root.ignoreTab || targetField.text.trim() !== ""); onClicked: root.request("save") }
            }
            }
            Text {
                text: root.collectionsTab && root.message === "Matching ignores capitalization. Select a rule to edit." ? "Turn collections on or off. Changes apply automatically." : root.message
                textFormat: Text.PlainText
                color: root.failed ? Color.urgent : Color.foreground
                opacity: root.failed ? 1 : 0.75
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                font.pixelSize: Style.font.caption
            }
        }
    }
    component Field: Controls.TextField {
        color: Color.foreground
        placeholderTextColor: Qt.alpha(Color.foreground, 0.45)
        selectionColor: Color.accent
        selectedTextColor: Color.background
        font.family: Style.font.family
        implicitHeight: Style.space(40)
        background: Rectangle {
            color: Qt.alpha(Color.foreground, 0.04)
            radius: Style.cornerRadius
            border.color: parent.activeFocus ? Color.accent : Qt.alpha(Color.foreground, 0.25)
            border.width: 1
        }
    }
    component Action: Controls.Button {
        font.family: Style.font.family
        implicitHeight: Style.space(36)
        contentItem: Text { text: parent.text; color: Color.foreground; opacity: parent.enabled ? 1 : 0.4; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter; font: parent.font }
        background: Rectangle { radius: Style.cornerRadius; color: parent.hovered ? Qt.alpha(Color.accent, 0.25) : Qt.alpha(Color.foreground, 0.08); border.width: parent.activeFocus ? 1 : 0; border.color: Color.accent }
    }
}
