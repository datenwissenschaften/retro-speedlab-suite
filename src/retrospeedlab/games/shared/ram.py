Memory = bytes | bytearray

SIGN_BIT_16 = 0x8000
SIGN_BIT_24 = 0x800000
SIGN_BIT_8 = 0x80


def word(ram: Memory, address: int) -> int:
    return ram[address] | ram[address + 1] << 8


def set_word(ram: bytearray, address: int, value: int) -> None:
    ram[address] = value & 0xFF
    ram[address + 1] = value >> 8 & 0xFF


def signed_word(ram: Memory, address: int) -> int:
    value = word(ram, address)
    return value - 0x10000 if value & SIGN_BIT_16 else value


def triple(ram: Memory, address: int) -> int:
    return ram[address] | ram[address + 1] << 8 | ram[address + 2] << 16


def set_triple(ram: bytearray, address: int, value: int) -> None:
    ram[address] = value & 0xFF
    ram[address + 1] = value >> 8 & 0xFF
    ram[address + 2] = value >> 16 & 0xFF


def signed_triple(ram: Memory, address: int) -> int:
    value = triple(ram, address)
    return value - 0x1000000 if value & SIGN_BIT_24 else value


def signed_byte(ram: Memory, address: int) -> int:
    value = ram[address]
    return value - 0x100 if value & SIGN_BIT_8 else value


def set_byte(ram: bytearray, address: int, value: int) -> None:
    ram[address] = value & 0xFF
