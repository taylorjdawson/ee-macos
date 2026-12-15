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

## Lessons for Empire Earth

Retain the existing game simulation, scheduler, checksum definitions and random stream order. A separate [Rust RTS assessment](https://github.com/taylorjdawson/eaw-remake/tree/assessment/macos-portability) suggests two ideas worth testing here.

* Keep simulation observations separate from presentation timing. Feed the same commands at the same game ticks while varying frame rate and host load. Compare ordered states, including the first tick after a save and reload.
* Have each run declare edition, revision, fixture digest, expected interval, actual tick coverage and skipped checks. Require fresh artifacts and fail incomplete comparisons. Start with the existing Python tools.

Any shared tooling should consume small versioned records. Keep adapter logic specific to the game and require profiling evidence before adding dependencies.
