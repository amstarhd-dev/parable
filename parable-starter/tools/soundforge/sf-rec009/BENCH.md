# RAT Seed3 recovery bench

Use the same bench board and Intel Mac running macOS 10.13 with Python 3.6+ and the verified Arduino dfu-util. Turn monitoring down. Unzip and double-click **RUN_RAT.command**.

1. Choose **1**. Hold BOOT, tap RESET, release BOOT. When the runner reports a known application and has saved its backup, type **FLASH**. The exact PR #106 app is allowlisted.
2. After verified readback, tap **RESET only**, then press Return. The board checks its clock and identity and compares the candidate to the original RAT on 18,432 startup samples before enabling the RAT. This comparison runs before any audio callback.
3. Allow about **54 seconds after identity** for nine uninstrumented and nine sampled-attribution cases. One row prints about every three seconds. Output is muted throughout. A deadline overrun or numerical fault latches mute.
4. When the monitor starts, **l/m/h** select Distortion .02/.35/.9. **b/o** switch bypass/RAT, **d** repeats the muted diagnostic, and **q/Q** closes the monitor. Press Return after each key. RESET with BOOT released mutes the board. Use launcher selection **2** to connect again without another write.

Filter is .5 and Volume .7. The bench ADC-to-model input mapping is inherited as 0.2 model volts per digital full scale. Output uses the RAT's own jack/4 transfer and a common .25 monitor scale. Bypass uses the same scale and an input/4 feed. It is a dry bench function with no alignment compensation. The desktop ZIP contains raw CDC, identity, flash backups/logs, callback data and the sampled sections. Use uninstrumented cases for peak utilization. DMA and conversion costs are outside the DWT window.
