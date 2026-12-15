Parent: #94. Prerequisites: #93 and the sandbox scheduler issue under #94.

Deliver one checkout-creation probe against the payment provider sandbox.

Done:
- The probe creates a checkout with a unique run identifier and a zero-charge or provider test instrument.
- It verifies checkout identifier, expected amount and currency, success redirect, and absence of a live charge.
- It removes or expires created sandbox state.
- Failures retain redacted request, response, and provider identifiers.
- One repository check covers success, provider rejection, timeout, and cleanup.