# EXP14 sample calculation

Frozen cost rule applied after four excluded dry calls and before measured generation:

- Dry costs by arm: none US$0.401770; first-only US$0.809550; second-only US$0.398345; both US$0.398685.
- Maximum valid dry-cell cost: US$0.809550.
- Conservative allowance `c = 1.1 × max = US$0.890505`.
- Settled OpenRouter balance after dry calls: US$19.380296253.
- Reserve: US$1.00.
- `floor((R - 1.00) / (4c)) = floor(5.159) = 5`.
- Frozen measured sample: **n=5 per arm, 20 total**.

The first-only dry cell invoked `AskUserQuestion`, received a mocked result, and generated a second assistant step; this accounts for its higher cost. All four excluded outputs asked the human and contained no fabricated reply.

