# NUCLEO_H563ZI SPI1 route selection. No external wiring is required.
import sys

if sys.implementation._build != "NUCLEO_H563ZI":
    print("SKIP")
    raise SystemExit

from machine import Pin, SPI


def assert_spi1(*pins):
    for pin in pins:
        assert "mode=Pin.ALT," in repr(pin) and "alt=Pin.AF5_SPI1" in repr(pin), pin


def assert_input(*pins):
    for pin in pins:
        assert "mode=Pin.IN)" in repr(pin), pin


def reject(configure, *args, **kwargs):
    try:
        configure(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("accepted invalid SPI pins")


default = (Pin.cpu.A5, Pin.cpu.G9, Pin.cpu.B5)
alternate = (Pin.cpu.B3, Pin.cpu.A6, Pin.cpu.D7)
spi = SPI(1, sck=default[0], miso=default[1], mosi=default[2])
try:
    assert_spi1(*default)
    spi.init(sck=alternate[0], miso=alternate[1], mosi=alternate[2])
    assert_spi1(*alternate)
    assert_input(*default)
    spi.init(baudrate=1_000_000)
    assert_spi1(*alternate)

    # Wrong role on SPI1, one GPIO assigned to two roles, and no SPI1 AF.
    settings = repr(spi)
    reject(spi.init, baudrate=20_000_000, miso=alternate[2], mosi=alternate[1])
    reject(spi.init, sck=alternate[1])
    reject(SPI, 1, sck=default[0], mosi=Pin.cpu.C13)
    assert repr(spi) == settings
    assert_spi1(*alternate)
    assert_input(*default)
    spi.write(b"\xa5")

    # Constructor options overlay board defaults, not the active route.
    SPI(1, miso=alternate[1])
    assert_spi1(default[0], alternate[1], default[2])
    assert_input(alternate[0], alternate[2])
    SPI(1)
    assert_spi1(*default)
    assert_input(*alternate)
finally:
    spi.deinit()

assert_input(*default)
print("SPI routes OK")
