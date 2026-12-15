"""Compatibility import: implementation lives in runner_sdk.mode."""
import sys
from runner_sdk import mode as _core
sys.modules[__name__] = _core
