ENTRY(_start)

MEMORY
{
  RAM (rwx) : ORIGIN = 0x00100000, LENGTH = 256K
}

SECTIONS
{
  .text :
  {
    KEEP(*(.text.start))
    *(.text*)
  } > RAM

  .rodata :
  {
    *(.rodata*)
  } > RAM

  .data :
  {
    *(.data*)
  } > RAM

  .bss :
  {
    *(.bss*)
    *(COMMON)
  } > RAM

  _stack_top = ORIGIN(RAM) + LENGTH(RAM);
}
