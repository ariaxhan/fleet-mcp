Source: Cloudflare changelog 2026-11-24 (Email Sending is now available on the Workers Free plan).

https://developers.cloudflare.com/changelog/post/2026-11-24-email-sending-workers-free/

What shipped: Workers Free accounts can now onboard sending domains and send email to verified destination addresses at no cost, via the Workers binding (env.EMAIL.send), REST API, or SMTP. Sends to verified addresses are free on every plan and do not count toward quota or daily limits. Sending to arbitrary addresses still needs the Workers Paid plan. Verified-recipient sends moved from Email Routing traffic to Email Sending traffic, with activity log, analytics, and message.delivered / message.bounced events.

Trial (staging only, no production change): bind Email Sending to one staging Worker and send a test alert to a verified destination address. Check delivery, the activity log and analytics, and whether a delivery/bounce event fires.

Proves: whether Workers can send alerts directly to Aria without a paid plan or a third-party mail service, and whether the activity log is good enough to replace the current Gmail/Buzz alert path for worker-originated alerts.

Owner: Nexus Office. Email Sending is not currently in use anywhere in the estate (mail runs on Gmail; no Worker has an EMAIL binding), so this is a new-capability trial, not a delta on a deployed version.

## Acceptance

- [ ] Test send result plus activity log and event evidence posted on this issue, with a recommendation to adopt or drop.
