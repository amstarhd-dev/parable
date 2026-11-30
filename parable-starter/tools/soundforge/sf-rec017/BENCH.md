# SF-REC-017 Big Muff bench kit

For the Intel High Sierra Mac and previously verified Parable Seed3.
Make a backup and run the muted timing checks before using the live trial.

1. Turn monitoring down and disconnect other STM32 boards. Unzip.
   Double-click **RUN_BIG_MUFF_REC017.command** and choose **1** to verify
   and flash once, or **2** to reconnect to this exact build without writing.
2. Follow the BOOT/RESET prompt. The tool backs up internal flash and checks
   for the exact PR122 Big Muff or an earlier allowlisted app from PR120,
   PR118, PR116 or PR114. Authorize the one write with **FLASH**. After readback
   matches, tap **RESET only**, with BOOT released.
3. The tool checks nonce, identity, clock, block size and the startup
   fixture. Nine muted cases of 3,000 callbacks take approximately
   27 seconds after preparation. Each reports 2,906 unprofiled callbacks
   and 94 samples of kernel/callback attribution. Partial results are
   saved on a soft abort. The 96,000-cycle target is reported separately.
4. If every muted case stays at or below 158,400 cycles, live starts in
   bypass. Press **o** and Return to hear the split-rate Muff, **b** for
   bypass, **l/m/h** for Sustain, and **q/Q** to stop and archive. Use
   RESET to stop audio if the terminal closes unexpectedly. Manual
   ROM recovery remains available.

Tone is fixed at .5 and Volume at .61. The switched Sustain presets
reset while stopped. The bright diagnostic pair used Tone .86 and
Sustain .82, so the blind archive supplies that exact comparison.
The wet and bypass monitor gains retain the previous calibration.
The new image is an isolated physical experiment. It needs its own timing
receipt and listening approval. Clear the same requirements on complete
chains before considering the 33% experimental ceiling for admission.
