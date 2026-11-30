# RAT Seed3 comparison

Use the same known Seed3 and Intel Mac with macOS 10.13, Python 3.6 or later and the verified Arduino dfu-util. Turn down monitoring. Unzip and double-click **RUN_RAT.command**.

1. Choose **1**. Hold BOOT, tap RESET, release BOOT. After the launcher confirms a known app and saves its backup, type **FLASH**. The exact PR108 image is recognized.
2. After readback verification, tap **RESET only**, then press Return. Native board identity and the stopped 18,432-sample null must be checked. A failed null holds the optimized mode and leaves the PR108 mode available.
3. Allow about **108 seconds after identity**. Four groups of nine muted cases compare uninstrumented PR108, uninstrumented optimization, corrected PR108 attribution, and corrected optimized attribution. One row prints every three seconds. A failed null runs only the two PR108 groups (54 seconds). A detected callback deadline or numerical fault mutes and stops.
4. For guitar, press **b** for PR108, **o** for the optimized RAT, **l/m/h** for Distortion .02/.35/.9, **d** to repeat diagnostics, or **q/Q** to close the monitor. Press Return after the key. RESET with BOOT released mutes the board. Launcher **2** reconnects without a write.

The Desktop log ZIP includes raw CDC, attribution and comparison CSVs, identity and flash backups. Use uninstrumented callback peaks for timing comparisons. Attribution includes clock overhead and a separate sampled total, plus empty clock pairs for context. The ADC and monitor levels and Filter .5 / Volume .7 settings match PR108.
