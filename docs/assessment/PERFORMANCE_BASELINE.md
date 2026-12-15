# Measurement record and benchmark protocol

**2026-12-15 · Partial baseline.** The host, compiler tools, synthetic renderer and non-game test paths were exercised. A playable build was blocked before launch. There are no local gameplay measurements for either edition. The upstream [performance notes](../reference/performance.md) describe other machines and runs.

## Conditions for every measurement below

| Field | Observed condition |
|---|---|
| Checkout | ee-macos `136d78fdf6608c869f0621942c7dfeba144a74e4`, kit `052ca9fe059f7f8b93b7a52df6e5d800a09045c3` |
| Hardware | Mac17,8, Apple M5 Pro, 18 CPU cores, 20 GPU cores, 24 GiB unified memory. System reported AC power at inspection. Thermal state, power mode, refresh and background load uncontrolled. |
| OS and display | arm64 macOS 27.0 (26A428), Metal 4 reported, display 3456 × 2234 Retina. No game window or configured game resolution. Renderer microbenchmark uses its own offscreen 1024 × 768 × 32 surface. |
| Host build | Command Line Tools, Apple clang 21.0.0, Git 2.54.0, uv 0.13.15, CPython 3.12.16, CMake 4.1.2, Ninja 1.13.0, Release, eight build jobs. Packaged freestanding clang and LLD 23.1.3 used only for separate toolchain checks. |
| Game settings | No owner files linked. No seed, map, saves, video, audio, real lobby or units under test. The repository's 120 fps default is a setting. It is not a result. |
| Artifacts | Run logs, sample, synthetic frames and release archive retained locally under ignored `build/assessment/`. CTest also overwrites `Testing/Temporary/LastTest.log` on rerun. No machine paths, game artifacts or raw logs belong in Git. |

## What ran and what failed

