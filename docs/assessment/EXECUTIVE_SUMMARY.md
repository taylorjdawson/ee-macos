# Should ee-macos add The Art of Conquest?

**Proceed with a small feasibility trial. Defer a release commitment.** The existing translator, runtime and test tools make an expansion port plausible. The expansion EXE needs four functions missing from the base engine. Map generation and space terrain show the largest structural changes in the DLLs. The [EXE comparison](EXE_STATIC_REVIEW.md) supports trying the existing analysis tools. Coverage of changed game logic remains the largest uncertainty. For someone who wants two Macs to play together, the fastest useful experiment is a base-game match on the same two machines, followed by a remote test on different networks.

## Decision in numbers

| Question | Evidence at the 2026-12-15 checkpoint |
|---|---|
| Can this Mac build useful code now? | **Yes.** The arm64 player host built from source in 59.29 s. The packaged launcher ran in status mode. The host contains no translation. |
| Can it play either edition yet? | **Unverified.** No usable owner installation was located. The playable app and headless boot attempts stopped at missing generation prerequisites. Game FPS, startup, save/load and multiplayer were not measured. |
| Can an agent do useful testing? | **Yes.** 649 portable tests passed and 14 skipped. Both native configurations passed 41 selected CTest entries each with real app and volume scans restricted. Some internal checks skipped. A synthetic Metal test produced 23 reference/GPU image pairs. A deliberately empty LAN capture exposed a false success. |
| Is this just an installer change? | **No.** The importer excludes AoC. The host embeds module identities, hashes and layout. The base EXE contributes 36,887 of 47,980 eligible entries. There are only 64 expansion counterpart fields in the community metadata and no expansion function database. Of eight paired DLLs in one third-party sample, only `sxlrt233.dll` matched. Six code DLLs and one resource DLL changed. No game or installer code from the sample ran. Verify the sample findings against the owner copy. |
| What should the first session cost? | **4–8 human and 4–12 agent hours** once files are available. Aim for a strict base boot, a required menu frame and confirmation of the [static DLL comparison](AOC_FEASIBILITY.md#static-comparison-of-the-seven-changed-dlls) against owned files. Stop to re-estimate if the evidence is incomplete. |
| What could the full project cost? | Low-confidence middle case through remote play **211 human and 285 agent hours**. Through contribution readiness **249 human and 333 agent hours**, with optimistic to pessimistic scenarios of 77–730 human and 102–1,017 agent hours. Work can overlap. These are planning scenarios, not elapsed times or a guarantee. |

## What the parallel investigations changed

* **AoC.** Of 16,443 sampled base functions, zero retained identical bytes at the old address. Single structural candidates cover 38.6% of sampled game bytes versus 78.7% of library bytes. Map capture, player resource tracking and checksum probes need fresh validation. The estimates already budget these activities. The static evidence gives no basis to shorten the multiplayer trials.
* **Rust.** The [independent audit](RUST_MODERNIZATION.md#independent-rust-rts-audit) found useful headless tests and worker patterns. A reproducible timing sensitivity and incomplete state hashes limit what those tests establish about lockstep. Apple Silicon support remains unverified. Keep Rust off the AoC critical path.

## Proposed implementation boundary

Build the same host sources twice with separate game configurations, verified metadata and output trees. Keep the current base edition as default. Have one launcher choose the matching host, import, writable profile, registry and cache. Share only immutable inputs shown to be compatible. Test linked and dynamically loaded builds independently. Add no new renderer, network protocol or Rust dependency during feasibility work.

Three risks determine the next investment.

1. **Executable coverage.** Compare owned program images, runtime imports, resource search and settings, then regenerate and validate metadata for changed modules. Unknown control flow or incompatible guest memory layouts can dominate the project despite widespread structural matches in the engine.
2. **Simulation correctness.** Re-identify every address-dependent probe. Compare stock reference behavior across generation, skirmish, Space Age, autosave and reload. Positive evidence matters because the current tools can accept partial or empty comparisons.
3. **Real peer agreement.** Neither local scripts nor the upstream Windows sessions establish two-Mac play. Verify lobby broadcast, both host roles, commands and overlapping world checksums on LAN first and on ZeroTier second. Retain independent local traces.

A supporting constraint is permission to analyze and distribute the resulting work. The project license covers its own implementation. Review the [licensing limits](AOC_FEASIBILITY.md#owner-inputs-and-licensing-limits) before committing to new translation work. Keep all proprietary material private.

## Evidence and handoff

* [Resume and setup](OPEN_QUESTIONS.md) records the exact missing input, commands, upstream activity, unresolved decisions and local tool locations.
* [Architecture](ARCHITECTURE.md) traces the developer, headless and player pipelines, dependency graph and boundaries.
* [Expansion feasibility](AOC_FEASIBILITY.md) and the [EXE review](EXE_STATIC_REVIEW.md) cover measured metadata, the two static comparisons and decision gates.
* [Automated testing](AUTOMATED_TESTING.md) maps available tools to evidence, permissions and remaining harness work.
* [Performance baseline](PERFORMANCE_BASELINE.md) records the actual runs, failures, conditions and remaining measurements.
* [Implementation plan](IMPLEMENTATION_PLAN.md) specifies M0–M10, dependencies and effort scenarios.
* [Rust modernization](RUST_MODERNIZATION.md) evaluates optional work after compatibility.

Assessed [ee-macos 136d78f](https://github.com/maxgraf96/ee-macos/tree/136d78fdf6608c869f0621942c7dfeba144a74e4) with [kit 052ca9f](https://github.com/maxgraf96/recomp-kit/tree/052ca9fe059f7f8b93b7a52df6e5d800a09045c3). This branch contains documentation, agent instructions and two read-only static comparison scripts. No upstream change or pull request was made.
