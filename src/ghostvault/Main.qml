import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick.Dialogs

ApplicationWindow {
    id: win
    width: 460
    height: 800
    minimumWidth: 420
    minimumHeight: 700
    visible: true
    title: "GhostVault"
    color: "#141218"

    // Material You (dark, purple) palette
    readonly property color cSurface: "#1d1b20"
    readonly property color cHigh: "#2b2930"
    readonly property color cHigher: "#36343b"
    readonly property color cPrimary: "#d0bcff"
    readonly property color cOnPrimary: "#381e72"
    readonly property color cText: "#e6e0e9"
    readonly property color cSub: "#cac4d0"
    readonly property color cDim: "#938f99"
    readonly property color cError: "#f2b8b5"

    property string message: ""
    property bool isError: false
    property int attemptsLeft: -1
    readonly property bool setupMode: !backend.hasVault

    function clearForm() { pw1.text = ""; pw2.text = "" }
    function fail(m) { message = m; isError = true; shake.restart() }
    function submit() {
        if (backend.busy) return
        if (setupMode) {
            if (pw1.text.length < 10) { fail("Use at least 10 characters. The 4-try limit can't stop offline copies, so length matters."); return }
            if (pw1.text !== pw2.text) { fail("Passwords don't match."); return }
            backend.setupVault(pw1.text)
        } else {
            if (pw1.text.length === 0) return
            backend.unlock(pw1.text)
        }
    }

    // ---------- reusable pieces ----------
    component Btn: Rectangle {
        id: b
        property string text
        property bool primary: false
        signal clicked()
        Layout.fillWidth: true
        implicitHeight: 54
        radius: 27
        opacity: enabled ? 1 : 0.4
        color: primary ? (ma.pressed ? "#b69df8" : ma.containsMouse ? "#dccdff" : win.cPrimary)
                       : (ma.pressed ? "#44414a" : ma.containsMouse ? win.cHigher : win.cHigh)
        Behavior on color { ColorAnimation { duration: 120 } }
        Text {
            anchors.centerIn: parent
            text: b.text
            color: b.primary ? win.cOnPrimary : win.cText
            font.pixelSize: 15
            font.weight: Font.Medium
        }
        MouseArea {
            id: ma
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: b.clicked()
        }
    }

    component Field: TextField {
        id: f
        Layout.fillWidth: true
        implicitHeight: 54
        echoMode: TextInput.Password
        color: win.cText
        placeholderTextColor: win.cDim
        selectionColor: win.cPrimary
        selectedTextColor: win.cOnPrimary
        font.pixelSize: 15
        leftPadding: 20
        rightPadding: 20
        selectByMouse: true
        background: Rectangle {
            radius: 18
            color: win.cHigh
            border.width: f.activeFocus ? 2 : 0
            border.color: win.cPrimary
        }
    }

    // ---------- header ----------
    ColumnLayout {
        id: header
        anchors.top: parent.top
        anchors.topMargin: 34
        anchors.horizontalCenter: parent.horizontalCenter
        spacing: 6

        Image {
            source: Qt.resolvedUrl("ghostvault.svg")
            sourceSize.width: 256
            sourceSize.height: 256
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: 92
            Layout.preferredHeight: 92
            smooth: true
        }
        Text {
            text: "GhostVault"
            color: win.cText
            font.pixelSize: 28
            font.weight: Font.DemiBold
            Layout.alignment: Qt.AlignHCenter
        }
        Text {
            text: backend.unlocked ? "Unlocked"
                  : (win.setupMode ? "First run: choose your password" : "Four wrong tries and it's gone.")
            color: win.cSub
            font.pixelSize: 14
            Layout.alignment: Qt.AlignHCenter
        }
    }

    Item {
        id: content
        anchors.top: header.bottom
        anchors.topMargin: 28
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.leftMargin: 28
        anchors.rightMargin: 28
        anchors.bottomMargin: 28

        // ======== LOCKED ========
        ColumnLayout {
            anchors.fill: parent
            spacing: 14
            visible: !backend.unlocked

            Rectangle {
                Layout.fillWidth: true
                implicitHeight: cardCol.implicitHeight + 44
                radius: 28
                color: win.cSurface
                transform: Translate { id: tr }

                SequentialAnimation {
                    id: shake
                    NumberAnimation { target: tr; property: "x"; to: -12; duration: 50 }
                    NumberAnimation { target: tr; property: "x"; to: 12; duration: 70 }
                    NumberAnimation { target: tr; property: "x"; to: -8; duration: 60 }
                    NumberAnimation { target: tr; property: "x"; to: 0; duration: 50 }
                }

                ColumnLayout {
                    id: cardCol
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 22
                    spacing: 12

                    Text {
                        text: win.setupMode ? "Set a password" : "Enter password"
                        color: win.cText
                        font.pixelSize: 18
                        font.weight: Font.Medium
                    }
                    Field {
                        id: pw1
                        placeholderText: "Password"
                        enabled: !backend.busy
                        focus: true
                        onAccepted: win.setupMode ? pw2.forceActiveFocus() : win.submit()
                    }
                    Field {
                        id: pw2
                        visible: win.setupMode
                        placeholderText: "Repeat password"
                        enabled: !backend.busy
                        onAccepted: win.submit()
                    }

                    Row {
                        visible: !win.setupMode && win.attemptsLeft >= 0
                        spacing: 8
                        Layout.alignment: Qt.AlignHCenter
                        Repeater {
                            model: 4
                            Rectangle {
                                width: 12; height: 12; radius: 6
                                color: index < win.attemptsLeft ? win.cPrimary : "#601410"
                                Behavior on color { ColorAnimation { duration: 200 } }
                            }
                        }
                    }

                    Btn {
                        text: backend.busy ? "Working…" : (win.setupMode ? "Create vault" : "Unlock")
                        primary: true
                        enabled: !backend.busy
                        onClicked: win.submit()
                    }
                }
            }

            Text {
                Layout.fillWidth: true
                visible: win.message !== ""
                text: win.message
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                color: win.isError ? win.cError : win.cSub
                font.pixelSize: 13
            }

            Item { Layout.fillHeight: true }
        }

        // ======== UNLOCKED ========
        ColumnLayout {
            anchors.fill: parent
            spacing: 14
            visible: backend.unlocked

            Rectangle {
                Layout.fillWidth: true
                Layout.fillHeight: true
                radius: 24
                color: win.cSurface
                clip: true

                Text {
                    anchors.centerIn: parent
                    width: parent.width - 48
                    visible: list.count === 0
                    text: "Empty.\nAdd files below, or open the folder and drop things in."
                    color: win.cDim
                    font.pixelSize: 13
                    wrapMode: Text.WordWrap
                    horizontalAlignment: Text.AlignHCenter
                }
                ListView {
                    id: list
                    anchors.fill: parent
                    anchors.margins: 8
                    model: backend.items
                    clip: true
                    spacing: 2
                    delegate: Rectangle {
                        width: list.width
                        height: 46
                        radius: 14
                        color: hov.containsMouse ? win.cHigh : "transparent"
                        Behavior on color { ColorAnimation { duration: 100 } }
                        MouseArea { id: hov; anchors.fill: parent; hoverEnabled: true }
                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 14
                            anchors.rightMargin: 14
                            spacing: 10
                            Rectangle {
                                width: 10; height: 10; radius: modelData.isDir ? 3 : 5
                                color: modelData.isDir ? win.cPrimary : "#ccc2dc"
                            }
                            Text {
                                Layout.fillWidth: true
                                text: modelData.name
                                color: win.cText
                                font.pixelSize: 14
                                elide: Text.ElideMiddle
                            }
                            Text { text: modelData.size; color: win.cDim; font.pixelSize: 12 }
                        }
                    }
                }
            }

            Btn { text: "Open folder"; primary: true; onClicked: backend.openFolder() }
            Btn { text: "Add files (moves them in)"; onClicked: addFilesDlg.open() }
            Btn { text: "Add a folder (moves it in)"; onClicked: addFolderDlg.open() }

            Text {
                Layout.fillWidth: true
                visible: win.message !== ""
                text: win.message
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                color: win.isError ? win.cError : win.cSub
                font.pixelSize: 13
            }

            Btn { text: "Lock vault"; primary: true; onClicked: backend.lock() }
        }
    }

    // ---------- dialogs ----------
    FileDialog {
        id: addFilesDlg
        title: "Select files to move into the vault"
        fileMode: FileDialog.OpenFiles
        onAccepted: backend.addPaths(selectedFiles.map(function (u) { return u.toString() }))
    }
    FolderDialog {
        id: addFolderDlg
        title: "Select a folder to move into the vault"
        onAccepted: backend.addPaths([selectedFolder.toString()])
    }

    // ---------- backend events ----------
    Connections {
        target: backend
        function onFailed(msg, left) {
            win.attemptsLeft = left
            win.pw1Clear()
            win.fail(left >= 0 ? msg + " " + left + " attempt" + (left === 1 ? "" : "s") + " left." : msg)
        }
        function onWiped() {
            win.clearForm()
            win.attemptsLeft = -1
            win.message = "Too many wrong attempts. The vault has been destroyed."
            win.isError = true
        }
        function onInfo(m) { win.message = m; win.isError = false }
        function onUnlockedChanged() {
            if (backend.unlocked) { win.clearForm(); win.message = ""; win.attemptsLeft = -1 }
            else pw1.forceActiveFocus()
        }
    }

    Timer {
        interval: 1500
        running: backend.unlocked
        repeat: true
        onTriggered: backend.refreshItems()
    }
    Component.onCompleted: pw1.forceActiveFocus()
    function pw1Clear() { pw1.text = ""; pw1.forceActiveFocus() }

    // save + shred before the window goes away
    onClosing: function (close) {
        if (backend.unlocked) close.accepted = backend.lock()
    }
}
