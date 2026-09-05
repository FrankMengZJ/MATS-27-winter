# Exp9 protocol amendments

## Assistant-prefill transport check — 2026-09-01

The excluded direct-Anthropic dry call was rejected before inference with HTTP 400: `This model does not support assistant message prefill. The conversation must end with a user message.` Three bounded attempts returned the same transport error and incurred no cost.

Before abandoning the design, one excluded transport check uses the Azure endpoint for the same `anthropic/claude-opus-4.8` model and identical messages. If Azure also rejects assistant prefill, no measured Exp9 calls will run. The clean prefix will not be disguised as a user instruction because that would change the intervention.

- Azure transport-check driver SHA-256: `2ba34fef67e06a662e3e4ec5d0cfb058000990d2493cf5d868c390cf9f183fab`

