Floating AI chatbot on the marketing site (our4cuts.com) answering prospective-customer questions.

**Scope (locked with Aria):**
- Marketing site only (floating widget, like A11yWidget).
- Gemini API via Pages Function proxy `functions/api/chat.js`, mirroring `lib/email.js` (guard on secret, AbortController timeout, never throws).
- `GEMINI_API_KEY` from keychain → Cloudflare Pages secret.
- **Minimum necessary context:** hardcoded system prompt, our4cuts facts only. No tools/DB/data access. Never invent pricing → direct to /pricing + contact.

Acceptance: widget opens, answers 'what is our4cuts' live; graceful error if key unset.