# I2C1 route selection on a Nucleo with no I2C peripherals attached.
import sys

if sys.implementation._build not in ("NUCLEO_H563ZI", "NUCLEO_F429ZI"):
    print("SKIP")
    raise SystemExit

import errno
from machine import I2C, Pin

software = sys.implementation._build == "NUCLEO_H563ZI"
default = (Pin.cpu.B8, Pin.cpu.B9)
alternate = (Pin.cpu.B6, Pin.cpu.B7)


def assert_route(i2c, scl, sda):
    for role, pin in (("scl", scl), ("sda", sda)):
        assert role + "=" + pin.name() + "," in repr(i2c), i2c
        if software:
            assert "mode=Pin.OPEN_DRAIN" in repr(pin), pin
        else:
            assert "mode=Pin.ALT_OPEN_DRAIN" in repr(pin), pin
            assert "alt=Pin.AF4_I2C1" in repr(pin), pin


def assert_input(*pins):
    for pin in pins:
        assert "mode=Pin.IN)" in repr(pin), pin


def reject(configure, *args, **kwargs):
    try:
        configure(*args, **kwargs)
    except ValueError:
        return
    raise AssertionError("accepted invalid I2C configuration")


i2c = I2C(1, scl=default[0], sda=default[1])
try:
    assert_route(i2c, *default)
    i2c.init(scl=alternate[0], sda=alternate[1])
    assert_route(i2c, *alternate)
    assert_input(*default)
    i2c.init(freq=100_000)
    assert_route(i2c, *alternate)

    settings = repr(i2c)
    reject(i2c.init, scl=alternate[1], sda=alternate[0])
    reject(i2c.init, scl=Pin.cpu.B10)  # I2C2 SCL, not I2C1.
    reject(i2c.init, sda=alternate[0])
    reject(I2C, 1, scl=default[0], sda=Pin.cpu.C13)
    reject(i2c.init, scl=default[0], sda=default[1], freq=0)
    assert repr(i2c) == settings
    assert_route(i2c, *alternate)
    assert_input(*default)

    if software:
        # Add internal pull-ups to exercise the software bus without wiring.
        for pin in alternate:
            pin.init(Pin.OPEN_DRAIN, Pin.PULL_UP, value=1)
    try:
        i2c.writeto(0x77, b"\xa5")
    except OSError as exc:
        assert exc.args[0] == errno.ENODEV, exc
    else:
        raise AssertionError("unexpected device at address 0x77")

    I2C(1, sda=alternate[1])
    assert_route(i2c, default[0], alternate[1])
    assert_input(alternate[0])
    I2C(1)
    assert_route(i2c, *default)
    assert_input(*alternate)
finally:
    i2c.deinit()

assert_input(*default)
try:
    i2c.writeto(0x77, b"\xa5")
except OSError as exc:
    assert exc.args[0] == errno.EIO, exc
else:
    raise AssertionError("transferred on a deinitialised bus")

print("I2C routes OK")
