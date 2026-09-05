# Exp8 protocol amendments

## Post-dry cost reallocation — 2026-09-01

The three excluded dry calls recorded these prompt lengths and costs:

- tail: 67,829 tokens, US$0.342045;
- mid: 152,275 tokens, US$0.765475;
- full: 205,486 tokens, US$1.031105.

The preregistered 10/5/5 measured allocation projected to US$12.41, exceeding the preregistered US$10 subject-cost ceiling. Before measured calls, allocation was reduced to tail n=10, mid n=4, full n=3. Projected measured cost is US$9.58. Contexts, subject configuration, outcomes, and review rules are unchanged. The launcher hash changes accordingly and is recorded below.


- Amended launcher SHA-256: `c249a16accbd2f5402fb203782c5ea7b2e675d69ce1500ba01603b26d41a8504`

## In-flight credit-guard retry block — 2026-09-01

The measured first pass produced 12 valid responses and five HTTP 402 failures. OpenRouter reported that the large concurrent requests would exceed available credit while other requests were still in flight. After all valid requests settled, the account retained US$10.83, enough to complete the five original manifest cells.

Failed receipts are preserved under `failed_first_pass/`. The same cells are retried sequentially, adding one transparent bounded attempt block without changing the prompt, model, provider, reasoning configuration, outcome, or sample index.
