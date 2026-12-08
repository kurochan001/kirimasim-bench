ENTRY(_start)

MEMORY
{
  RAM (rwx) : ORIGIN = 0x00100080, LENGTH = 256K - 0x80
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
