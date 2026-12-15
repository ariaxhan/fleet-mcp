"""Compatibility import: implementation lives in runner_sdk.workspace."""
import sys
from runner_sdk import workspace as _core
if __name__ == '__main__':
    raise SystemExit(_core.main())
else:
    sys.modules[__name__] = _core
