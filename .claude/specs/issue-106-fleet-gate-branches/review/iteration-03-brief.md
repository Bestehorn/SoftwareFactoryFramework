# Design review iteration 03 — delta brief (issue #106)

At iteration 02, five lanes were READY: spec-review, standards, best-practice, security and devops. test-architect
raised one B finding (B5): AC-3.1 required the `Phase: PARKED` / `PARKED_ON: drain` instruction in every refusal,
although D6's no-state variant leaves it out, and the no-state test row checked neither the stop path nor
`SESSION verdict`.

The iteration-02 revision restated AC-3.1 so that the append instruction holds only when a state file is named.
The no-state row now also checks the stop path and `SESSION verdict`, and the AC-3.1 oracle row in § Correctness
Properties matches. The revision also applied the cost-free C and D items of the iteration-02 lanes (DL-012).

Only test-architect is re-dispatched.
