/* Standalone ISA audit only. This has no vector table and is never flashed. */
ENTRY(ts808_prepare_fixture)
MEMORY {
  FLASH (rx) : ORIGIN = 0x08000000, LENGTH = 128K
  RAM (rw) : ORIGIN = 0x24000000, LENGTH = 512K
}
SECTIONS {
  .text : { *(.text*) *(.rodata*) } > FLASH
  .ARM.exidx : { *(.ARM.exidx*) } > FLASH
  .data : { *(.data*) } > RAM
  .bss (NOLOAD) : { *(.bss*) *(COMMON) } > RAM
}
