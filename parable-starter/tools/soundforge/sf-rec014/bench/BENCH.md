# LabRAT Seed3 bench kit

Use the Intel High Sierra Mac and the Seed3 that ran the PR #116 TS808 kit.
This image provides the behavioral LabRAT and bypass.

1. Turn monitoring down and unplug any other STM32 boards. Unzip the package
   and double-click **RUN_LABRAT.command**. Use the same Python 3.6+ and
   dfu-util as before. Choose **1** to verify and flash once, or **2** to
   reconnect to this exact firmware without writing.
2. Follow the manual BOOT/RESET directions. The runner backs up internal
   flash and checks that it contains the pinned PR #116 or #114 app, or this
   exact image. Type **FLASH** when prompted to authorize the one write.
   It checks the flashed bytes. Then tap **RESET only**, with BOOT released,
   and press Return.
3. The application verifies build, Seed3, chip, clock, rate and its own
   stopped host fixture over nonce-bound CDC. Nine muted cases of 3,000
   callbacks each take about 27 seconds after preparation. Each case reports
   an unprofiled peak and mean over 2,906 blocks. Every 32nd block profiles
   the kernel against the callback body. A 380,000-cycle soft guard mutes
   on an overrun and preserves the partial receipt.
4. If the nine cases pass at or below 158,400 cycles, live starts on bypass.
   The preferred 96,000-cycle threshold is reported separately. Enter
   **o** for LabRAT, **b** for bypass, **l/m/h** for Distortion and **q/Q**
   to stop and archive. Press Return after each command. If the connection
   closes unexpectedly, press RESET to stop audio. Manual ROM recovery is
   available as before.

Filter is .5 and Volume .7. ADC full-scale maps to 0.2 model V, with muted
synthetic cases up to 0.4 model V. Monitor gain is .25. These software
calibrations have no measured analog voltage correspondence. The callback
body excludes some SDK and interrupt overhead. Timing here qualifies an
isolated bench trial. Physical results and independent listening remain
pending. Whole-chain load has its own admission gate.
