From Aria's on-device pass of 1.3(7), epic #27. Priority: she asked for this fix explicitly.

Observed: tapping auto-selects the whole sentence; you can't use native iOS text selection; nothing shows what's about to be highlighted until it already is; highlighting a sub-sentence snippet doesn't work right.

Direction: align marking with native selection — use the user's actual selection range (with native handles/preview) as the highlight boundary, sentence granularity only as the tap fallback. Code: src/ui/reader.ts ~:213-260 (sentence-granular marking, build 6 decision).