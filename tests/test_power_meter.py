from datetime import datetime, timedelta

from monitor.system.power import RaplMeter


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def monotonic(self):
        return self.t

    def sleep(self, seconds):
        self.t += seconds

    def now(self):
        return datetime(2026, 1, 1) + timedelta(seconds=self.t)


class FakeReader:
    def __init__(self, values):
        self.values = list(values)
        self.i = 0

    def read_uj(self):
        value = self.values[min(self.i, len(self.values) - 1)]
        self.i += 1
        return value


def test_prime_then_interval_delta():
    clock = FakeClock()
    meter = RaplMeter(
        FakeReader([1_000_000, 2_000_000, 62_000_000]),
        clock,
        prime_seconds=1.0,
    )
    assert meter.read_watts() == 1.0  # 1 J / 1 s
    clock.t += 60
    assert meter.read_watts() == 1.0  # 60 J / 60 s


def test_counter_wrap_rebaselines():
    clock = FakeClock()
    meter = RaplMeter(FakeReader([5_000_000, 4_000_000]), clock, prime_seconds=0.0)
    assert meter.read_watts() is None  # first sample only sets baseline
    clock.t += 10
    assert meter.read_watts() is None  # energy went backwards -> wrap


def test_missing_reader_returns_none():
    class NoneReader:
        def read_uj(self):
            return None

    meter = RaplMeter(NoneReader(), FakeClock(), prime_seconds=0.0)
    assert meter.read_watts() is None
