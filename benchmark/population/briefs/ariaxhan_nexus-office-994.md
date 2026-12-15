Cloudflare Tunnel 2026.11.0 extends URL normalization (it now handles semicolon-delimited path parameters before matching ingress rules). New cloudflared releases turn normalization on by default from 2027-02-08. Source: https://developers.cloudflare.com/changelog/product/tunnel/

Why it fits: the estate runs Cloudflare Tunnels; normalization changes how ingress rules match, which matters most for tunnels with rules requiring Cloudflare Access validation.

Check: inventory which estate hosts run cloudflared and their versions; upgrade to 2026.11.0; enable normalization on a staging tunnel first and test path-based routing, including paths containing semicolons and any Access-validation rules; then roll out.

What it would prove: the estate's tunnels keep routing correctly when URL normalization becomes the default on 2027-02-08, with no surprise ingress-rule mismatch.