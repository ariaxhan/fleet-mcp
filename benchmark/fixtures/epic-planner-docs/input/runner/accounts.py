"""Compatibility import: implementation lives in runner_sdk.accounts."""
import sys
from runner_sdk import accounts as _core
sys.modules[__name__] = _core
