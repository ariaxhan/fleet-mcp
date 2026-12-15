"""Compatibility import: implementation lives in runner_sdk.agent."""
import sys
from runner_sdk import agent as _core
sys.modules[__name__] = _core
