/* Diagnostic link for ISA replay. No vector table, SDK or board initialization. */
ENTRY(render_block)
MEMORY {
    FLASH (rx)  : ORIGIN = 0x08000000, LENGTH = 128K
    SRAM  (rw)  : ORIGIN = 0x24000000, LENGTH = 64K
}
SECTIONS {
    .text : { *(.text*) *(.rodata*) } > FLASH
    .data : { *(.data*) } > SRAM AT> FLASH
    .bss (NOLOAD) : { *(.bss*) *(COMMON) } > SRAM
    /DISCARD/ : { *(.ARM.exidx*) *(.comment*) }
}
