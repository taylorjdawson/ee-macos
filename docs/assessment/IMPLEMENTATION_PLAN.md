# Engineering plan for two Apple Silicon players

**Decision requested after the first experiment.** Time-box the first session to 4–8 human hours and 4–12 agent hours once the owner has the installation. Include the remaining base preflight, a strict base boot with a required frame, and a rerun of the [static census](AOC_FEASIBILITY.md#reproduce-the-static-census) against the owner copy. Confirm the four engine dependencies and compare the exact module hashes before attempting translation. Stop there to reassess. These hours are part of M0–M2 below. The first experiment does not require a new launcher, a Rust toolchain or a commitment to release.

## Order of work

```mermaid
flowchart LR
  I[Owned Gold files] --> M0[Base build]
  I --> D[Compare both inventories]
  M0 --> M1[Base automation and timings]
  D --> M2[Expansion translation proof]
  M0 --> M2
  M1 --> C[Base LAN and ZeroTier controls]
  M1 --> M3[Expansion menu]
  M2 --> M3
  M3 --> M4[Skirmish]
  M4 --> M5[Space Age]
  M4 --> M6[Save and load]
  M5 --> S[Late-game reload gate]
  M6 --> S
  C --> M7[Two-Mac LAN]
  S --> M7
  M7 --> M8[Two remote Macs]
  M3 --> M9[Importer and launcher]
  M9 --> M10[Packaged regression and contribution]
  M8 --> M10
```

The critical path is verified installation → changed module metadata and strict loading → menu → playable simulation → late-game save parity → LAN → remote play → packaged reruns. Begin read-only inventories in parallel with base tests. Run the two-Mac **base** control as soon as possible. This delivers value even if the expansion stops at M2. Start network capture calibration and Windows references early. Develop the installer with fixtures after the configuration interface settles. Ship it only after both network trials. Save support for early maps can overlap Space Age work. Use isolated checkouts for parallel builds and serialize port users on each Mac.

**Estimate model.** Additional work from this assessment, in hours. Each cell gives optimistic / realistic / pessimistic. Agent hours count active autonomous work, including builds and trial supervision, summed across agents. Human hours cover engineering judgment, session coordination, manual tests and review alongside that automation. They overlap in wall time. No queue time, procurement, legal review, maintainer response or unattended soak time is included. Assumes one English GOG revision, existing kit, two provisioned Macs and access to an independent Windows reference. No campaign certification, cross-edition play, retail/Steam, online services or Rust migration. Pessimistic values assume a solution still exists. An unsupported executable or rights issue can stop the work.

| Milestone | Agent h O/R/P | Human h O/R/P | Confidence | Largest variable |
|---|---:|---:|---|---|
| M0 | 1 / 3 / 8 | 1 / 3 / 8 | High for tooling, medium overall | Exact installer and local permissions |
| M1 | 5 / 14 / 36 | 4 / 10 / 26 | Medium | Stable scenario and two peer controls |
| M2 | 20 / 56 / 144 | 14 / 40 / 96 | Low | EXE, six changed code DLLs, virtual dispatch and coverage |
| M3 | 14 / 54 / 165 | 10 / 40 / 116 | Low | Translation holes, resource extent and both display plugins |
| M4 | 16 / 54 / 164 | 12 / 40 / 118 | Low | Map context, reference packs and first divergent tick |
| M5 | 12 / 40 / 124 | 8 / 28 / 90 | Low | Space terrain, rendering and simulation |
| M6 | 6 / 20 / 72 | 4 / 16 / 52 | Low | Save timing and AI after restore |
| M7 | 10 / 32 / 112 | 8 / 24 / 80 | Low | Network instrumentation and lockstep |
| M8 | 4 / 12 / 48 | 4 / 10 / 36 | Medium-low | Adapter, route and broadcast behavior |
| M9 | 8 / 26 / 80 | 6 / 18 / 56 | Medium | Two host configurations and atomic updates |
| M10 | 6 / 22 / 64 | 6 / 20 / 52 | Medium-low | Packaged regressions, reviews and reruns |
| **Total** | **102 / 333 / 1,017** | **77 / 249 / 730** | **Low** | Re-estimate after M2, M4 and M7 |

### What changed after the DLL review

The [static sample](AOC_FEASIBILITY.md#static-comparison-of-the-seven-changed-dlls) narrows the scope without proving a working translation. Total remaining work rises from **213 to 249 human hours** and **281 to 333 agent hours** in the middle case. The changes below are included in the milestone totals. Each is an allowance for specific review and test cycles. No byte-match percentage was converted to hours.

| Phase | Change, human / agent hours | Middle-case allocation and reason |
|---|---:|---|
| M2 | +16 / +22 | Of 40 human and 56 agent hours, allow 4/4 for owner confirmation and mapping, 16/24 for the EXE, 10/14 for engine and map entry recovery, 6/8 for four other code plugins and resource bounds, 4/6 for repeatability and strict diagnostics. Six code DLLs require independent metadata. Engine exports and ordinals moved extensively. |
| M3 | +4 / +6 | Allow one further cycle for image sizes, string probes, CRT binding and paired display startup checks. Count common display work once. Retain the existing audio and rendering backends unless a failing case demonstrates a gap. |
| M4 | +8 / +12 | Budget a fresh context capture and replay comparison on Windows and Mac. Tiny exported wrappers conceal large changes in private map workers. Validate both vertex capacities and scene transitions as part of the existing graphics tests. |
| M5 | +8 / +12 | Budget a separate space-map fixture and a terrain/rendering divergence investigation. Three new engine dependencies directly affect space tiles. |
| M6–M10 | 0 / 0 | Transport and mixer similarities reduce the case for new backends. The prior plan already assumed backend reuse. Save formats, simulation, peer agreement, packaging and remote discovery still need their full trials. |

| Through milestone | Agent hours O/R/P | Human hours O/R/P |
|---|---:|---:|
| M2 · translation decision | 26 / 73 / 188 | 19 / 53 / 130 |
| M4 · reproducible skirmish | 56 / 181 / 517 | 41 / 133 / 364 |
| M8 · remote play, excluding packaging | 88 / 285 / 873 | 65 / 211 / 622 |

These sums describe planning scenarios. The optimistic case assumes reliable metadata recovery and a first-pass compatible backend. The pessimistic case allows repeated discovery, replay and parity failures. Re-estimate immediately if owner hashes differ, the EXE requires a new execution model, dynamic imports alter the graph, or the map context cannot be bounded. The EXE still accounts for about 77% of the base [eligible entries](ARCHITECTURE.md). The [EXE review](EXE_STATIC_REVIEW.md) now covers compiler metadata, targeted paths and a large sample of ordinary functions.

### After the executable and Rust reviews

**Keep the DLL-adjusted estimates, with low confidence.** Similar compiler structures support the existing M2 discovery plan. The six inconsistent direct calls, changed virtual tables and shifted simulation fields justify retaining its full review allowance. The earlier M4 increment already includes fresh capture and replay. The Rust audit identifies test improvements but provides no reduction in implementation hours. No Rust port or toolchain installation is included.

Spend the first part of the existing M2 EXE budget on owner-copy confirmation and static triage. Require a disposition for each of the six call discrepancies, inventory the 52 changed table lengths and classify the 48 sampled community function hints. Fail closed on an unexpected entry. Separate static triage from any later authorized translation or runtime work. Re-estimate before M3 if changed tables affect more hook families, the capture layout cannot be bounded or an unexpected sibling dependency changes the installer design.

## Milestone contracts

All paths are from the repository root. A gate with missing inputs is blocked. A passing exit code without the specified evidence is inconclusive. Keep each change reversible and keep base results for every gate. The [test recipes](AUTOMATED_TESTING.md) and [measurement protocol](PERFORMANCE_BASELINE.md) define what to collect.

### M0 · Reproduce the base build

* **Needs and change.** Owned files, the pinned checkout and the [local setup](OPEN_QUESTIONS.md). Keep `game.toml`, `tools/setup.py`, `tools/run.py` and `tools/firstrun/firstrun.py` unchanged. Prepare separate developer and installed-player homes. Supply the missing `timeout` utility or replace its two uses with a tested Python deadline in a separate tooling change.
* **Pass and automate.** Verify nine module hashes and all supported resources, reproduce the input digests, compile linked and player routes, boot to a nonempty menu image, close cleanly, verify untouched input hashes and repeat a warm start without translation. Check hook activation in both paths. Reject a synthetic wrong hash.
* **Human and risk.** Supply files, resolve access prompts and validate the first visible window, input and audio. A valid developer link can still lack GOG registry metadata. A host-only build is partial.

### M1 · Establish the control and make failures observable

* **Needs and change.** M0. Wrap `tools/test.py`, `tests/menus/run_menus.py`, `tools/perf/run.py`, `tools/simparity/{run,compare}.py` and `tools/lan/mac_session.py` with a small local Python supervisor. Add a declared scenario count, evidence checks, manifest and monotonic deadlines. Keep reference capture separate.
* **Pass and automate.** Fail missing, truncated, disjoint or perturbed traces. Demonstrate two matched runs including an autosave and reload, five comparable foreground timing trials and one stall diagnosis. Run base LAN and ZeroTier controls in both directions as a parallel gate before claiming expansion-specific networking failures.
* **Human and risk.** Calibrate UI landmarks and gameplay quality, authorize peers and cross-check Windows. If the second Mac is unavailable, keep network gates pending while progressing locally. Account for test-induced timing changes.

### M2 · Determine the cost of translation

* **Needs and change.** Both clean sibling trees for inventory. M0 before qualifying the translation. Use `tools/peinfo.py`, `tools/ghidra/{common,regen}.py`, `tools/inputs/{sidecar,export}.py`, `db/` and `kit/tools/recomp/translate.py`. Start with an ignored, separate game directory and an explicit map from product and hash to module, metadata and load base. Preserve existing base paths. Split M2 into parallel EXE discovery, engine and map analysis, and plugin metadata work after owner confirmation. Share a reviewed module map before integrating them.
* **Pass and automate.** Produce the [comparison](AOC_FEASIBILITY.md), account for every changed or missing module and resource dependency, confirm entry, arena and relocations, resolve all four expansion-only EXE imports against the new engine, check the inferred `GEModel` slot change, reject a swapped base engine, reproduce new input digests twice, translate all required modules and attempt a strict attach through the first known guest checkpoint. Record unsupported calls, exceptions and unresolved reachable edges. Each residual problem needs a bounded repro and owner before continuing.
* **Human and risk.** Review applicable terms, classification of code and data, dynamic loads, exception targets and Windows evidence. Stop and reconsider if there is no legitimate supported path, widespread missing coverage or a new execution model. Keep generated output private.

### M3 · Launch the expansion

* **Needs and change.** M1 local gates and M2. Configure the second host with `kit/tools/gen_game_config.py`, `app/CMakeLists.txt`, `app/ee_main.cpp` and `kit/runtime/loader.cpp`. Separate profile, registry and assets first. Gate `app/ee_{input,sched,sort,assertions}.cpp` by validated identity. Verify `strspn` binding and `MessageBoxA` responses in `kit/runtime/`. Add a shim only for an observed gap.
* **Pass and automate.** Fresh and warm headless boots and a visible Metal boot reach a positively identified expansion menu. Check movie skip, language, options, pointer, keyboard, audio, exit, no unexplained traps or missing calls and no base writes. Compare startup file and registry access with and without the base sibling. Check the four language IDs against their edition, exercise both display plugins and test repeated audio sample loading. Reject a mismatched host and bundle set. Repeat base gates.
* **Human and risk.** Approve visual/audio references and investigate the first unsupported behavior. Base hardcoded hooks could run against unrelated routines, or silently disappear in the bundle host.

### M4 · Make a skirmish reproducible

* **Needs and change.** M3. Port only verified observations into `tests/menus/`, `mods/simparity/`, `windows/frida/checksum_trace.js` and `tools/simparity/`. Re-derive setup targets and map context extent in `tests/m1/harness/`, `tests/m1/replay/` and `windows/frida/rmg_capture.js`. Require same-edition stage packs and reject base packs. Compare the 2,400 and 2,442 vertex wrap cases in `kit/dx/tests/` and `kit/host/tests/`. Validate clock and x87 modes.
* **Pass and automate.** Validate the candidate 1,020-byte context independently before capture. Record RNG before and after placement and retries, confirm the player resource array and compare both checksum paths. Two seeds on two map types, at least one AI opponent, visible and headless play, selection, orders, production, resource gathering, combat and a completed match. Require a fixed-command 30-game-minute reference window with matching RNG, units and world state at aligned ticks. Compare with stock same-edition Windows, then rerun under normal clocks.
* **Human and risk.** Check AI progression and input feel. A deterministic Mac-only error can survive every repeat. Isolate the first divergent tick before expanding the matrix.

### M5 · Cover the Space Age

* **Needs and change.** M4 and private late-game fixtures. Extend `tests/menus/` and `mods/perfprobe/`. Trace resource opens and compare `kit/dx/` and `kit/host/d3d7_render.cpp` against reference scenes before changing shared graphics code.
* **Pass and automate.** Compare a fixed-seed space map with a terrestrial control, including tile flags, cliff boundaries, movement and visible water. Start in the era and transition into it from the previous era. Exercise expansion-specific construction, movement, combat, technology, terrain, audio and AI. Require visible evidence, valid orders, matching post-transition state, no missing assets and measured memory headroom at higher populations.
* **Human and risk.** Confirm correct map rules, new visuals and effects. A menu label cannot establish playable new mechanics. Escalate allocation or rendering failures with the smallest reproducer.

### M6 · Isolate persistence and verify resumed play

* **Needs and change.** M4, then M5 for late saves. Review `kit/mods/overlay.cpp`, `kit/runtime/kernel32.cpp`, `tools/boot/seed_user.py` and `tools/simparity/savefile.py`. Keep per-edition roots, registry and fixture readers. Avoid format conversion.
* **Pass and automate.** Exercise same-name saves, autosave rotation, overwrite and failed writes in disposable profiles, restart the process, reload early and late states and compare at least five subsequent game minutes including another save. Hash the other edition's files before and after. Test the stock reference in both directions where supported.
* **Human and risk.** Check slot labels, safe failure UX and post-load AI. Saving itself can affect simulation timing. Corrupt only a copy of a synthetic or disposable fixture.

### M7 · Prove two-Mac LAN play

* **Needs and change.** M5, M6 and base LAN control. Extend `tools/lan/{eelan,mac_session}.py`, `tools/lan/scripts/`, `mods/simparity/` and `tests/lobby/` with calibrated peer orchestration. Qualify the new engine and TCP translations with `tests/lan/plugin/tcp_plugin_harness.cpp` before peer trials. Keep guest protocol intact. Inspect `kit/runtime/{winsock,net_adapters}.cpp` only for demonstrated differences.
* **Pass and automate.** Two independently built matching copies on a physical LAN, each Mac hosting once. Verify discovery, ready, load, commands from both peers, pause/resume, multiple autosaves, late gameplay, orderly exit and rematch. Require ≥30 game minutes each way, full expected checksum coverage on both peers, zero mismatches or unexplained removals and correct mismatch handling. Rerun without intrusive probes.
* **Human and risk.** Provision both machines, approve Local Network requests and confirm actual play. Distinguish capture gaps, authorization, timing and data disagreement. A single-Mac loopback test is insufficient.

### M8 · Prove remote play

* **Needs and change.** M7 and a private authorized ZeroTier network. Reuse the same scripts. Add interface, route and link diagnostics to `tools/lan/mac_session.py`. Change adapter selection only after observing a reproducible failure.
* **Pass and automate.** On different physical networks repeat both roles and M7's evidence gates, including reconnecting to a fresh lobby after a failed trial. Verify actual virtual addresses at both ends. Record latency, jitter, packet gaps and time to discover. Include a 60-minute remote soak. Keep the transport unchanged when all gates pass.
* **Human and risk.** Confirm network ownership, approved peers, firewall prompts and playability. Broadcast configuration or a wrong advertised address can block discovery even with peer reachability.

### M9 · Integrate installation and selection

* **Needs and change.** Stable M3 configuration and M6 data layout. Parameterize `tools/firstrun/{sources,inno,gogdb,verify,importer,pipeline}.py`, `app/launcher/launcher.m`, `tools/package_app.py` and `tools/check_app.py`. One launcher selects between two translation-free hosts. Preserve the legacy base location and default selection.
* **Pass and automate.** Synthetic fixtures plus private folder, wrapper where available and offline installer trials. Cover base-only and both editions, missing siblings, wrong version, retries, interruption, repair, update, rollback and alternating warm starts. Require explicit errors, per-edition cache reuse, no profile changes to the other edition, intact signatures and both-manifest leakage scans.
* **Human and risk.** Check the UI and deployment on a clean Mac. Cache cleanup and moving the complete import tree can erase the other edition's work. Compare packaged hook activation and logging again.

### M10 · Prepare a reviewable contribution

* **Needs and change.** All previous gates. Extend `tests/` and the release checklist in `docs/`, update `README.md` and preserve notices. Split generic test hardening, metadata tooling, minimal runtime changes, edition integration and packaging into independently reviewable changes. Coordinate any separate kit revision.
* **Pass and automate.** Clean recursive checkout, base and AoC acceptance matrix on linked and packaged routes, two-Mac LAN and remote retest, negative controls, reviewed performance differences, two-hour late-game stability, rollback and restricted-artifact scan. Establish noise thresholds before enforcing performance budgets. Report exact untested cases.
* **Human and risk.** Review licensing, maintainer appetite, accessibility and release UX. The upstream plan excludes AoC today. Seek direction before large architectural proposals. No upstream submission without owner approval.
