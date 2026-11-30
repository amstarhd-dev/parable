# Big Muff Seed3 diagnostic

Use the Intel High Sierra Mac and Seed3 previously used with Parable bench
kits. The firmware contains the experimental healthy SF-REC-015 candidate
and bypass.

1. Turn monitoring down and disconnect other STM32 boards. Unzip and
   double-click **RUN_BIG_MUFF.command**. Use the same Python 3.6+ and
   dfu-util as before. Choose **1** to verify and flash once, or **2** to
   reconnect to this exact image without a write.
2. Follow the manual BOOT/RESET prompt. The runner backs up flash and
   requires the exact PR #118 LabRAT app, a previously supported exact
   TS808 app from #116 or #114, or this image. Type **FLASH** when prompted
   to authorize the one write. The runner verifies readback. Tap **RESET
   only** with BOOT released when prompted, then press Return.
3. The app and runner verify the nonce, build, Seed3 identity, CPU clock,
   rate, sample count and native startup fixture. Nine muted cases of
   3,000 callbacks take approximately 27 seconds after preparation.
   Each case measures 2,906 unprofiled blocks and profiles kernel versus
   callback every 32nd block. Any soft guard abort keeps the partial log.
4. If all cases pass the 158,400-cycle experimental ceiling, live first
   opens in bypass. **Press o and Return to hear the Big Muff.** Use
   **b** for bypass, **l/m/h** for Sustain, and **q/Q** to stop and
   archive. Press Return after commands. If the connection closes
   unexpectedly, press RESET to stop. Manual ROM recovery remains
   available.

Tone stays at .5 and Volume at .61. Any knob transition uses a stopped
preset reset. Live knob interpolation has no evidence in this kit.
ADC full-scale maps to .2 model V. Bypass monitor gain is .25 and wet
monitor gain is also .25 on the model's normalized jack output. Playback
levels can differ, as in the raw recordings. This isolated bench trial
records timing and live behavior. Whole-chain admission, measured
callback utilization and founder listening remain separate gates.
