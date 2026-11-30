# Behavioral TS808 Seed3 diagnostic

This kit targets the Intel High Sierra Mac and the Seed3 that ran PR #114.
The image contains the 2× behavioral TS808 and bypass. The reference simulator
stays offline. The timing and listening gates remain independent.

1. Lower the monitor volume and disconnect other STM32 boards. Unzip and
   double-click **RUN_TS808.command**. Choose **1** to flash or **2** to reconnect
   to this exact image without writing. Python 3.6 or later is required.
2. Follow the BOOT/RESET instructions. The runner saves internal flash and
   permits one confirmed write only after identifying the PR #114 image or
   this exact image. Type **FLASH** when prompted. Readback must match. Tap
   **RESET only** when prompted and press Return.
3. The app proves its build, Seed3, chip, clock, rate and stopped host fixture
   over nonce-bound CDC. Nine muted cases follow, 3,000 blocks per case,
   about 27 seconds after preparation. Peak and mean use 2,906 unprofiled
   blocks per case. Every 32nd block measures kernel versus callback body.
   A partial abort remains in the archived reports. A 380,000-cycle soft
   guard mutes immediately when its sample-level check fires.
4. Live starts on bypass when all nine cases pass at or below the experimental
   158,400-cycle ceiling. The preferred 96,000-cycle target is reported
   separately. Select **o** for TS808, **b** for bypass and **l/m/h** for
   Drive. Press **q**, then Return, to stop audio and save the report. If the
   connection closes unexpectedly, use RESET to stop. The original manual ROM
   recovery path is unchanged.

The model sees 0.2 V at full-scale ADC input, and muted cases go to 0.4 V.
Monitor gain is 0.25. These are software calibrations. Callback-body timing
excludes some SDK/ISR overhead. Physical startup, timing, playing dynamics,
founder listening approval and whole-chain headroom remain to be confirmed.
