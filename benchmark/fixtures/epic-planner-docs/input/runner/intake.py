"""Compatibility import: implementation lives in runner_sdk.intake."""
import sys
from runner_sdk import intake as _core
sys.modules[__name__] = _core
