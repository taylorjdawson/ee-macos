# What an agent can verify

**Verdict.** Start with the existing headless test runner. It already drives the game's own input path and captures its frames. A small supervisor can make repeated local tests useful before any expansion code exists. Budget separate sessions for a visible Metal window, an independent Windows reference and two physical Macs.

This is a source review of `136d78f` with kit `052ca9f`. The [measurement log](PERFORMANCE_BASELINE.md) records actual base build and test runs on this Mac. Commands below are recipes for the base game. An expansion build needs its own verified addresses, scripts, probes and expected results.

## Additional gates from the parallel reviews

* [AoC evidence](EXE_STATIC_REVIEW.md) points to moved checksum and resource probes, a larger map context and a conditional RNG draw. Version the capture schema by edition and digest. Reject an unknown field layout before any capture. Require coverage before and after placement, retries, save/load and host/client checksum windows.
* [Rust audit](RUST_MODERNIZATION.md#testing-evidence) found examples of early returns on missing fixtures and a smoke filter accepting no scenarios. Record requested, selected, started, skipped and completed counts. Fail a required skip, stale screenshot, empty overlap or incomplete state stream. Run a negative control with a removed fixture.
* Test timing independently from simulation. Feed the same command stream under different presentation rates and scheduling delays. Check every aligned tick and the continuation after restoring a save. Keep wall-clock timing diagnostics separate from the game's native tick and RNG semantics.

## Capability and evidence map

| Task | Existing implementation | Remaining work or human involvement |
|---|---|---|
| Build and launch | [tools/run.py](../../tools/run.py) checks input freshness, seeds a profile and builds the developer app. [tools/test.py](../../tools/test.py) dispatches to dedicated runners. The packaged launcher has a separate noninteractive first run. | Owner supplies the installation once. Toolchain downloads, app execution, restricted folders or system prompts may require approval. Measure success separately at build, load and first interactive frame. |
| Boot, inspect logs, detect faults | [run_boot.py](../../tests/boot/run_boot.py) checks 11 milestones, x87 control words, active display, frames, assertions, strict stops, unimplemented imports with a two-entry exception list, registry creation and the installation's sizes/mtimes. | Also require a fresh, readable menu image. The test checks its size only if a frame was dumped. Keep a full log externally because this wrapper prints excerpts. Add content hashes for a stronger read-only check. |
| Menu and gameplay input | [input_script.h](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/input_script.h) specifies clicks, key holds, typing, frame, pixel and file waits, dumps and live instructions. [run_menus.py](../../tests/menus/run_menus.py) checks outputs, mode changes and faults. | No external mouse automation needed for this path. Add goal checks for training, movement, combat, AI progress and Space Age transitions. Recalibrate pointer offsets, panel pixels, language, coordinates and timing per edition. Validate physical input separately. |
| Screenshots and recording | Script `dump` emits PNG. [ee_main.cpp](../../app/ee_main.cpp#L555) can dump every Nth software frame as PPM. [d3d7_render.cpp](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/d3d7_render.cpp#L1064) uses `RECOMP_D3D7_DUMP_DIR` and `RECOMP_D3D7_DUMP_EVERY` for the windowed renderer. | Internal readback needs no desktop scraping. It stalls the GPU and misses final desktop composition. No complete synchronized movie recorder found. A proposed bounded diagnostic run can timestamp frames, split at mode changes and encode locally with AVFoundation. For actual window video use a permitted window-only recorder, with Screen Recording consent where prompted. Exclude capture runs from timing comparisons. |
| Graphics and audio correctness | [tools/parity/compare.py](../../tools/parity/compare.py) aligns images, masks cursors and reports SSIM, color and differing regions. [SDL host](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/sdl/main.cpp#L2441) supports `RECOMP_HOST_AUDIO_CAPTURE` for mixer WAV. [check_dmusic.py](../../tools/audio/check_dmusic.py) checks eight base tracks offline. | Provide private references. Check all expected pairs and enforce thresholds explicitly. Use [wavstats.py](../../tools/audio/wavstats.py) for silence, clipping and levels. Include a human check for reverb, output-device behavior, text and visual defects. |
| Saves, replay and simulation | [simparity/run.py](../../tools/simparity/run.py) creates fresh profiles, records ticks and save calls, and can reload a retained autosave. [M1 replay](../../tests/m1/replay/run_replay.py) exercises static and dynamically loaded random-map code, including negative controls. | Add manual-slot overwrite, failure recovery and cross-edition isolation tests. Independent Windows captures are private inputs. Repeated Mac agreement alone cannot exclude a shared bug. |
| Frame, CPU, memory and GPU metrics | [perf/run.py](../../tools/perf/run.py), [idle_cpu.py](../../tools/perf/idle_cpu.py), [mac_session.py](../../tools/lan/mac_session.py#L188) and the kit presenter provide timestamps, simulated time, process/thread CPU, sampled RSS and GPU command times. | Add precise tick spans, peak memory, a foreground benchmark and an external GPU trace where available. Instruments needs full Xcode and may require profiling permissions. |
| Multiple instances and multiplayer | [game_ports.py](../../tools/game_ports.py) serializes cooperating runs. [run_lobby.py](../../tests/lobby/run_lobby.py) checks UI changes, paint time and an outgoing advert. The LAN runner can drive two separately provisioned hosts. | Menu-only instances can share a Mac with isolated profiles. Full server runs need independent network environments. Require two Macs for acceptance, permission for Local Network access on the actual launch path, and authorized ZeroTier membership for remote trials. |
| Crash, hang and diagnostic collection | [boot.cpp](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/boot.cpp#L304) has a watchdog and fault handler. The scripts and runners have deadlines and collect selected logs, frames, packet records and CSVs. | Add progress monitoring, unique run directories, crash correlation and safe cleanup. A live process may stop advancing while still rendering frames. |

## Repeatable base-game sequence

From the repository root after [developer setup](../reference/build.md), in a clean shell with no inherited game overrides, while the player's game is closed. The blocks assume the same shell. Check each result before continuing. Never point a runner's output at an existing profile. Some runners clear their output directory on entry.

```sh
umask 077
py="$PWD/.venv/bin/python"
mkdir -p analysis/runs
run=$(mktemp -d "$PWD/analysis/runs/base.XXXXXXXX")
"$py" tools/test.py
"$py" -I tools/lan/test_eelan.py
# On the assessment Mac use the bounded native recipe in PERFORMANCE_BASELINE.md.
# On a host with working folder discovery use the normal native runner.
"$py" tools/test.py --native
```

The default wrapper runs project pytest modules then the kit's portable list. [test_simparity.py](../../tests/test_simparity.py) covers synthetic streams, including a changed tick and a truncated line. The independent [decoder self-test](../../tools/lan/test_eelan.py) synthesizes pcap and pcapng data. Native tests build `check_binaries` and select CTest labels, so check what actually ran, skipped or failed. The kit's generic `--gameplay` looks for `smoke/native-options.script`, absent here. Use the project's `--menus` instead. See [kit/tools/test.py](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/tools/test.py#L68).

For a new checkout, set `GOLD` to the absolute installed Gold folder containing the base subfolder and the owner's install script. The installer executable alone belongs on the packaged import path. [seed_user.py](../../tools/boot/seed_user.py#L41) searches specific locations for the script. Linking the base folder alone can leave fresh test users without the registry key. Check for “CD key present” in the seeding output without displaying the value.

```sh
"$py" tools/setup.py --install "${GOLD:?set GOLD}/Empire Earth"
script=goggame-1207658777.script
if test -f "$GOLD/$script" && ! test -e "original/gog/$script" && ! test -L "original/gog/$script"; then
  ln -s "$GOLD/$script" "original/gog/$script"
fi
"$py" tools/run.py --no-open --user "$run/profile"
"$py" tools/test.py --boot
"$py" tools/test.py --menus settings random-map keyboard
"$py" tools/test.py --eh
"$py" tools/test.py --m1
"$py" tools/test.py --m1-replay
"$py" tools/audio/check_dmusic.py --build
command -v timeout && "$py" tools/test.py --simparity
"$py" tools/test.py --app-frames
```

Create the script link only if the destination is absent. Keep it inside ignored `original/`. Verify that `timeout` exists before running the simulation or performance wrappers. They invoke that executable directly. Building `ee_boot` also builds the three probe plugins in [mods/CMakeLists.txt](../../mods/CMakeLists.txt). A windowed app build alone may leave them missing.

**Expected evidence.** Look for `build/boot/main-menu.ppm`, `build/menus/<scenario>.log`, corresponding PNG directories and `analysis/simparity/mac/mac-*.csv`. Archive each run privately before another run reuses these names. [random-map.script](../../tests/menus/random-map.script) selects the town center after reaching the 800×600 HUD. The runner checks dimensions and changing frame hashes. Add an assertion that the selection panel changed appropriately. Verify exact scenario counts because [the menu filter](../../tests/menus/run_menus.py#L251) can silently select zero scenarios when given an unknown name.

For the **packaged** build only, set `app` to the absolute path of a staged, trusted distribution app. Exercise the installer separately from the developer symlink.

```sh
launcher="${app:?set app}/Contents/MacOS/EmpireEarth"
"$py" tools/check_app.py "$app"
EE_HOME="$run/player" "$launcher" --no-ui --import "${GOLD_INSTALLER:?set GOLD_INSTALLER}" --no-play
EE_HOME="$run/player" "$launcher" --status
EE_HOME="$run/player" "$launcher" --check-ports
```

Require a ready status and repeat with the same home to check warm reuse. [launcher.m](../../app/launcher/launcher.m#L1583) imports only in the `needs-import` state. Use a new home for wrong-version, incomplete, interrupted and alternate-edition tests. Its UI launch rotates `Logs/game.log` to `game.previous.log` and records `launcher.log`. Capture stdout and stderr for non-UI runs. Port conflicts only warn in non-UI mode, so honor the separate check.

## What counts as deterministic

A **physics tick (PT)** advances the simulation. A **communications tick (CT)** can deliver multiple PTs, inputs and a checksum request. [simparity.c](../../mods/simparity/simparity.c#L69) traces a world checksum, RNG, input count and unit count per PT. Optional rows expand units, players, calls and random draws. The probe knows specific base addresses and layouts. Disable it for unknown hashes until the corresponding expansion fields and calling conventions are independently verified.

* Preserve the no-argument `--simparity` preset. Supplying any extra option replaces the entire preset in [tools/test.py](../../tools/test.py#L55). Defaults include two short games with the civilization timer disabled, forced seed 1000, pinned 40 PT/s, minute autosaves, save-call tracing and a subsequent two-minute load. This is a controlled experiment. Repeat longer tests with normal timers and real commands.
* [compare.py](../../tools/simparity/compare.py#L251) compares common PTs, normalizes CTs and drops the second checksum when flags differ. Its JSON reports player/call differences separately. [run.py](../../tools/simparity/run.py#L330) tolerates certain downstream differences after saves landed at different PTs, skips absent Windows references and skips loads from a different starting PT.
* Require equal manifests, seed, flags and settings, a single intended game, uninterrupted coverage through a declared final PT and all requested row types. Record **partial** coverage and first differing PT when save schedules diverge. Compare equal-state reloads twice, verify subsequent orders, and check every due save posted, completed successfully and produced a readable file. Never carry this single-player timing tolerance into multiplayer.
* On divergence, narrow to the first mismatch, then rerun that window with `--units`, `--players`, `--draws` or `--ai-sched` as appropriate. Compare against a separately captured same-edition Windows stream before accepting behavior changes. The reference writer is [checksum_trace.js](../../windows/frida/checksum_trace.js).

```sh
s=analysis/simparity/mac
"$py" tools/simparity/compare.py "$s/mac-1.csv" "$s/mac-2.csv" --json "$run/pair.json"
```

## Measuring and diagnosing slow frames

Use a fixed private save for repeated performance runs, plus scripted random maps for coverage. A sample diagnostic pass follows. Use a fresh directory per repetition and omit samples and scheduler tracing from baseline runs.

```sh
p="$run/pan"
"$py" tools/perf/run.py --app "$PWD/build/EmpireEarth.app" \
  --load "${SAVE:?set SAVE}" --width 800 --height 600 --minutes 1 --pan 1 \
  --out "$p" --sample 60:10 --env RECOMP_SCHED_TRACE=1 \
  --env "RECOMP_SCHED_TRACE_TIMELINE=$p/timeline.csv"
"$py" tools/perf/late_frames.py "$p" --threshold 20
"$py" tools/perf/sample_report.py "$p/sample-60.txt"
```

Check that the sample actually exists and overlaps gameplay. Align `log.txt`, `summary.json`, `perf.csv` and the scheduler timeline using the recorded clock offsets. Investigate loader, simulation and rendering thread holds separately. The [performance probe](../../mods/perfprobe/perfprobe.c) reads counters every 250 ms. This estimates throughput and first activity within sampling error. Per-tick execution time requires separate entry and exit timestamps.

[run_app.py](../../tests/menus/run_app.py) checks guest presents at the configured cap and reports the uncapped setting. [perf/run.py](../../tools/perf/run.py#L198) uses guest presents after click + 10 s and a separate last-60%-of-sealed-intervals heuristic. Background, silent, lower-priority runs can be throttled. For actual visible FPS, use a foreground trial, a validated gameplay interval, unique frames and [presenter rows](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/present_thread.cpp#L290) with `display_ack=1`, `repeat=0` and positive `presented_s`. Report repeats, drops and fallback counts separately. `gpu_ms` covers a command buffer. For CPU use the change in user plus system seconds divided by elapsed seconds, with 100% equal to one core. A peak from ten-second RSS samples can miss short spikes. Retain a high-water mark from a direct child separately from sampled steady-state RSS. System or app GPU utilization requires a separate validated instrument such as a Metal System Trace. Validate permissions and available templates locally. See [performance baseline](PERFORMANCE_BASELINE.md) for the reporting protocol.

## Two-Mac verification

**Isolation.** A profile gives separate writable files. It cannot isolate fixed sockets. The [game ports lock](../../tools/game_ports.py) uses `flock` in the user's temporary directory. Another user, a different temporary root, a manually launched player or a nonparticipating process can still collide. Keep a common lock directory, serialize even single-player server runs, and preflight the ports. The packaged check covers UDP 33334 and TCP 33335/33336. Also check LAN discovery on UDP 8585. `EE_GAME_PORTS` changes the launcher's check list only. A second Mac remains the simplest accurate peer.

**Test layers.** On a permitted test network, run the loopback plugin harness, then one lobby, then a real match. Lobby hosting may advertise to other devices. [run_plugin.py](../../tests/lan/plugin/run_plugin.py) verifies a synthetic connection request sent by the translated plugin. [run_lobby.py](../../tests/lobby/run_lobby.py#L151) checks chat, dropdown and advert evidence. Neither establishes discovery on another computer.

```sh
"$py" tools/build.py --cmake-target ee_tcp_plugin_harness
"$py" tests/lan/plugin/run_plugin.py
"$py" tools/test.py --lobby
```

**Headless base-game trial.** With `ee_boot` and probes built, run this in one terminal per Mac. Set `role=host` on the first and `role=join` on the second. Use paths without spaces or `#` because the input script's `follow` command parses one word. Save the printed directory for control commands.

```sh
umask 077
mkdir -p analysis/runs
d=$(mktemp -d "$PWD/analysis/runs/lan.XXXXXXXX")
echo "$d"
RECOMP_EE_CHECKSUM_TRACE="$d/mac-stream.csv" \
  .venv/bin/python -I tools/lan/mac_session.py run "${role:?set role}" \
  --out "$d" --minutes 45 --width 800 --height 600
```

In a second terminal at the same checkout, set `d` to that machine's session path. The [host script](../../tools/lan/scripts/host.script) reaches a room and the [join script](../../tools/lan/scripts/join.script) reaches the list. **Joining, readying and starting require additional steps.** Inspect the frames before sending any location-dependent input. `say` accepts one or more script instructions. During this initial calibration an operator or agent must choose them.

```sh
.venv/bin/python -I tools/lan/mac_session.py status "$d"
.venv/bin/python -I tools/lan/mac_session.py say "$d" 'dump checkpoint'
# After completing the match and leaving the session
.venv/bin/python -I tools/lan/mac_session.py say "$d" 'quit' 'end'
# Once the runner exits
.venv/bin/python -I tools/lan/mac_session.py report "$d" --lag
.venv/bin/python -I tools/lan/mac_session.py checksums "$d"
.venv/bin/python -I tools/lan/eelan.py export "$d/lan.pcap" --out-dir "$d/decoded"
```

* Add a coordinator that waits for the actual advert, selected game, two-player roster, matching versions/data, ready, start and first advancing PT on both sides. Followed lines can fail and be skipped. Require explicit frame or session-event acknowledgments before the next step. Include commands from both players, pause/resume, multiple autosaves, an orderly end and a second trial with roles exchanged.
* [mac_session.py](../../tools/lan/mac_session.py#L341) compares only overlapping checksum ticks. It can return success with **no pair or no shared ticks**. The game transmits client checksums. The host computes its own locally. Require real host `W` rows with flags 1 and dump 0, the matching client's 0x32 responses, and verified peer identities. Compare both local streams by CT in a private analysis step. Detect conflicting duplicates before the dictionary collapses them. Count expected requests, gaps and first mismatch. Missing evidence is inconclusive. Any mismatch, unexplained disconnect, out-of-sync removal or dump requires investigation.
* Repeat with visible packaged apps on fresh, already initialized homes via `run ROLE --app APP --home DIR`. [The app runner](../../tools/lan/mac_session.py#L156) collects app logs, network data, presenter timing and CPU/RSS. Its Launch Services environment does not explicitly forward the checksum probe. Verify local trace availability independently or label the run a player smoke test. Record the deployed app's own Local Network approval. A terminal-launched build can have different permission behavior.
* Repeat on two different physical networks over a pre-authorized ZeroTier network. [Winsock](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/winsock.cpp#L1598) fans broadcasts across eligible interfaces. A guest capture records intended traffic, so require receipt on the remote side, the expected virtual peer addresses and evidence of the selected route. Check discovery before blaming the simulation. Separate missing broadcast, blocked lobby connect, version rejection, load failure, lag and divergent checksums. Use the LAN list. The [upstream session notes](../reference/lansession.md) report a GOG Direct Connect limitation. Revalidate ports, messages, timing and checksum cadence independently for the expansion.

## Proposed supervisory harness

Keep Python as the coordinator. Start with one manifest and subprocess wrappers around existing tools. Introduce no always-on service or public game-backed CI.

```mermaid
flowchart LR
  A[Record revision and fixture] --> B[Build once]
  B --> C[Portable and native checks]
  C --> D[Strict boot and scripted map]
  D --> E[Repeat ticks and reload save]
  E --> F[Foreground Metal trials]
  E --> G[Paired Mac trials]
  F --> H[Validate evidence and compare]
  G --> H
  H --> I[Private evidence and scrubbed summary]
  I -->|Targeted rerun| A
```

1. **Declare the trial.** Pin repository and kit SHAs, edition and executable digest, expected modules, toolchain, machine, OS, window/guest/drawable sizes, refresh and cap, renderer, audio, priority, seed, save or map fingerprint, players, commands, warm-up, measured interval, checkpoints and deadlines. Store no credentials. Keep one editable scenario definition per edition and version.
2. **Preflight and build.** Verify the selected installation, key presence, required references, free space and fixture hashes. Isolate output per checkout and edition. Key translation caches by configuration, database, translator and input hashes. Regenerate when any change. Block concurrent rebuilds of active binaries. Never run unreviewed contributions with access to private game data.
3. **Launch and observe.** Create a new owner-only profile and explicit registry per trial. Clear inherited overrides first because [an explicit registry wins over the headless user directory](../../app/ee_main.cpp#L739). Acquire the lock once, leaving it to existing wrappers where they already hold it. Stream logs and track subprocess identity. Record monotonic milestones, last advancing frame and PT/CT. Treat loading, script waits, pauses and stalls separately. Avoid feeding a second UI automation tool into the app. Desktop event injection may require Accessibility consent.
4. **Bound failures.** Preserve status, signals, last good checkpoint, errors and log tail. Headless exit codes include 4 for watchdog, 5 for fault, 6 for runtime abort and 7 for unfinished script. A normal exit can follow a deadline. Require positive scenario completion. On a suspected stall, collect a short `sample` where allowed, request graceful close, then stop only the identified test child after a grace period. Correlate available crash reports by process, launch time and PID. Verify port release, then close the disposable profile.
5. **Judge and iterate.** Produce per-check results of pass, fail, blocked or inconclusive. Validate fresh artifact names, sizes, counts, PT coverage and declared references before judging success. Keep failures even if a retry passes. Compare matched baseline and candidate trials, alternating order and separating timing runs from tracing. Investigate variance before setting performance gates. Reproduce the first failing stage, narrow the trace, change one variable, then rerun that test and all affected base checks.
6. **Contain artifacts.** Use `analysis/runs/<id>/` for the manifest, private logs, images, timings, traces and diagnostics. Bound storage and retention. Keep registry, saves, generated code, binaries, video, audio, crash reports, captures and raw profiles local. Share only reviewed aggregate numbers and sanitized failure summaries. Add synthetic controls for zero scenarios, missing frames, stale CSVs, truncated streams, one altered checksum and a stalled child. The supervisor must detect each injected failure before it can qualify a release.

**Smallest useful increment.** Automate one base run through strict boot, a selected random map and two matched simulation streams. Require the expected images, a minimum PT window and successful reload. Rehearse failure handling on synthetic inputs first. Add visible frame timing and two-machine coordination once these results are trustworthy.

## Permissions and test topology

* [Apple's privacy controls](https://support.apple.com/en-is/guide/mac-help/-mchl211c911f/mac) govern actions including local network use and Accessibility. [Screen and system audio recording](https://support.apple.com/en-euro/guide/mac-help/mchld6aa7d23/27/mac/27) is a separate permission. Use internal scripted input and frame dumps whenever they answer the question. Request consent only for the relevant external recorder, automation process or game. A selected file or user-provided folder can avoid a broad automatic search. Real audio output, focus capture, prompts and perceived responsiveness need operator checks.
* For remote trials use a managed private network with both peers authorized. [ZeroTier's protocol documentation](https://docs.zerotier.com/protocol/) explains the broadcast setting, multicast recipient limit and why ad-hoc IPv6 networks cannot carry this discovery flow. [Routed integration](https://docs.zerotier.com/route-between-phys-and-virt/) can also lose broadcasts. Check equivalent IPv4 subnet assignment, no conflicting local subnet, broadcast enabled, applicable flow policies and observed recipient addresses. Never widen access globally just to clear a test.
* **Local adjustment.** On the assessment Mac the default native launcher test hung in folder discovery. Use the constrained CTest recipe in [the measurement log](PERFORMANCE_BASELINE.md) for automated runs until that dependency is removed. The packaged LLVM environment variables are in [the handoff](OPEN_QUESTIONS.md). For two simulated peers, isolate profiles, registry, outputs, ports and network stacks. Two processes alone cannot certify multiplayer.
