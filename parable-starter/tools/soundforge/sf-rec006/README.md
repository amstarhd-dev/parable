# Klon Seed3 structured-state bench kit

On the same Intel High Sierra Mac and Seed3 as PR100, unzip and double-click **RUN_KLON.command**. It uses the same Python 3.6+ and hash-checked Arduino dfu-util. Use the known bench board (ROM serial 200364500000) and turn monitoring down.

1. Choose **1**. Hold BOOT, tap RESET, release BOOT.
2. When the prior application is identified and backed up, type **FLASH**. The exact PR100 image is allowed. Unknown images and the separate Daisy bootloader are refused.
3. After byte verification, tap **RESET only**, then press Return. The running build identifies itself over CDC. The firmware runs 18,432 startup null samples with fixed absolute and relative error limits before allowing the new kernel.
4. Four groups of nine muted cases take about **108 seconds after identity**, with a row about every three seconds. They measure uninstrumented ordered baseline, uninstrumented structured, ordered attribution, and structured attribution. If the startup null fails, only the two ordered groups run (about 54 seconds). A deadline or numeric fault stops the run and latches mute.
5. When the run completes, midpoint ordered Gain goes live. Enter **b/o** for ordered/structured, **l/m/h** for Gain, **d** for diagnostics or **q/Q** to close the monitor. Each key takes Return. Closing the monitor leaves audio live. Board RESET with BOOT released starts muted. Choose **2** in the launcher to reconnect without another write.

The Desktop log folder and ZIP include raw CDC, comparison and attribution CSVs, and ROM DFU readback/identity logs. The artifact preserves the PR100 oversampling, FIR, controls and ADC/output scaling. Synthetic cases drive the actual user callback and mute hardware output; the reported diagnostic output levels are hypothetical monitor levels. The DWT boundary starts at callback entry and ends after sample calculation, statistics, buffer writes and DSB, before final tally and safety mute; it excludes the libDaisy DMA shim and conversion. The configured clock/rate/block guard and native build identity accompany logs.
