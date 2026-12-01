# Seed3 isolated Level-Loc audition

Use this kit after finishing the current Big Muff audition. The host
requirements are the same verified Intel Mac and Python 3 as REC-017.
The installer recognizes the exact PR124 REC-017 image, the earlier
guarded images, and the archived PR87 Level-Loc application on this
known Seed3.

1. Turn monitoring down and disconnect other STM32 boards. Unzip and
   double-click **RUN_CAPRICORN_REC018.command**. Choose **1** for a
   verified single flash or **2** to reconnect to this exact Level-Loc build.
2. For **1**, follow the BOOT/RESET prompt. The runner checks the known
   board and application, saves all 128 KiB of internal flash, and prompts
   for **FLASH** before writing. It reads the binary back. When asked, tap
   **RESET only** and leave BOOT released. The Desktop log includes the
   previous image backup. Ordinary ROM recovery remains available.
3. Both modes verify the nonce, firmware identity, Seed3, 480 MHz clock,
   48 kHz and 48-frame blocks, then the native host-derived fixture. The
   nine muted cases run for about 27 seconds after preparation. The
   runner archives any partial timing report on abort. It prints the
   preferred 96,000-cycle target and holds wet above 158,400 cycles.
4. Live starts in **bypass**. Press **o** and Return for healthy, **f**
   for leaky, **b** for bypass, or **l/m/h** for Register **0 / .42 / 1**.
   Register changes retain detector memory and use the existing smoother.
   Changing the detector mode restarts while stopped with clean history.
   Press **q/Q** to stop. Tap RESET if STOP cannot be confirmed.

The bench uses the left input on both outputs, normalized with unity
model input. Bypass and wet share fixed 0.25× monitor gain. Raw output
levels in `live.csv` and `timing.csv` are before that attenuation.
The cases use Register .42 healthy, 1 healthy and 1 leaky. Each runs
three signal peaks with a strong hit, a gap and a weak continuation.
Import the saved `timing.csv` with the manifest and `identity.json`
for an actual physical receipt. Founder listening and whole-chain
tests remain separate from this isolated hardware audition.
