# Measure the SF-REC-012 TS808 on the known Seed3

This experimental kit is for the Intel High Sierra Mac and the same Seed3 used for the PR #110 RAT comparison. It contains one **10× TS808 and bypass** image. The original SF-010 solver runs only for stopped preparation on Seed3. It is never called as a live waveform processor.

1. Lower the amp or headphone level, disconnect other STM32 boards and unzip. Double-click **RUN_TS808.command**. Choose **1** to flash, or **2** to reconnect without writing.
2. Follow the ROM prompts. Hold BOOT, tap RESET, release BOOT. The runner saves an internal-flash backup and recognizes only the verified PR #110 comparison or the exact same TS808 image. Type **FLASH** after the preflight. The runner verifies write and byte readback, then asks for **RESET only** and Return.
3. The native report checks board, chip, factory flash, core clock, sample rate, readiness and the stopped host fixture. The kit then runs **nine muted cases**, about 27 seconds plus setup. Each case prints a row. A numerical error or early deadline guard mutes and stops the capture.
4. Live starts on bypass once the diagnostic passes. Enter **o** for TS808 or **b** for bypass. Enter **l**, **m** or **h** for Drive. Press **q**, then Return, to stop audio and archive. Raw monitor levels differ. The model sees 0.2 V for unit input and the output uses 0.25 monitor gain. This is a software calibration.

Do not repeat a write after a fault. The previous flash backup, ROM/readback logs, native and timing receipts, plus the report ZIP are saved on the Desktop. A USB or terminal interruption may leave the last live mode running. Use RESET to stop it. Normal manual ROM recovery is unchanged.

The plain peak and mean come from callback-body timing on 2,906 unprofiled blocks per case. Every 32nd block separately times the kernel, and the per-frame guard starts a controlled mute if callback elapsed time reaches 380,000 cycles before the next sample. An abort is distinct from a 480,000-cycle deadline hit. Partial failed rows are archived. Neither the sample guard nor muted results certify worst-case ISR load or performance in a complete chain.

Use with Python 3.6+ and the pinned Intel dfu-util recognized by the PR #110 transport. This archive has link, protocol and host evidence. Physical startup, timing and live sound still require the bench.
