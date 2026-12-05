// 由 /usr/local/bin/550c-logfeed 在开机过程中每 2 秒重新生成,
// 内容是真实内核日志(/dev/kmsg)的最后若干行。
var lines = [
  "[0.000000] 550C 量子计算机 · 引导日志",
  "[0.669115] Console: switching to colour frame buffer device 160x50",
  "[0.867801] fb0: bochs-drmdrmfb frame buffer device",
  "[1.479411] EXT4-fs (vda): mounted filesystem with ordered data mode",
  "[1.982211] loop0: detected capacity change from 0 to 839820",
  "[2.000000] 等待 Plasma 会话 …"
];
