Parent: #94. Prerequisite: #93.

Deliver one scheduler path for transactional probes outside the five-minute core.

Done:
- A disabled-by-default sandbox plan runs at a configured cadence no faster than hourly.
- The plan uses sandbox credentials and a unique run identifier.
- The five-minute core imports no transactional probe module and causes no transactional side effect.
- One repository check proves cadence bounds, timeout bounds, and isolation from the core.
- Operating documentation names enable, disable, retry, and retained evidence commands.