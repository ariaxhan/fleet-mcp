## What happened

Aria reported from her iPhone (Nov 17, 19:58 PT, Nexus Office app, Chat tab) with a screenshot: the Ask widget is stuck showing the #1164 verification probe and will not let her have a real conversation.

The probe exchange is visible in the conversation:
- Her message: "Reply with exactly ASK_WIDGET_1164_OK. Do not use tools or change files."
- Codex reply: "ASK_WIDGET_1164_OK"

Her words: "the direct msg widget is showing 'reply with exactly ASK_WIDGET_1164_OK' and wont let me have a real conversation. do you see it previously in this convo? can you fix the widget? and i wanna be able to copy paste, i cant copy my own messages. i can copy yours. weird"

Two more defects in the same screenshot:
- She cannot copy her own messages. Copy works on assistant messages but not on her own bubbles.
- Her message about the widget was eaten by a restart: the app shows "Interrupted by an Office restart. Send it again." The sent text was lost.

## Context

- #1164 ("Add a widget for direct interaction with the Ask chat") is CLOSED. Its acceptance included "Verified live on the phone (installed widget, real message and reply)". The ASK_WIDGET_1164_OK probe was its verification traffic.
- The probe now sits in her real Ask conversation history and the widget surfaces it instead of a usable conversation.
- Whether the stuck surface is the home-screen widget, the in-app Chat tab, or both: reproduce on the phone and fix wherever the probe is surfacing.
- Aria is actively using the app on her iPhone again (screenshot 19:58 PT Nov 17).
- Screenshot on file with main (Nov 17 19:58 PT, iPhone 16 Pro). Ask main for it if the lane needs the image.

## Acceptance

- [ ] The Ask widget shows her real conversation, not the ASK_WIDGET_1164_OK probe; she can send a message through the widget and get a reply
- [ ] The ASK_WIDGET_1164_OK probe exchange is removed from her Ask history (it is fleet test traffic, not her conversation)
- [ ] Verification/test traffic never surfaces in the widget or her real Ask history again (probe sessions kept separate, or cleaned up after verification)
- [ ] Her own messages are copyable, same as assistant messages (long-press copy on both)
- [ ] An in-flight message survives an Office restart: queued and sent, or the draft preserved in the input - never dropped with "Send it again"
- [ ] Verified live on the phone (real message and reply through the widget, copy on own message, restart during a send)