| Trial | Observation | Boundary |
|---|---|---|
| First `tools/test.py` | Project 144 passed / 4 skipped in 6.91 s, kit 505 / 10 in 26.63 s. Wrapper 35.91 s elapsed. Second run 144 / 4 and 505 / 10. | First timing includes interpreter and wrapper work. Skips included real installer fixtures, linked inputs, Launch Services, developer game/icon, smoke scenario, glslc and optional toolchain paths. Repeat with `PYTEST_ADDOPTS=-rs`. |
| `tools/build.py --target player --jobs 8` | **59.29 s** elapsed, 186.34 user and 37.48 system CPU seconds. `/usr/bin/time -l` reported 354,680,832 bytes maximum RSS. Three later invocations reported no work. | Fresh player CMake tree with dependencies, one sample, some concurrent diagnostics. The OS figure is not aggregate memory across concurrent compiler jobs. Translation, game compilation, launcher packaging and incremental edit costs remain unknown. |
| Player executable | arm64 Mach-O, strict deep codesign verification passed. Four `test_player_host.py` tests passed. Version reported `EmpireEarth 052ca9f (metal)`. `nm -m` confirmed weak `_recomp_index_of`. | Version, layout, symbols and resource checks run before gameplay. The [hook question](ARCHITECTURE.md) still needs loaded bundles. |
| Launcher and package | Upstream v0.8.2 ZIP verified by SHA-256, signature and `tools/check_app.py`. Its isolated `--status` returned `needs-import`, `Logs/launcher.log` recorded startup, `--check-ports` exited 0. Source first-run CLI returned the same status. A directory without game files failed probe as expected. | Downloaded package, separate from the host compiled above. Port availability was momentary. It neither tests discovery nor covers UDP 8585. |
| Toolchain | Direct pytest of `kit/tools/tests/test_toolchain.py` and `kit/tools/recomp/tests/test_freestanding.py` with release tools enabled returned 24 passes, 1 failure. Rerun deselecting the manifest test passed 24. | The staged-tree check found exactly one missing notice among 1,153 expected entries. [Packaging](../../tools/package_app.py#L249) deliberately replaces that file with combined notices at Resources level. The release subtree is not an untouched staging tree. Synthetic translation, linking and read-only execution worked. Do not globally replace Apple clang with the bundled compiler. |
| Native checks | Both `tools/test.py --native` and `kit/tools/test.py --native --preset macos-stub` built. Both stalled at `launcher_tests` and were stopped. Separate HOME alone still timed out after 25 s. With app and volume reads denied, **41/41 CTest entries passed per configuration**, in 6.15 and 6.10 s respectively. | Overlapping suites. `runtime_tests` explicitly skipped game-image checks. Bink and other optional cases also skipped internally. The restricted run does not validate machine-wide discovery. |
| Stall diagnosis | A one-second `sample` of the test process showed all 792 stack samples inside directory opening under `test_detection → detect_installs → detect_under`. The isolated launcher retry passed 214 assertions. | [Detection](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/launcher/launcher.cpp#L1054) scans real locations including mounted volumes. The specific path and OS reason were not established. Another attempt without writable scratch produced assertion failures and signal 11. Set `RECOMP_LAUNCHER_TEST_DIR` explicitly. |
| Negative controls | Mock M1 replay passed a matching capture and detected a one-byte mismatch. Synthetic LAN decoder passed and reported the injected disagreement on one of two checksum ticks. A **header-only pcap returned 0** from `mac_session.py checksums` with no peer evidence. | Offline parser and harness tests only. A supervisor must reject an empty comparison. |
| Real game | `tools/build.py --target app` and `tools/test.py --boot` both exited 1 with absent targets `recomp_app` and `ee_boot`. Explicit `--regenerate` required setup. `tools/run.py --no-open` confirmed the game was unlinked. | Expected without translation. These are preflight/build failures. No game crash or game launch was observed. |

### What counts as a passing comparison

A second experiment used one local synthetic world row at CT 10 and a synthetic reference row. The comparison returned **0** when the reference was at CT 20, **1** for a different checksum at CT 10, and **0** for a matching checksum at CT 10. Only the middle case reported a first mismatch. Also, `tools/test.py --menus --no-build assessment-nonexistent` returned **0** with zero scenarios selected. All of these are measured behaviors. Validate coverage before interpreting exit status.

Reproduce after creating the empty capture in the command block below. No network traffic or game files are needed.

```sh
python tools/test.py --menus --no-build assessment-nonexistent
echo "invalid scenario exit $?"
python - "$d" <<'PYTEST'
from pathlib import Path
import json, subprocess, sys
out = Path(sys.argv[1])
(out / "mac-stream.csv").write_text("W,10,100,0,1,000000ab" + chr(10))
for tick, value in [(20, "ff"), (10, "ff"), (10, "ab")]:
    ref = out / "synthetic.json"
    ref.write_text(json.dumps({"world": [[0, 0, tick, 0, 1, value]]}))
    result = subprocess.run([sys.executable, "-I", "tools/lan/mac_session.py",
                             "checksums", str(out), "--frida", str(ref)])
    print(tick, value, result.returncode)
PYTEST
```

## Synthetic rendering only

[The test](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/tests/d3d7_gpu_tests.cpp#L251) compares reference and GPU scenes, checks cursor blits and then times 120 synthetic frames of texture and render-state changes at 76 inner draws per frame. Submission includes guest calls and encoding. Completion adds a final GPU drain. All six invocations passed 156,940 assertions each. The first invocation wrote 46 readable PPMs (23 reference/GPU pairs) and is excluded from timing. Five following fresh processes ran sequentially without dumps. No onscreen display, simulation, vsync pacing or game input was involved.

| Run | Submitted ms/frame | Including GPU finish ms/frame | Peak process RSS bytes |
|---:|---:|---:|---:|
| 1 | 0.714 | 0.714 | 421,511,168 |
| 2 | 0.733 | 0.733 | 421,527,552 |
| 3 | 0.689 | 0.689 | 421,593,088 |
| 4 | 0.706 | 0.706 | 421,445,632 |
| 5 | 0.702 | 0.702 | 421,642,240 |

Median of five run means **0.706 ms/frame**. The equality of the rounded columns says little about GPU occupancy. RSS covers the whole process, including correctness tests. Neither a gameplay FPS estimate nor per-frame tail latency can be derived from these averages.

## Reproduce the local checks

Use [setup](OPEN_QUESTIONS.md) first. The restricted CTest invocation is a local workaround for this host. Use plain CTest when discovery runs normally. Give every run a writable, empty test directory. Avoid using the normal player profile for any test.

```sh
source .venv/bin/activate
umask 077
mkdir -p build/assessment
d=$(mktemp -d "$PWD/build/assessment/repeat.XXXXXXXX")
mkdir "$d/frames" "$d/home"
export RECOMP_PROFILE_DIR="$d/profile" RECOMP_LAUNCHER_TEST_DIR="$d" PY="$PWD/.venv/bin/python"
PYTEST_ADDOPTS=-rs python tools/test.py
/usr/bin/time -l python tools/build.py --target player --jobs 8
host="$PWD/build/player/EmpireEarth.app"
codesign --verify --deep --strict "$host"
RECOMP_PLAYER_HOST_BINARY="$host/Contents/MacOS/EmpireEarth" \
  python -m pytest -q kit/tools/recomp/tests/test_player_host.py
python tools/test.py --compile-only --jobs 8
python kit/tools/test.py --compile-only --preset macos-stub --jobs 8
for tree in build/cmake/macos kit/build/cmake/macos-stub; do
  HOME="$d/home" /usr/bin/sandbox-exec -p '(version 1)(allow default)(deny file-read* (subpath "/Volumes")(subpath "/Applications"))' \
    .venv/bin/ctest --test-dir "$tree" -L 'nogame|game|gpu|device' --timeout 25 --output-on-failure
done
RECOMP_D3D7_TEST_DUMP="$d/frames" build/recomp/d3d7_gpu_tests
for n in 1 2 3 4 5; do
  /usr/bin/time -l build/recomp/d3d7_gpu_tests >"$d/metal-$n.log" 2>&1 || break
  grep -E 'ms/frame|checks,|maximum resident' "$d/metal-$n.log"
done
bash tests/m1/replay/selftest/run.sh
python -I tools/lan/test_eelan.py
python -c 'from pathlib import Path; import struct,sys; Path(sys.argv[1]).write_bytes(struct.pack("<IHHIIII",0xa1b2c3d4,2,4,0,0,65535,1))' "$d/lan.pcap"
python -I tools/lan/mac_session.py checksums "$d"
echo "empty capture exit $?"
```

## Measurements still required

Every gameplay row is **unavailable** on this machine for this assessment. Fill one record per trial. Use a manifest with the hardware, OS build, game and kit revisions, edition and data hashes, compiler, cold/warm cache definition, power and thermal state, guest size, drawable size, window mode, display refresh, renderer, frame cap, vsync, audio, foreground state, seed, map, player count, difficulty, game speed, actual unit counts, input script digest and time window.

| Unavailable measurement | Proposed definition and collection |
|---|---|
| Translation, compile and first launch | Time setup/export, translation, compile, link, import and launcher separately. Use a new private home for cold runs. Compare warm no-change and one edited host source. Measure process start to first validated interactive menu frame, including a separate movie-skip run. |
| Map and save/load latency | Timestamp start click to first advancing PT and first responsive HUD separately. Time save request to successful close and readable file, then load click to first resumed PT. `tools/perf/run.py:154–203` samples PT progress, so this is approximate until direct markers exist. |
| Average and 1% low FPS, frame tails | Collect foreground display acknowledgments. Within the scripted gameplay interval take positive differences in milliseconds between consecutive unique nonrepeat `presented_s` values with `display_ack=1`. Count gaps, drops, repeated frames and invalid rows separately. Report `1000 / mean(dt)`, `1000 / mean(slowest ceil(N/100) intervals)` and nearest-rank p50/p90/p95/p99/p99.9 frame times. Flag non-monotonic or missing acknowledgments. |
| Tick duration and scheduling | Time simulation update entry/exit with a monotonic clock, count missed deadlines, compare p50/p95/p99 CPU and elapsed tick costs separately from PT/s and simulated seconds per wall second. A paced PT interval includes waits. |
| CPU, GPU, memory | Sample PID and threads every second, %CPU on a 100%-per-core scale, steady RSS median after warm-up and peak RSS with high-water accounting. Repeat with `sample` or Instruments and Metal System Trace for hotspots and GPU busy time. `xcrun --find xctrace` failed with Command Line Tools alone. `gpu_ms` per submission cannot measure total GPU utilization. |
| Scaling and stability | Use matched private saves near 50, 200, 400 and the verified high population limit. Record actual active/visible counts and effects. Compare idle, camera pan and battle. Soak for two hours with autosave rotation, tracking memory growth, hangs, dropped frames, checksum coverage and clean exit. |

**Trial design.** First use a verified 800 × 600 scripted map at 32 bits, then a separate 1920 × 1080 foreground profile with recalibrated input. Freeze a private map/save and camera. Use one warm-up then at least five alternating baseline/candidate runs of 120 measured seconds after 30 seconds settling. Summarize per-run distributions, median and spread across runs. Report failures alongside completed trials. Only gate a change after estimating run-to-run noise and repeating a suspected regression. Never fold instrumentation, screen recording, thermal throttling or background-window runs into the clean foreground series.

**Important source caveat.** [perf/run.py](../../tools/perf/run.py#L235) uses the last 60% of nonrepeat sealed intervals for `display`. Its `game_frames` are guest presents more than ten seconds after the click. It runs silent, behind other windows at reduced priority. Neither statistic establishes actual visible frame cadence. See [Automated testing](AUTOMATED_TESTING.md) for the diagnostic command and the proposed observer.
