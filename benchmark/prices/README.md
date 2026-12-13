# Price records

Codex rollouts carry no cost field (PRD 8.4). Cost is computed from tokens and the model price recorded at run
time. One JSON file per observation, passed to `fleetbench.py run --price-file`, and copied verbatim into each
run record so the scorer recomputes cost from the archived price, never from a later one.

```json
{"model": "gpt-6.1-sol", "observed_at": "<UTC ISO timestamp>", "source": "<URL or document where the price was read>",
 "uncached_input_per_mtok": 0.0, "cache_read_per_mtok": 0.0, "cache_write_per_mtok": 0.0, "output_per_mtok": 0.0, "currency": "USD"}
```

No price is committed here: a price that was not observed at run time would be an invented number. A missing
price makes the run's cost missing (reported as missing, never zero). Reasoning output tokens are a subset of
output tokens and are billed as output.
