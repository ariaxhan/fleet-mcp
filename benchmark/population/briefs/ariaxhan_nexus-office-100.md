Parent: #94. Prerequisites: #93 and the sandbox scheduler issue under #94.

Deliver one data-driven browser probe for Korean, English, and Spanish journeys.

Done:
- One shared journey definition runs in kr, en, and es locale variants from entry through the documented completion state.
- Each variant verifies locale routing, localized primary controls, persisted progress, completion state, and absence of fallback-locale text in asserted controls.
- Each run uses unique sandbox data and removes it after success, failure, or timeout.
- Failure evidence identifies locale, step, route, screenshot, and console errors.
- One repository check proves all three locale variants execute and that one localized assertion failure is reported with its locale and step.