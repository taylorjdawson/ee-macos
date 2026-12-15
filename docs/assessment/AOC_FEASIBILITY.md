# The Art of Conquest feasibility

**Proceed with a bounded compatibility experiment.** A reusable translator and Windows runtime make the expansion plausible. No expansion build or gameplay has been established. The cheapest useful decision is whether one exact GOG Gold build can produce a complete, independently validated set of translation inputs and a strict-load report. Defer the player-facing installer until that question and basic gameplay have been settled.

This assessment targets the [pinned base source](https://github.com/maxgraf96/ee-macos/tree/136d78fdf6608c869f0621942c7dfeba144a74e4) and [kit](https://github.com/maxgraf96/recomp-kit/tree/052ca9fe059f7f8b93b7a52df6e5d800a09045c3). Paths and line numbers below refer to that snapshot. See [architecture](ARCHITECTURE.md) for the existing flow and [implementation plan](IMPLEMENTATION_PLAN.md) for time estimates.

## What the evidence supports

| Evidence | Finding | Consequence |
|---|---|---|
| Measured from checked-in metadata | GOG ID `1207658777`, build `58180155540805121`, 294 base files, 413,292,860 bytes and five empty folders in `db/gog-files.json`. The nine module hashes agree between `game.toml`, `db/functions/` and `db/win32-imports.json`. | These are reference values. They do not establish what is installed on either Mac. |
| Measured from the database | 48,552 function records, of which 47,980 pass `tools/inputs/sidecar.py:12–17`. The base EXE alone accounts for 36,887 eligible entries, about 77%. The engine DLL accounts for 5,218. | Even exact reuse of every DLL leaves the largest set of entry points to validate. Counts include thunks and exception machinery. They are neither estimates of lines to rewrite nor translated-code coverage. |
| Measured from the inventory | 519 distinct external DLL/function pairs across 18 DLL names. The list excludes internal engine/runtime imports and cannot capture every dynamically resolved function. | Diff the expansion by module, symbol and ordinal. The existence of a shim does not prove the expansion uses supported semantics. |
| Source inspection | `tools/firstrun/sources.py:108–158,202–205` recognizes the sibling folder and `EE-AOC.exe` to explain an exclusion. `inno.py:19–24,74–94` extracts a base-only allowlist. `tests/test_firstrun.py:96–103,224–228,548–549` exercises that policy with synthetic files. | A base import cannot serve as a complete expansion source. Preserve those base-mode tests. |
| Research leads only | [Plan D1](../PLAN.md) anticipates low cost. [Community notes](../research/community-re.md) §8 and `db/community-symbols.json` contain 64 `aoc_counterpart_va` fields and leads on a different build string, globals and object layouts. | These are candidate landmarks. There is no expansion module in the nine function databases. Verify every offset and calling convention against the exact installation before use. |

### Reproduce the metadata and host experiment

Ran the following from the repository root. This only reads project metadata. The last step changes three synthetic values in memory and renders a distribution header twice.

```sh
.venv/bin/python -IB - <<'PY'
from pathlib import Path
import json, sys, copy
sys.path[:0] = ["tools/firstrun", "tools/inputs", "kit/tools"]
import sidecar, verify, game_config, gen_game_config
db = [json.loads(p.read_text()) for p in Path("db/functions").glob("*.json")]
mods = dict(verify.load_modules())
files = verify.load_manifest()["files"]
api = json.loads(Path("db/win32-imports.json").read_text())
assert set(mods) == set(json.loads(Path("db/inputs.json").read_text())["inputs"])
assert mods == {k:v["sha256"] for k,v in api["modules"].items()}
assert mods == {d["module"]["name"]:d["module"]["sha256"] for d in db}
assert set(mods) <= files.keys()
print(len(files), sum(s for s,_ in files.values()), len(api["external"]),
      sum(map(len, api["external"].values())))
print(sum(len(d["functions"]) for d in db), sum(len(sidecar.translated(d)) for d in db))
a = game_config.load(Path.cwd())
b = copy.deepcopy(a)
b["game"].update(executable="Synthetic.exe", sha256="0"*64)
b["aux_modules"][0]["sha256"] = "1"*64
x, y = [gen_game_config.render_header(cfg, developer_paths=False) for cfg in (a,b)]
print([line.split()[1] for line in x.splitlines() if line not in y.splitlines()])
PY
```

Observed `294 413292860 18 519` and `48552 47980`. The changed definitions were `RECOMP_EXECUTABLE`, `RECOMP_EXE_SHA256` and `RECOMP_AUX_MODULES`. This tests configuration generation only.

**Why this matters.** The kit compiles module names, hashes, addresses, guest root and arena settings into the host (`kit/tools/gen_game_config.py:16–20,47–58,73,93–98`). The loader uses the compiled EXE hash and auxiliary table (`kit/runtime/loader.cpp:33,397–428,942–974`). The launcher supplies paths (`app/launcher/launcher.m:726–751`), while the bundle loader reads load order (`kit/host/code_dir.h:14–18`). Changing an executable path and supplying new bundles alone would still select the base host's identity and memory assumptions.

## What to measure on an owned Gold installation

Start from a clean English offline installation with both sibling trees, or privately extract both from the same offline installer, keeping every numbered installer part together. Preserve the surrounding `goggame-1207658777.info`, `.hashdb`, `.script` and `goglog.ini` if present. Record game/build ID, language, installer filename and SHA-256. An absent file is an unknown until checked against the clean distribution. Keep identifiers and key values out of reports. Avoid game launches, writes to the installation or manual edits of product files during collection.

For a first read-only comparison, set `GOLD` to the local parent directory. The following is a **proposed** collection step for a clean install. It assumes the sibling names used by upstream. The PE tool prints abbreviated hashes, so the full file hashes are collected separately. Keep the outputs private. Check the PE report for `ERROR` lines because `tools/peinfo.py` catches exceptions per file.

```sh
: "${GOLD:?Set GOLD to the installed Empire Earth Gold directory}"
(
  set -eu
  umask 077
  mkdir -p analysis
  report=$(mktemp -d "$PWD/analysis/gold.XXXXXXXX")
  for name in "Empire Earth" "Empire Earth - The Art of Conquest"; do
    (
      cd "$GOLD/$name"
      find . -type f -exec shasum -a 256 {} + | LC_ALL=C sort
    ) > "$report/$name.sha256"
    find "$GOLD/$name" -type f \( -iname '*.exe' -o -iname '*.dll' \) \
      -exec .venv/bin/python -IB tools/peinfo.py -v {} + > "$report/$name.pe"
  done
  printf 'Private output in %s\n' "$report"
)
```

For a decision-quality inventory, add the following checks. The commands above are a starting point and do not establish completeness.

| Question | Required evidence and interpretation |
|---|---|
| Which files are shared? | Join on normalized relative path, retaining original spelling, byte size and full SHA-256. Classify exact, renamed-identical, changed, unique and missing files. Flag case collisions and inventory empty folders. Compare each product subtree against `gogdb.read_hashdb` and the actual files. Treat player additions separately. Subtracting 294 from the full hash database also counts unrelated content. |
| Does the module graph match? | For every candidate record version fields if present, PE machine, image base, entry RVA, image extent, sections/flags, relocation coverage, TLS, imports including delay imports and exports by name and ordinal. Record the runtime plugin scan and dynamic lookups from an authorized, stock Windows session. `tools/inventory.py:14–46` hardcodes nine modules and two internal DLLs. Adapt its raw DLL-name handling for names containing spaces. Its default output replaces a tracked base file. |
| What does a clean launch actually read? | Compare Windows opens, misses, directory enumerations and registry queries through intro, lobby, map creation, Space Age, save and reload. Inventory SSA archives, language resources, campaigns, map scripts, media, lobby/version configuration and any reads across sibling roots. Store path classes, order and success flags, excluding values, player data and file contents. |
| Which settings matter? | Identify key **names**, types and presence, install path mapping, display modes, audio device and network adapter defaults. Check the install script against actual first-run queries. Verify fresh, migrated and missing-metadata cases. Do not transplant the base key or assume an empty registry is sufficient because a menu appeared. |

## Smallest safe architecture

```mermaid
flowchart TD
  S[User's GOG Gold source] --> D[Discover candidates and verify selected revision]
  D --> B[Existing base definition and home]
  D --> A[Expansion definition and separate home]
  B --> BH[Base host and private base bundles]
  A --> AH[Expansion host and private expansion bundles]
  K[Same pinned kit source and toolchain] --> BH
  K --> AH
  BH --> BP[Base writable profile]
  AH --> AP[Expansion writable profile]
```

**Proposed design.** Keep the root game configuration, default CLI behavior and base home stable. Add a second configuration root, tentatively `editions/aoc/`, only when real inputs are known. Resolve edition and supported revision once. Pass an explicit descriptor to discovery, export, build, run and package steps. It should bind config root, module graph, data manifest, registry policy, home, host and hook eligibility. Derive names and hashes from the selected configuration. Keep the schema small. The kit already accepts a game directory through `tools/kitpath.py:34–39`.

1. **Build two host variants from shared source.** Use separate CMake trees and generated include directories. Include the shared application targets from the new game root's `mods/CMakeLists.txt` (`kit/CMakeLists.txt:156`). Replace the headless target's dependency on the existence of `recomp_gen_h_milesmix` with a check of the selected module set (`app/CMakeLists.txt:17–26`). Choose the matching host from one launcher at process start. This costs an extra build and some app size. Measure that cost before considering a runtime-configurable loader.
2. **Separate all writable state.** Leave `~/Library/Application Support/EmpireEarth/` untouched for base users. Use a sibling such as `EmpireEarthAoC/` for the expansion, including import staging, locks, registry, path pointer, build cache, logs, saves and profile. Direct developer launches must also select the right home (`app/ee_standins.cpp:43–54`, `app/ee_main.cpp:739–750`). The import swaps the whole `Game` tree, and cache preflight and cleanup delete other work and old keys (`tools/firstrun/importer.py:292–306`, `pipeline.py:331–335,562–567`). A distinct cache key by itself would still let one edition evict the other.
3. **Bind identities before loading code.** Preserve the existing module, TOML, input digest, translator, header and compiler cache inputs (`pipeline.py:148–180`). Record and check edition, revision and compatible host ABI in import, build and launch records. Validate module set and complete bundle list before loading. Reject swapped records, interrupted builds from another version and stale outputs. Hold a shared machine port lock across editions when appropriate.
4. **Keep sharing conservative.** Share immutable function metadata only after a byte match, preferred-base match and compatible export and translation checks. Isolate changed modules by edition, even for identical filenames. `tools/inputs/export.py:49–54,70–86,195–203` uses global paths and name-based pins. Pass the selected database and pins into worker jobs. Likewise scope `tools/ghidra/common.py:10–43`, `tools/setup.py`, `tools/run.py` freshness checks, `tools/firstrun/pipeline.py:276–289,347–385` and the first-run status path. Never share precompiled game bundles across installations.
5. **Keep verification strict.** Parameterize `manifest.py:26–60`, `verify.py:27–48`, extraction filters, source classification, `importer.py:176–264` and launcher diagnostics. Retain per-module SHA-256 and full asset checks against a curated edition manifest. GOG's MD5s support file comparison. They are insufficient as the sole identity of executable code. Revalidate which optional base files are unused. The script and registry readers deliberately omit Mad Doc or EEAOC values (`tools/boot/seed_user.py:98–104`, `tools/firstrun/gogdb.py:74–91,127–191`). Add a scoped reader with synthetic redaction tests.
6. **Preserve packaging boundaries.** Include both reviewed sets of metadata and translation-free player hosts. Extend `tools/package_app.py:76–84` and `tools/check_app.py:45–55,112–119` to scan against **both** manifests, including renamed files. Test with synthetic negative fixtures. Keep game files, registry contents, listings, generated C, bundles, Ghidra projects, saves, captures and raw traces out of Git and distributions. Users build privately from their own installation on each Mac.

## Technical gates and failure modes

### 1. Translation and strict load

* Establish a non-overlapping map for EXE, DLLs, shims, heap, stacks and unused hook sentinels. Check the base assumptions of `game.toml:18–50,57–142` against actual section extents and memory demand. Measure peak allocations and file mappings during a large Space Age map and reload. The 640 MiB guest arena is a base choice, independent of available host RAM.
* Rebuild metadata for changed images privately. Review section classification and header handling (`tools/ghidra/pemodel.py:42–46`, `setup_program.py:3–15`). The special case depends on the slug `exe`. Audit RTTI, indirect calls, switch targets, embedded data, alternate entries and exception handlers. Review unresolved seeds after `regen.py:55–76` even if the command succeeds. Preserve excluded ranges and prove they are unreachable for the selected release. Stop if the workflow would require circumventing a protection mechanism.
* Compare Capstone and Ghidra listings, check decoded instruction counts, verify module coverage explicitly and reproduce digests from a fresh workspace before pinning. Both exporters use `tools/inputs/sidecar.py`, so agreement cannot detect all missing function boundaries. Require a strict translated load with no unresolved reachable imports, missing dispatch targets or unexplained traps. Use `RECOMP_IMPORT_STATS=1` and inspect reached implementations. Strict mode can warn at bind time and stop only on an actual call (`kit/runtime/loader.cpp:1178–1208`).
* **Re-estimate** if the measured graph changes substantially, required images lack a valid relocation plan, new instruction families appear or callbacks cannot be accounted for. A compile alone cannot clear this gate.

### 2. Runtime and edition-specific behavior

| Risk | Proposed discriminating test |
|---|---|
| A valid but unrelated address receives a base hook | Exclude address-dependent hooks initially. Gate by exact binary identities and verify caller, signature and object layout before enabling. Review `app/ee_input.cpp:41–48`, `ee_sort.cpp:70–73,309–340`, `ee_sched.cpp:27–45,80–99` and `ee_main.cpp:494–537`. The sort fix can change simulation. Reproduce the stacked-unit case and compare ordering before porting it. The engine assertion hook uses a named export (`ee_assertions.cpp:100–124`), still requiring ABI validation. |
| Wrong resource tree silently works in a development checkout | Test on a clean home without developer fallbacks. `kit/runtime/loader.cpp:400–428` can fall back to configured DLL paths. `kit/runtime/kernel32.cpp:332–382` normalizes to one guest root. `kit/mods/overlay.cpp:138–145,313–341` resolves profile, mods and game data in order. If sibling assets are proven necessary, add an explicit read-only mapping for verified inputs with observed precedence. Keep mutations within the selected profile. |
| First menu hides unsupported effects, media or input | Run intro with movies enabled, options, mouse and hotkeys, audio transitions and a full skirmish in both headless reference and visible Metal paths where applicable. Verify a transition into Space Age and a map starting there, expansion-only construction and movement, AI behavior, effects, UI selection and a completed match. Compare Windows reference frames and supported Direct3D states. A new renderer has no demonstrated need yet. |
| Invalid simulation comparison | Re-identify random map seed, physics tick, command tick, RNG, world checksum, unit list and object offsets independently for both platforms. `mods/simparity/simparity.c:94–109` and `windows/frida/netcode_hooks.js:30–32` are base-specific. Preserve the mod hash checks in `kit/mods/loader.cpp:648–650`. Test changed x87 precision, rounding paths and any new floating-point instructions against Windows. Reject empty or truncated traces. |
| Saves appear valid but diverge later | Discover actual save paths, suffixes and headers before using `tools/simparity/savefile.py:2–28`. Try identical save names in both editions, interrupted import, autosave rotation and a full process restart. Compare the resumed simulation after aligned commands, including AI and another autosave. Require isolation even if the formats look identical. Do not promise cross-edition loading. |

### 3. Multiplayer and release decision

Target identical, verified AoC builds and data on two Apple Silicon Macs. Establish the base two-Mac control first. Verify lobby discovery, version and data checks, key presence, game start, commands, save events, long matches and clean exits in both host directions. Confirm expansion ports, traffic types and checksum cadence empirically. Base references are UDP 8585 and 33334, TCP 33336 and 33335 (`tools/lan/eelan.py:15–38`, `tools/game_ports.py:1–15`). Separate profiles do not isolate network ports.

The base capture decoder sees client checksum responses. A two-player trace with only one client's values cannot establish host agreement. Collect both local streams with validated, observational probes. Match on the same simulation tick, verify coverage and report first divergence separately from dropped packets or decoder gaps. Do a final run with test-only interventions disabled. Treat mixed-edition discovery or mismatched data as negative tests. Never suppress the game's own compatibility checks.

Only after physical LAN passes, repeat over an authorized ZeroTier network on separate physical networks. Verify which interface actually carried discovery and gameplay, test reconnecting to the lobby after a failed attempt and record loss, latency, jitter and sync results. If discovery fails, isolate adapter selection and broadcast reachability before changing the protocol. A successful ping cannot clear this gate.

**Release threshold.** Keep AoC experimental until the full base suite still passes, two independent private builds agree with the expansion reference, no cross-profile writes occur, the package scan passes and both network paths have recorded results. If Windows reference access is unavailable, local repeatability and Mac-to-Mac agreement remain useful evidence. Report Windows fidelity as unresolved.

## Owner inputs and licensing limits

No private game files were available for a verified comparison. The [handoff](OPEN_QUESTIONS.md) describes the search limits and minimal input. The hash census above applies only to project metadata. No AoC executable version, DLL reuse percentage, data footprint, registry value, compatibility mode or protocol version was measured.

A useful first graphics test comes from [GOG's product page](https://www.gog.com/en/game/empire_earth_gold_edition). It mentions black blocks on the AoC menu and suggests the hardware T&L display option. Test both available renderers on an identical Windows fixture and on Metal, including the first menu after a cold start. Preserve both captures and the selected plugin identity. This is a known symptom to investigate, not a verified defect in the port.

* The [project license](../../LICENSE), [kit license](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/LICENSE) and [kit notice](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/NOTICE) cover the project's own work and require preserving notices. They grant no rights to the game. Keep each player's imported files and translated results local. Treat extracted facts as reviewable candidates, never assume everything produced by a tool is publishable.
* Read the [GOG agreement](https://support.gog.com/hc/en-us/articles/212632089-GOG-User-Agreement), [GOG's published terms, sections 8–9](https://items.gog.com/preview/GOG_User_Agreement_EN_updated.pdf#page=6), and the license actually supplied with the relevant purchase. GOG's published text restricts translation, disassembly, reverse engineering and redistribution, subject to permission and applicable exceptions. It also addresses interference with network software. Review the specific proposed analysis, observation tools and networking in the applicable jurisdiction. Ownership or a DRM-free download alone cannot resolve that question. No game-specific license determination or legal clearance was made.
* Keep independent provenance for every contribution, including community symbol leads. [Community research](../research/community-re.md) lists sources with mixed or missing licenses. Avoid copying code or tables from them. Preserve all dependency notices and the [project's release process](../reference/packaging.md), including replaceable dynamic FFmpeg libraries and corresponding source. Audit actual release contents against both editions before distribution. Retain no keys or personal data in package tests.
