## Summary

Intermittent mobile recorder stops can discard buffered chunks or produce a zero-byte Blob. The upload API rejects that body with 400, and the durable queue permanently removes it.

## Acceptance

- [ ] Preserve valid buffered chunks when MediaRecorder is already inactive.
- [ ] Never enqueue a zero-byte recording.
- [ ] Log empty upload rejection with venue and media type.
- [ ] Regression passes in Chromium and iPad WebKit.

## Evidence

Don Melt currently has 19 visible strips and 12 videos. The seven missing videos are interleaved with successes on the same two devices; five still produced story artifacts.