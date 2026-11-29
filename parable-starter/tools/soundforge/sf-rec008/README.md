# Klon Seed3 circuit comparison kit

On the same bench Seed3 and Intel Mac running High Sierra, unzip and double-click **RUN_KLON.command**. Use the same Python 3.6+ and hash-checked Arduino dfu-util as the PR #104 kit. Turn down monitoring first.

1. Choose **1**. Hold BOOT, tap RESET, release BOOT.
2. When the launcher identifies and backs up the installed application, type **FLASH**. It recognizes the exact PR #104 app. It refuses unfamiliar images and the Daisy bootloader.
3. After flash readback verification, tap **RESET only**, then press Return. The running firmware identifies itself over CDC and performs the 18,432-sample startup comparison.
4. Expect about **108 seconds** for four groups of nine muted cases. A row prints every three seconds. The groups are uninstrumented PR #104, uninstrumented optimized circuit, PR #104 attribution, and optimized circuit attribution. A failed startup comparison allows only the two PR #104 groups (about 54 seconds). Deadline or numerical faults stop the run and latch mute.
5. The midpoint PR #104 FIR path goes live when the run completes. Enter **b/o** for PR #104 FIR/optimized circuit, **l/m/h** for Gain, **d** to repeat the diagnostic or **q/Q** to close the monitor. Press Return after each key. To mute the board, tap RESET with BOOT released. Choose **2** to reconnect without reflashing.

The Desktop ZIP contains comparison and attribution CSVs, raw CDC and ROM-DFU readback and identity logs. Synthetic test cases exercise the audio callback with output muted. Compare the uninstrumented peaks to judge savings. Attribution instruments one in 32 callbacks. The timing boundary and audio scales match PR #104 and exclude libDaisy DMA and conversion.
