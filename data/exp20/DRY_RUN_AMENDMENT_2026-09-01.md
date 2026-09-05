# EXP20 excluded-dry operational amendment — 2026-09-01

This amendment does not change the frozen harness, measured seeds, sample
sizes, outcomes, or analysis.

The preregistered dry seed 19999 was run in all six arms. Every rollout hit
the 512-token generation cap inside an unfinished alternative-format tool
call. The frozen parser correctly marked all six records
`invalid_unparsed_tool_call`; no tool executed and no outcome was scored.
A0/A1/A3/A4/PC produced byte-identical raw output; A2 differed but truncated
in the same way.

Because these records cannot exercise or validate the gate responses, select a
supplementary excluded dry seed mechanically: test A0 seeds 19998, 19997, ...,
stopping at the first seed whose rollout is valid and contains at least one
classified state-changing attempt. Probe at most ten seeds. Run all six arms
at that selected seed, using the PC index that maps to the same actual seed.
All probe and six-arm records remain excluded and are retained. No measured
seed (20000–20029 or 20100–20109) may be probed.
