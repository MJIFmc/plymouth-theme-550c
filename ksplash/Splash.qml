/*
 *  550C // 量子计算机 —— KDE 启动画面(ksplash)
 *
 *  与 plymouth 版的分工:
 *    plymouth 主题覆盖内核/initramfs 阶段;
 *    ksplash  覆盖 Plasma 会话启动阶段 —— 这一段能看到真实开机日志的
 *             快照(由 /usr/local/bin/550c-logfeed 从 /dev/kmsg 采集,
 *             每 2 秒重新生成 logdata.js)。
 *
 *  之所以把日志写进 logdata.js 而不是运行时读文件:Plasma 6 已经移除了
 *  PlasmaCore 的 dataengine(本机没有 executable 引擎),QML 拿不到进程
 *  输出;而 `import "x.js"` 是 QML 引擎的内建能力,一定可用。
 */

import QtQuick
import "logdata.js" as LogData

Rectangle {
    id: root

    color: "#00060a"

    // ksplash 会依次把 stage 设为 0..6
    property int stage: 0
    property int revealed: 0

    // 每秒闪两次的红点
    property bool blinkOn: true
    Timer {
        interval: 500
        running: true
        repeat: true
        onTriggered: root.blinkOn = !root.blinkOn
    }

    // 逐行"打"出日志
    Timer {
        interval: 55
        running: true
        repeat: true
        onTriggered: if (root.revealed < 64) root.revealed += 1
    }

    // ---------- 扫描线 ----------
    Item {
        anchors.fill: parent
        opacity: 0.5
        Repeater {
            model: Math.ceil(root.height / 4)
            Rectangle {
                x: 0
                y: index * 4
                width: root.width
                height: 1
                color: "#14c8f0e8"
            }
        }
    }

    // ---------- 顶部 ----------
    Text {
        x: 46
        y: 30
        text: "◢ 550C  //  QUANTUM COMPUTER"
        color: "#dcfdfe"
        font.family: "monospace"
        font.pixelSize: 16
    }
    Text {
        x: root.width - width - 46
        y: 30
        text: "UEG · CN-BJ-07"
        color: "#33858f"
        font.family: "monospace"
        font.pixelSize: 16
    }
    Text {
        x: root.width - width - 200
        y: 32
        text: "● REC"
        color: "#e05030"
        opacity: root.blinkOn ? 1.0 : 0.15
        font.family: "monospace"
        font.pixelSize: 13
    }
    Rectangle {
        x: 46
        y: 60
        width: root.width - 92
        height: 1
        color: "#33858f"
        opacity: 0.6
    }

    // ---------- 日志区 ----------
    Column {
        id: logColumn
        x: 46
        y: 78
        width: root.width - 92
        height: root.height - 78 - 120
        spacing: 3
        clip: true

        property var src: LogData.lines
        // 只显示最后 26 行
        property int base: Math.max(0, src.length - 26)

        Repeater {
            model: Math.max(0, Math.min(root.revealed, 26,
                                        logColumn.src.length - logColumn.base))
            Text {
                width: logColumn.width
                elide: Text.ElideRight
                text: "› " + logColumn.src[logColumn.base + index]
                color: {
                    var s = text;
                    if (s.indexOf("panic") >= 0 || s.indexOf("error") >= 0
                        || s.indexOf("Failed") >= 0 || s.indexOf("failed") >= 0)
                        return "#e04f30";
                    if (s.indexOf("squashfs") >= 0 || s.indexOf("loop") >= 0
                        || s.indexOf("EXT4-fs") >= 0 || s.indexOf("systemd") >= 0)
                        return "#dcfdfe";
                    if (s.indexOf("warn") >= 0 || s.indexOf("Warn") >= 0)
                        return "#e8a020";
                    return "#9ee9e4";
                }
                font.family: "monospace"
                font.pixelSize: 14
            }
        }
    }

    // ---------- 底部 ----------
    Rectangle {
        x: 46
        y: root.height - 74
        width: root.width - 92
        height: 1
        color: "#33858f"
        opacity: 0.6
    }

    Text {
        x: 46
        y: root.height - 62
        text: "◇ 正在启动 Plasma 会话 … (stage " + root.stage + ")"
        color: "#e8a020"
        font.family: "monospace"
        font.pixelSize: 15
    }

    // 进度条
    Rectangle {
        x: 46
        y: root.height - 34
        width: root.width - 220
        height: 14
        color: "transparent"
        border.color: "#2d6b73"
        border.width: 1

        Rectangle {
            x: 1
            y: 1
            height: parent.height - 2
            width: Math.max(0, (parent.width - 2)
                               * Math.min(1.0, root.stage / 6.0))
            color: "#4fd1c5"
        }
    }
    Text {
        x: root.width - 160
        y: root.height - 36
        text: "550C-QUANTUM-0"
        color: "#1a4a50"
        font.family: "monospace"
        font.pixelSize: 12
    }
    Text {
        x: 46
        y: root.height - 16
        text: "STAGE LINK NODE 00/47  ·  PRIORITY OVERRIDE"
        color: "#1a4a50"
        font.family: "monospace"
        font.pixelSize: 12
    }
}
