# Klon Seed3 FIR comparison kit

On the same bench Seed3 and Intel Mac running High Sierra, unzip and double-click **RUN_KLON.command**. Use the same Python 3.6+ and hash-checked Arduino dfu-util as the PR #102 kit. Turn down monitoring first.

1. Choose **1**. Hold BOOT, tap RESET, release BOOT.
2. When the launcher identifies the installed application and backs it up, type **FLASH**. It recognizes the exact PR #102 application. It refuses unknown images and the separate Daisy bootloader.
3. After readback verification, tap **RESET only**, then press Return. The running build identifies itself over CDC and performs its 18,432-sample startup null.
4. The four groups of nine muted cases take about **108 seconds after identity**. One row prints every three seconds. The groups are uninstrumented structured, uninstrumented optimized FIR, structured attribution, and optimized FIR attribution. If the null exceeds either acceptance limit or a safety counter differs, only the two structured groups run (about 54 seconds). Deadline or numeric faults stop the run and latch mute.
5. The midpoint structured Gain goes live when diagnostics finish. Enter **b/o** to switch structured/optimized FIR, **l/m/h** to change Gain, **d** to repeat diagnostics, or **q/Q** to exit the monitor. Press Return after each key. Closing the monitor leaves the board live. To mute at the bench, tap RESET with BOOT released. Choose **2** to reconnect without reflashing.

The Desktop log ZIP contains raw CDC, comparison and attribution CSVs, and ROM-DFU identity/readback logs. The synthetic test drives the actual audio callback with hardware output muted. DWT measures the user callback through calculation, statistics, buffer writes, and DSB, before final tally and safety mute. It excludes libDaisy DMA and conversion. Section timings use sampled, instrumented callbacks. Compare the uninstrumented peaks to judge savings.
