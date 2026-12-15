User-requested fixes from the 2026-07-03 site review:

1. **Promo end date** - "limited time" promo wording had no end date. Set it to **September 30, 2026** everywhere (announcement bar, pricing, events, restaurants - en/ko/es).
2. **Strikethrough original prices** - original/promo prices extracted as one string ("$189$149"). Use `<s>` + explicit spacing so they can never read concatenated.
3. **Cancellation procedure** - order page said "cancel anytime" with no how-to. Added a cancellation note (email info@design-elf.com; hardware return + final CSV export on cancel) to /restaurants/order/.
4. **Phone required** - contact phone is now a required field on both order forms (/restaurants/order/, /events/order/), validated and transmitted.
5. **Contact form response note** - added "we reply as quickly as possible" note under the form heading (en/ko/es).
6. **About page** - hero image removed, headline enlarged and centered; Origins image replaced with the Design ELF logo (new asset public/assets/design-elf-logo.jpg).
