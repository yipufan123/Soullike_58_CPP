"""Opt-in PIE startup check for the explicitly selected editor map."""
from ..Common import scenario
from ..Common.runtime import package, require_asset, world


class Smoke:
    name = "Blueprint project | PIE map ready"
    checks = 24

    def __init__(self, entry):
        if not entry.startswith("/Game/") or "." in entry or ".." in entry:
            raise ValueError("Supply the full /Game/ map package, without an object suffix")
        require_asset(entry)
        self.entry = entry
        self.results = {}
        self.state = "waiting for game world"
        self.done = False

    def advance(self):
        current = package(world(True))
        if not current:
            return
        if current != self.entry:
            raise AssertionError(f"Expected {self.entry}, loaded {current}")
        self.results["map"] = current
        self.done = True
        self.state = "map ready"


def start(entry):
    return scenario.start(Smoke(entry))
