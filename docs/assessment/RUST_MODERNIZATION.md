# Rust after compatibility

**Defer a new toolchain in ee-macos until after M10.** Edition-specific translation metadata, desktop launch and lockstep evidence determine feasibility. Rust cannot supply missing function boundaries or verify guest behavior. No Rust code, Cargo dependency or ABI change was introduced.

## Where the trade pays off

| Candidate and existing boundary | Possible benefit | Cost, test and recommendation |
|---|---|---|
| Offline diagnostics, traces and performance reports in `tools/lan/eelan.py`, `tools/simparity/compare.py` and `tools/perf/` | Streaming large files with bounded allocations, typed records and explicit incomplete/invalid states. No in-game latency risk. | **First candidate** only if measured parsing time, memory or reliability justifies it. Prototype a separate CLI over sanitized fixtures. Keep Python as an independent reference. A stricter completeness check can be written in Python immediately. |
| Configuration, manifests, installer and build coordination in `tools/firstrun/`, `tools/inputs/` and `kit/tools/game_config.py` | Typed product identities and paths, predictable error codes, fewer accidental cross-edition merges. | Schema checks and isolated paths are cheaper in the current stack. The translator still requires Python. Test TOML defaults, path normalization, symlinks, canonical JSON, cache keys, error codes and interrupted upgrades byte-for-byte before replacing any piece. |
| Resource indexing and overlays in `kit/mods/overlay.cpp` and `kit/runtime/kernel32.cpp` | Bounds-checked parsers and clearer file ownership for new read-only inventory tools. | Keep guest SSA access and Win32 behavior where they are. Replacing live file resolution risks search order, case folding, map latency and write redirection. Require file-open trace equivalence and autosave parity. |
| Launcher in `app/launcher/launcher.m` | An isolated CLI could validate manifests or produce progress events. | Cocoa lifecycle, Launch Services, signing, permissions and main-thread rules remain. Retain Objective-C UI and the JSON-lines contract. A new executable adds signing and update work. |
| Networking in `kit/runtime/{winsock,net_adapters}.cpp` | Safer parsing for offline captures and adapter reports. | Avoid a live protocol rewrite. Preserve guest byte order, socket handles, broadcast fan-out, error translation and scheduler wakeups. Require packet, ordering and checksum comparisons on physical LAN and ZeroTier. |
| Graphics in `kit/dx/` and `kit/host/gpu/metal/` | Strong ownership could help a future isolated resource pool. | Metal objects, callbacks, immutable submitted frames and in-flight references cross an unsafe boundary. Abstraction can cost copies or introduce stalls. Retain C++/Objective-C++ unless profiling supports a specific isolated change. Require scene diffs, display acknowledgments and frame tails. |
| Audio in `kit/host/audio/` and `kit/dx/dmusic.cpp` | Safer bounded offline sample conversion and validation. | Keep device callbacks and stateful mixer timing. No new allocations, locks, panics or unwinding on real-time paths. Compare sample counts, WAV differences, clipping, underruns and music transitions. |
| Translator, runtime and simulation in `kit/tools/recomp/translate.py`, `kit/runtime/{x86.h,memory.cpp,msvc_eh.cpp}` and `mods/simparity/` | Better tooling for facts and diagnostics around translated functions. | Highest parity risk. Rust does not eliminate guest pointer, alignment, ABI or floating-point issues. Keep generated C, scheduler, exception handling and simulation semantics intact. |

## Feasible coexistence

Prefer **files and a process boundary**. A versioned CLI can read local CSV or a synthetic capture, stream a typed summary as JSON, report evidence gaps and return documented statuses. It need never see keys or game bytes. Keep the core developer and player paths functional when it is absent. Maintain fixture provenance, licenses, a locked dependency graph, supported target and minimum macOS version. Review the cost of adding a second language to contributor onboarding and CI.

If profiling later demonstrates a genuine in-process need, link an arm64 Rust static library through a narrow C interface in an opt-in CMake target. Keep C++ as the owning side of the [host interface](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/dx/host_api.h). Proposed boundaries follow these rules.

* Use a versioned function table, fixed-width integers, explicitly sized `repr(C)` records, byte spans and opaque handles. Assert field offsets, alignment and total sizes on both sides. Pass guest addresses as 32-bit values through existing checked memory helpers.
* Copy observational records at a safe point. Avoid aliasing live guest memory, retaining foreign pointers, lending a frame past its lease or blocking the scheduler baton. Document thread affinity, reference lifetime and which side frees each allocation.
* Return explicit errors. Prevent Rust panics and C++ exceptions from unwinding across the ABI. Keep callbacks out of the first prototype. Test malformed lengths, cancellation, shutdown and teardown under load. Review unsafe code and test with native sanitizers where supported.
* Compare CPU, memory, output, worst-case latency and package size against the same workload with the feature disabled. Measure marshaling independently. Avoid one foreign call per instruction, draw or sample.

