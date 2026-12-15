The Talk to us about your booth button renders near-black on a near-black background, contrast 1.21.

Root cause is sitewide: .o4c a { color: inherit } is (0,1,1) and bare .btn-fill/.btn-out are (0,1,0), so every variant loses and inherits its band colour. Only a.btn-inv was patched. About page CTAs are black on coral instead of white.