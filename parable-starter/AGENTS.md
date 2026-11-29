# Parable — Coding Agent Rules (proposed)

You are working on a real-time embedded guitar-effects product targeting Daisy Seed3 and a portable native C++ core. Treat browser v3.3 and the old Python renderer as historical references, not shipping DSP sources. Read PRODUCT_CONSTITUTION.md before changing scope.

## Nonnegotiable
1. Never claim circuit-model fidelity, musical quality, or real-hardware compatibility without tests that actually prove those points. `nonzero audio` is plumbing evidence, not pedal-grade evidence.
2. Never add astrology rules, revise correspondence semantics, or choose a new effect topology without a written decision record for founder approval.
3. Never use UI state as an implicit source for a compiled patch. Validated versioned patches are the single playback source of truth.
4. No allocations, I/O, network actions, exceptions, unbounded work, or blocking locks in the real-time audio callback.
5. Every patch edit is validated before atomic activation; malformed patches cannot disconnect the live output or produce unbounded levels.
6. Work in small changes; preserve clean build, tests, rollback route, and prior project history. Don't refactor unrelated systems.
7. Keep source, headers, tests, samples, docs in the same Git repository. Do not deliver unintegrated ZIP rewrites as final proof of progress.
8. Code licensing matters. Record upstream provenance and license for borrowed algorithms; no copy-paste of commercial closed-source models.

## Operating roles and assignment discipline

Read the constitution's Duty of technical dissent before accepting or issuing work. The orchestrator scopes, challenges, assigns and independently reviews; the coding agent implements one ticket. Do not silently combine these roles. Any founder-approved exception is recorded and independently reviewed.

Before work, verify the linked repository, ticket/assignment, base commit and pinned references. Identify conflicting requirements, missing evidence or infeasible budgets before implementation. Stop and report a material blocker instead of inventing a substitute or changing acceptance criteria. Never batch model reductions without a demonstrated representative method.

For sonic work, preserve the reference and predeclare separate fidelity, resource and safety gates. A fast but sonically wrong candidate fails; a faithful but unaffordable candidate remains a reference or experiment. A muted cost probe is not live acceptance. Do not change topology or approved reference without a distinct decision.

Keep investigations small and time-bounded. Reuse prior art and the shared lab. Run relevant focused tests first and required broader checks at admission; no silent relaxation of CI or gates. Report at least one evidenced transferable finding, even if the experiment fails.

## Every assignment report
- What files changed and why.
- How to reproduce build and tests on a clean checkout.
- Which acceptance criteria passed, failed, or remain unmeasured, with exact reference and candidate identities.
- One transferable finding, evidence, limitations and where it can be reused; negative results count.
- Time/rework and reuse evidence where recorded; no invented savings.
- CPU/memory and real-hardware evidence, or explicit 'not measured'.
- Musical fidelity evidence, or explicit 'not auditioned'.
- Risks, limitations and the next smallest test.

## Task onboarding
Read README, the current implementation status, relevant decision records and the assigned issue. Build and test the current branch before edits; report actual results. ADR-001 is already selected; follow the issue's scope rather than restarting the first assignment. For model/laboratory work, follow tools/soundforge/README.md (borrow, adapt, independently validate, then audition). Identify the next smallest independently testable change.
