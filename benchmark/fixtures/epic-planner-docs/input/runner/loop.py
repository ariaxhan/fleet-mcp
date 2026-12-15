"""Compatibility import: implementation lives in runner_sdk.loop."""
import sys
from runner_sdk import loop as _core
sys.modules[__name__] = _core
