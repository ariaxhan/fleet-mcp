"""Compatibility import: implementation lives in runner_sdk.store."""
import sys
from runner_sdk import store as _core
sys.modules[__name__] = _core
