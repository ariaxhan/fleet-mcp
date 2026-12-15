"""Compatibility import: implementation lives in runner_sdk.triage."""
import sys
from runner_sdk import triage as _core
sys.modules[__name__] = _core