**Decision experiment after M10.** Budget 4–10 human hours and 6–16 agent hours for a disposable offline comparator trial, with low confidence before traces exist. Require agreement on valid fixtures, explicit rejection of missing, duplicate, truncated and conflicting data, and a measured benefit on large private runs. Include build and maintenance overhead. If the Python implementation meets the measured need, stop. A successful CLI experiment provides no justification by itself for a native rewrite.

## Independent Rust RTS audit

**Decision.** Keep AoC on the existing translation path. The [Star Wars project at 01a0ddb](https://github.com/msch128/eaw-remake/tree/01a0ddbfde06e136f9681e20965cbd4050c3cc9d) offers a useful example of simulation testing and separation from rendering. No ready-made Empire Earth simulation, networking stack or general-purpose compatibility engine emerged from this audit. Treat a macOS experiment as a separate project.

The review used a clean clone at `~/code/src/github.com/msch128/eaw-remake`. Source, manifests and history were inspected as data. Neither Cargo nor rustc was available in the session. No toolchain was installed, no project scripts or Rust tests ran, and no game assets were used. Windows operation and test pass counts are maintainer reports. Apple Silicon compilation, Metal output, performance, cross-platform determinism and multiplayer remain unverified.

### Architecture and maturity

The [workspace](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/Cargo.toml) contains 15 Rust 2024 crates. The application uses Bevy 0.19.1. Both simulation crates are independent of Bevy, but explicitly depend on game-specific Alamo data. Tactical simulation also uses the map, model and filesystem crates. The [rules ledger](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/docs/RULES.md) records estimates and deliberate choices alongside data-derived behavior. The [documented scope](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/README.md) covers galactic and space modes and excludes ground combat. No evidence of original-game lockstep or a complete multiplayer transport was found.

```mermaid
flowchart LR
  Files[Owner game and mod files] --> VFS[Layered Alamo readers]
  VFS --> G[Galaxy simulation]
  VFS --> B[Battle simulation]
  G --> W[Worker and snapshots]
  B --> W
  W --> View[Bevy presentation]
  W -. proposed observations .-> A[Game-specific trace adapter]
  EE[Existing EE parity traces] --> E[EE trace adapter]
  A --> Q[Shared evidence checks]
  E --> Q
```

The useful common interface is a run manifest plus ordered observations. Each adapter should declare game, edition, revision, fixture identity, timebase, expected tick interval, observed range, command count, state fields, missing records and exit reason. Compare like-for-like runs within the same game. Keep rule evaluation and checksum definitions specific to each engine.

**Maintainability and provenance.** The checkout has 863 reachable commits with a single author name. Source files include a 5,022-line tactical simulation module. The [Claude tooling commit](https://github.com/msch128/eaw-remake/commit/6216fca220070d5460f08ae72fd3669cfbc83d54), [historical parallel-agent procedure](https://github.com/msch128/eaw-remake/blob/953105164542848c4a33ddd22b3561adbebf7eb4/docs/NIGHTLY.md#L7-L17) and [attribution of tactical constants to Gemini](https://github.com/msch128/eaw-remake/commit/b707b3895298ccf1a84ffcdfa41860e69f080729) are direct evidence of AI assistance. Commit counts and attribution conventions cannot establish a percentage of AI-generated code. Evaluate maintenance risk through tests, documented assumptions, reviews and continuity of ownership.

### Can its determinism checks support lockstep?

* **Useful pattern.** The [battle step](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/crates/battle-sim/src/sim.rs#L1300-L1451) uses immutable inputs, parallel work, ordered application and entity-specific random streams. The [synthetic test](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/crates/battle-sim/tests/mechanics.rs#L131-L149) compares sequential and parallel final hashes after 600 steps. Preserve EE's own RNG consumption order.
* **Coverage gap.** The [battle hash](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/crates/battle-sim/src/battle.rs#L1014-L1029) omits fields such as projectile velocity, target and remaining range. The galactic hash omits the tick accumulator and RNG (`crates/galaxy-sim/src/state.rs:307–310,947–1012`). Equality can miss differences that affect a later tick.
* **Save behavior.** The [save implementation](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/crates/galaxy-script/src/save.rs#L11-L15) documents omitted AI plans and pending events. The [save test](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/crates/galaxy-script/tests/save.rs#L60-L78) checks immediate state extensively. After another 20 weeks it checks for errors and the same week and prints the hash comparison. Require an enforced continuation comparison in EE.
* **Scheduling risk.** The [UI clock](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/crates/galaxy-play/src/logic.rs#L85-L100) submits fractional time. The [worker](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/crates/galaxy-play/src/driver.rs#L685-L704) groups consecutive requests available when the queue is drained. The [simulation](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/crates/galaxy-sim/src/sim.rs#L582-L594) accumulates single-precision seconds against a default one-second tick. Grouping alone can change whether the tick has occurred before a command.

An independent arithmetic check produced `1.0` versus `0.9999999403953552`. Starting at zero, processing all three advances together crosses the threshold. Processing the first separately and combining the last two leaves the accumulator below it. This reproduces the rounding mechanism. No live desync was observed. Test both schedules with a command immediately afterward and compare every tick, also on Windows x64 and Mac arm64.

```sh
.venv/bin/python -IB - <<'PY'
import struct
def f32(x):
    return struct.unpack('<f', struct.pack('<f', x))[0]
a, b, c = map(f32, (0.06, 0.16, 0.78))
print(f32(f32(a+b)+c), f32(a+f32(b+c)))
PY
```

### Testing evidence

The README reports around 820 passing tests and 28 of 29 offscreen scenarios. A static count at the pinned commit found **1,266 literal test declarations** (590 in source modules and 676 in integration test trees), including four explicit ignore attributes in the tree. A text scan found 506 declarations with a possible early-return guard, three also marked ignored. Some test helpers return when data is missing. Guards can have other purposes. Neither the guard count nor the declaration count measures actual passes, skips or coverage.

The [smoke runner](https://github.com/msch128/eaw-remake/blob/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/tools/smoke.ps1#L100-L168) lists 29 offscreen and 19 optional windowed scenarios. It checks deadlines, process status, logs, missing pictures and conspicuous magenta texture failures. An unmatched filter can succeed with zero cases. The cleanup path can leave a previous battle screenshot available. Require a fresh output directory, explicit positive case count, fixture status and scene-specific comparisons for every EE run.

Reproduce the inventory from the EE checkout with the Rust clone at the specified pin. The scan ends each test at the next closing brace with matching indentation. This is a lexical heuristic.

```sh
.venv/bin/python -IB - <<'PY'
from collections import Counter
from pathlib import Path
import re
root = Path.home()/'code/src/github.com/msch128/eaw-remake'
counts = Counter()
for file in root.glob('crates/**/*.rs'):
    src = file.read_text()
    counts['ignore'] += src.count('#[ignore')
    for mark in re.finditer(r'(?m)^([ \t]*)#\[test\]', src):
        counts[file.relative_to(root).parts[2]] += 1
        tail = src[mark.end():]
        end = re.search(r'(?m)^' + mark[1] + r'\}', tail)
        body = tail[:end.end()] if end else tail
        if re.search(r'else\s*\{\s*(?:eprintln!\([^;]+\);\s*)?return\s*[;}]', body):
            counts['guard'] += 1
            counts['ignored_guard'] += '#[ignore' in body
cases = re.findall(r"(?m)^    @\('([^']+)',", (root/'tools/smoke.ps1').read_text())
print(counts, len(cases), sum(n.startswith('windowed-') for n in cases))
PY
```

### Apple Silicon portability triage

Source locations below refer to the [pinned Rust tree](https://github.com/msch128/eaw-remake/tree/01a0ddbfde06e136f9681e20965cbd4050c3cc9d/crates). The Windows requirement has concrete integration causes. No decisive CPU or rendering blocker surfaced in the source review.

| Area | Static evidence | First macOS check |
|---|---|---|
| Discovery and archives | `alamo-fs/src/meg.rs:58–66` implements Unix positional reads. `install.rs:79–97` guards the registry code but searches Linux-style paths on other systems. | Start with explicit game and mod directories and verify case handling, mod precedence and loose files. Test Steam discovery separately. |
| User data | `eaw-remake/src/datadir.rs:53–68` depends on APPDATA. `newgame.rs:92–108` has a save override and shared temporary offscreen path. `settings.rs:445` and `logfile.rs:21` use the same data root. | Use a disposable per-run root for settings, logs and saves. Verify persistence across restart and implement an Application Support location before shipping. |
| Rendering, input and audio | `eaw-remake/Cargo.toml:24–34` selects Bevy rendering, windowing and audio. `battle-view/src/gpu_profile.rs:17–28` requests optional timestamp features. | Verify actual Metal adapter selection, shader compilation, offscreen readback, window scaling, pointer coordinates, audio device and transitions. Report unavailable GPU counters explicitly. |
| CPU measurements | `galaxy-script/src/lib.rs:200–216` returns zero for thread CPU time outside Windows. | Mark those counters unavailable. Compare wall time and platform profiling before adopting any timing target. |
| Build and packaging | Windows PowerShell, installer tooling and executable naming dominate the distribution path. Lua is vendored in `alamo-lua/Cargo.toml`. | Evaluate Cargo and native dependency builds independently of Windows scripts. Defer bundling to a proven interactive build. |

**Proposed first experiment, separate from AoC estimates.** With a trusted Rust toolchain in a disposable development environment, start with `cargo test --locked -p battle-sim --test mechanics parallel_matches_sequential -- --exact` from the Rust checkout. Require exactly one test run. Then try `cargo check --locked --workspace --all-targets`. Record the first failing target and distinguish tooling, native library and platform errors. Only after that, use an authorized installation and mod to test discovery, a rendered scene, save/reload and audio. Treat multiplayer as a separate feasibility question.

For EE, borrow layered file provenance, versioned fixtures, frame logs and explicit worker boundaries. Add strict evidence checks to the current Python tools first. Keep a Rust comparator optional until there are measured workloads. No Rust code or new dependency belongs on the critical path to two-Mac AoC play.
