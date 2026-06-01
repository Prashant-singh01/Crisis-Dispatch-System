#!/usr/bin/env python
from __future__ import annotations

import json
import sys

from crisis_dispatch_system.models import DisasterScenario
from crisis_dispatch_system.service import run_dispatch_scenario


def run() -> None:
    scenario = DisasterScenario()
    run_dispatch_scenario(scenario)


def train() -> None:
    raise NotImplementedError("Crew training is not configured for this project.")


def replay() -> None:
    raise NotImplementedError("Replay is not configured for this project.")


def test() -> None:
    raise NotImplementedError("Crew testing is not configured for this project.")


def run_with_trigger():
    if len(sys.argv) < 2:
        raise Exception("No trigger payload provided. Please provide JSON payload as argument.")

    try:
        trigger_payload = json.loads(sys.argv[1])
    except json.JSONDecodeError as exc:
        raise Exception("Invalid JSON payload provided as argument") from exc

    scenario = DisasterScenario.model_validate(trigger_payload)
    return run_dispatch_scenario(scenario)
