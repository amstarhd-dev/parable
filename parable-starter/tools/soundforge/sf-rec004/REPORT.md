# SF-REC-004 — Seed3 live Klon and muted callback diagnostics

Issue [#97](https://github.com/amstarhd-dev/parable/issues/97). Stacked on audition commit `180100096222521a3777e2f3bec85889c6c7d889` from PR #96. The two gray-box source files were checked byte for byte against that commit. One standalone image runs live mono or nine muted callback measurements. [Bench instructions](README.md)

[Download the Intel Mac bench ZIP](https://github.com/amstarhd-dev/parable/raw/refs/heads/research/sf-rec-004-klon/parable-starter/tools/soundforge/sf-rec004/klon-seed3-v1-361fa804.zip). ZIP SHA256 `4656d314d8fa700b06a7a43248be3912107cb730f4cb61944d7f04bd763044fc`. The package includes the 109,716-byte image and an executable .command. The previously used Python 3.6+ is required. The known flasher's Mach-O is x86_64, minimum macOS 10.12, with system dylibs only. The runner reuses the exact bench binary if installed and fetches the same Arduino archive otherwise.

The boot path follows the official internal-flash PAR-009 recipe and PR86's ROM identity and CDC discovery. The known board must show serial `200364500000`, its ROM device path, and the internal flash descriptor. Full preflight readback must match an allowlisted bench app or an erased sector. The graph artifact was inspected and links in RAM, with a separate pinned Daisy bootloader. This kit refuses such a bootloader and all unfamiliar internal images. The only write is at `0x08000000`, capped at 128 KiB. The runner requires exact post-write byte readback before normal RESET, then verifies native UID format, chip family, 128 KiB capacity, Seed3, advancing DWT, clock/audio configuration and the nonce-bound running build. It has no ROM register upload, autonomous resets, flash retries, or option-byte operations. The supported preflight and verification upload address is internal flash, distinct from the old failed MMIO requests.

## Actual checks

- ARM cross-link with pinned libDaisy `1289a000bc29dae1bc0ed4129cfa2df40ef71574`, xPack GCC 14.2.1 and the official unedited BOOT_NONE linker. ELF entry `0x08000769`. Linker usage: 109,716 B flash, 51,896 B AXI RAM, 16,384 B D2 DMA, 12 B backup RAM, 0 B DTCM statics. Standard SDK newlib stub and RWX program segment warnings were present.
- Three prepared frozen 2× instances run at Gain 0/.5/.95, Treble/Level .5. The stack spans DTCM `0x20000000..0x20020000` with no statics in that span. The link and runtime checks require at least 64 KiB free before preparation. Direct compiler frames are 7,976 B for prepare, 19,056 B for prepareMode and 64 B for the callback, excluding callees. Preparation runs before audio or USB CDC and has separate elapsed cycles in the identity report. No physical high-water observed.
- The original PR96 host model sanity suite passed against the exact staged firmware source. Its small-signal CSV reproduced byte for byte. The Python runner's three focused tests passed, including unknown/wrong device refusal, readback sequencing and rejecting incomplete or safety-faulted diagnostics. No physical flash/CDC or High Sierra launch was performed here.
- The 480,000 nominal DWT cycles per callback include the real user callback body, with boundaries in the bench instructions. Goals of 48,000–96,000 cycles and exceptional 158,400 require physical evidence. No whole-patch claim. If an overrun, invalid sample, numerical reset, or wrong block length is seen the current capture ends and audio stays muted until a board reset.

## Reproduce

Use the existing pinned SDK/toolchain cache produced by the repository firmware procedure:

```sh
S=parable-starter/tools/soundforge
B=/tmp/rec004-build
python3 "$S/sf-rec004/build.py" --sdk "$LIBDAISY" --arm "$ARM_BIN" \
  --source "$S/sf-rec003" --out "$B"
# Fetch seed3_runner.py and hardware.py from
# 4c42af33139337501696bad13c19e588624da2b3:parable-starter/tools/resources/
# into HELPERS. The packager verifies their exact hashes.
python3 "$S/sf-rec004/package.py" --build "$B" --helpers "$HELPERS" --zip /tmp/klon-kit.zip
PYTHONPATH="$HELPERS:$S/sf-rec004" python3 -m unittest discover -s "$S/sf-rec004" -p test_runner.py -v
```
