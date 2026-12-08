// The first processor workload of kirimasim-bench (docs/notes/m2b-proposal.md).
// It uses only the memory-mapped interface reported by the WSL2 machine:
// 0x00020000 output byte, 0x00020004 exit, 0x0002000c work count.

typedef unsigned int u32;
typedef unsigned char u8;

#define OUTPUT_REG ((volatile u8 *)0x00020000u)
#define EXIT_REG ((volatile u32 *)0x00020004u)
#define COUNT_REG ((volatile u32 *)0x0002000cu)

static const u32 initial[32] = {
  0x00112233u, 0x89abcdefu, 0x7f001234u, 0x00000001u,
  0xffffffffu, 0x12345678u, 0x0f0f0f0fu, 0x33333333u,
  0xdeadbeefu, 0x00000000u, 0x80000000u, 0x0000ffffu,
  0x55555555u, 0xaaaaaaaau, 0x01020304u, 0x10203040u,
  0x77777777u, 0x88888888u, 0x99999999u, 0x66666666u,
  0xcafebabeu, 0x0badf00du, 0x13579bdfu, 0x2468ace0u,
  0xfeedfaceu, 0x00000010u, 0x80000001u, 0x40000000u,
  0x20000000u, 0x10000000u, 0x08080808u, 0x04040404u
};

static void put_char(char c)
{
  *OUTPUT_REG = (u8)c;
}

static void put_text(const char *s)
{
  while (*s) {
    put_char(*s++);
  }
}

static void put_hex(u32 value)
{
  static const char digits[] = "0123456789abcdef";
  for (int shift = 28; shift >= 0; shift -= 4) {
    put_char(digits[(value >> shift) & 0x0fu]);
  }
}

static void put_dec(u32 value)
{
  char buffer[10];
  int used = 0;
  do {
    buffer[used++] = (char)('0' + value % 10u);
    value /= 10u;
  } while (value);
  while (used) {
    put_char(buffer[--used]);
  }
}

static void sort(u32 *values)
{
  for (int i = 1; i < 32; ++i) {
    u32 value = values[i];
    int j = i;
    while (j > 0 && values[j - 1] > value) {
      values[j] = values[j - 1];
      --j;
    }
    values[j] = value;
  }
}

static u32 crc32(const u32 *values)
{
  u32 crc = 0xffffffffu;
  for (int i = 0; i < 32; ++i) {
    crc ^= values[i];
    for (int bit = 0; bit < 32; ++bit) {
      u32 mask = 0u - (crc & 1u);
      crc = (crc >> 1) ^ (0xedb88320u & mask);
    }
  }
  return ~crc;
}

int main(void)
{
  u32 count = *COUNT_REG;
  u32 values[32];
  u32 sum = 0;
  u32 crc = 0;

  for (u32 iteration = 0; iteration < count; ++iteration) {
    for (int i = 0; i < 32; ++i) {
      values[i] = initial[i];
    }
    sort(values);
    for (int i = 0; i < 32; ++i) {
      sum += values[i];
    }
    crc = crc32(values);
  }

  put_text("ibex_sort n=");
  put_dec(count);
  put_text(" crc=");
  put_hex(crc);
  put_text(" sum=");
  put_hex(sum);
  put_char('\n');

  *EXIT_REG = 0;
  for (;;) {
    // The testbench ends the simulation after the exit write.
  }
}
