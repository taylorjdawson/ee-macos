# Architecture of the base port and the boundaries an expansion crosses

**Scope.** Source inspection at ee-macos `136d78fdf6608c869f0621942c7dfeba144a74e4` and [recomp-kit at its recorded submodule revision](https://github.com/maxgraf96/recomp-kit/tree/052ca9fe059f7f8b93b7a52df6e5d800a09045c3). Counts below come from tracked metadata. Execution results belong to [Automated testing](AUTOMATED_TESTING.md) and [Performance baseline](PERFORMANCE_BASELINE.md). All expansion changes below are proposals.

**The main constraint is compile-time identity.** The same kit can build many games. An individual host embeds one game's image layout, expected hashes, auxiliary modules and settings. A different EXE path and a second set of bundles alone would leave the original loader and hooks in place. Begin with two isolated builds of the same host sources. Keep the existing base defaults and introduce a launcher choice only after both can run independently.

## One game, three ways to run it

```mermaid
flowchart TD
  user["User's GOG files"] --> folder["Installed base game"]
  user --> import["Player import and verification"]
  folder --> setup["Developer link and module hashes"]
  setup --> export["Local PE decoding and listing export"]
  import --> game["Private Game directory + registry"]
  game --> export
  db["Tracked function metadata + TOML + input digests"] --> export
  export --> trans["Kit translation per module to local C"]
  trans --> link["CMake / Ninja linked translation"]
  trans --> bundle["Freestanding clang and ld64.lld"]
  link --> app["Developer SDL app"]
  link --> boot["ee_boot software renderer"]
  bundle --> cache["Private Build cache and build.json"]
  source["Handwritten runtime + edition configuration"] --> link
  source --> player["Untranslated player host"]
  player --> pack["Package with launcher, metadata and tools"]
  pack --> import
  pack --> launch["Launcher executes player host"]
  cache --> launch
  app --> run["Loader, dispatch and guest simulation"]
  boot --> run
  launch --> run
  folder -. "Original PE images and resources" .-> run
  game -. "Imported PE images and resources" .-> run
```

| Path | What is built | What it can establish |
|---|---|---|
| `tools/run.py` → `recomp_app` | `build/EmpireEarth.app`, translated code linked in | Developer window, input, Metal and sound behavior. Private artifact. |
| `tools/test.py --boot` → `ee_boot` | Linked guest plus EE-specific headless entry point | Strict import diagnostics, milestones, software rendering, scripts and checksum hooks. Cannot validate the live Metal path. |
| `tools/package_app.py` → `recomp_player` + launcher | Clean player host built separately, local bundles built later from the player's files | Import, resume, cache, dynamic dispatch, distribution checks and actual packaged UX. Building the host alone exercises no gameplay. |

[app/CMakeLists.txt](../../app/CMakeLists.txt#L18) attaches the five EE support sources to all three targets. The headless target additionally requires Apple, generated code and specifically `recomp_gen_h_milesmix`. Changing a module key can therefore remove a test target even when all the translation inputs exist. [mods/CMakeLists.txt](../../mods/CMakeLists.txt) wires the app, harnesses and probes into the kit.

## What the build knows

[game.toml](../../game.toml#L18) defines the XP-compatible guest, executable, entry, module map, hashes, settings, media, input and network defaults. [globals.toml](../../globals.toml#L10) identifies curated guest addresses for the map harness. Several inherited simulation and camera hooks are deliberately assigned unmapped sentinels. They cannot be used as EE state telemetry. [kit/CMakeLists.txt](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/CMakeLists.txt#L77) runs [gen_game_config.py](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/tools/gen_game_config.py#L16) at configure time, producing a C header, CMake variables and guest compilation constants. The loader consumes the compiled module specifications. Each edition needs a separate generated tree and CMake cache.

### Dependency graph from the base metadata

Solid arrows show static imports, dotted arrows show runtime selection or access. Counts on edges are static import entries from [db/win32-imports.json](../../db/win32-imports.json). The arrows do not assert that both display plugins render simultaneously.

```mermaid
flowchart LR
  EXE["Empire Earth.exe"] -->|1293| E["Low-Level Engine.dll"]
  EXE -->|68| C["sxlrt233.dll"]
  E -->|8| C
  E -. "Plugin discovery" .-> P["Default, both DX7 displays, TCP Protocol, Miles mixer"]
  P -->|319| E
  P -->|35| C
  E -. "Resources" .-> L["Language.dll"]
  EXE --> W["External imports via kit shims"]
  E --> W
  P --> W
  W --> H["Win32, DirectX, media, sockets"]
```

All eight DLLs prefer the same base. [Configured load addresses](../../game.toml#L48) separate them. Each database describes preferred addresses, while runtime hook addresses refer to loaded images.

| Module | Loaded base | Database entries | Entries selected by exporter |
|---|---:|---:|---:|
| Empire Earth.exe | `00400000` | 37,459 | 36,887 |
| Low-Level Engine.dll | `10000000` | 5,218 | 5,218 |
| sxlrt233.dll | `10200000` | 3,350 | 3,350 |
| Default.dll | `10300000` | 834 | 834 |
| Language.dll | `10400000` | 0 | 0 |
| DX7HRDisplay.dll | `10500000` | 673 | 673 |
| DX7HRTnLDisplay.dll | `10600000` | 715 | 715 |
| TCP Protocol.dll | `10700000` | 180 | 180 |
| Miles Sound System Mixer.dll | `10800000` | 123 | 123 |
| **Total** | | **48,552** | **47,980** |

The selected records describe 1,931,496 instructions. These are entries including thunks and exception handlers. The translator can discover additional entry points. The EXE alone accounts for about 77% of selected entries. Matching several small plugins would still leave most of the catalog to check. The 519 external import names across 18 libraries include 167 from MSVCRT. Import inventory alone cannot establish runtime coverage of dynamically obtained functions, COM methods or unusual argument combinations.

Reproduce the census from the checkout root without game files.

```sh
.venv/bin/python - <<'PY'
from pathlib import Path
import json
for path in sorted(Path("db/functions").glob("*.json")):
    rows = json.loads(path.read_text())["functions"]
    keep = [r for r in rows if r["tag"] != "drm"]
    print(path.name, len(rows), len(keep), sum(r.get("insns", 0) for r in keep))
imports = json.loads(Path("db/win32-imports.json").read_text())
print(imports["internal_imports"], imports["totals"])
print(len(json.loads(Path("db/gog-files.json").read_text())["files"]))
PY
```

### Developer path

1. [tools/kitpath.py](../../tools/kitpath.py) selects the pinned submodule or an explicit kit checkout and forwards the game directory. [tools/setup.py](../../tools/setup.py#L68) invokes the kit linker, which verifies the EXE and creates the ignored `original/gog/Empire Earth` link. The wrapper checks every configured module. This path assumes an installed game folder. The full resource-manifest check belongs to the player importer.
2. [tools/inputs/export.py](../../tools/inputs/export.py#L57) checks each binary against its database, maps it with pefile at the preferred base, renders Capstone listings and checks instruction counts. [sidecar.py](../../tools/inputs/sidecar.py#L43) supplies code and excluded ranges, alternate entries, embedded data and jump tables. TSV, listings and `funcdb.json` go into ignored `analysis/kit/`. The combined digest is pinned in [db/inputs.json](../../db/inputs.json).
3. Regenerating metadata is a separate engineering activity. [tools/ghidra/regen.py](../../tools/ghidra/regen.py#L45) iterates analysis, fact export and additional seeds before database generation. [common.py](../../tools/ghidra/common.py#L9) repeats base-specific names, hashes, paths and preferred bases. [setup_program.py](../../tools/ghidra/setup_program.py) and [tagging.py](../../tools/ghidra/tagging.py) need review per changed image. Never regenerate an experiment into the base database. Regular builds of the supported release use checked-in metadata.
4. [tools/run.py](../../tools/run.py#L50) uses modification times for stale exports and generated tables, seeds a missing registry, then builds and optionally opens the app. This heuristic does not fingerprint every TOML or runtime header change. Use fresh per-edition outputs, re-export changed inputs and regenerate explicitly after translator changes.
5. [Kit build driver](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/tools/build.py#L314) stages generated files. [translate.py](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/tools/recomp/translate.py#L1631) reads the authoritative database, rebases listings and operands with PE relocations, follows control flow, handles exception entries and computes flag liveness. Inspect [translation reports](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/tools/recomp/translate.py#L6958) for new targets and gaps. [Translate.cmake](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/cmake/Translate.cmake#L44) compiles generated chunks and tables with floating-point contraction off. Keep the generated C and linked artifacts private.

[Python pins](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/requirements-dev.txt) include pytest, CMake and Ninja. [Decoder requirements](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/tools/requirements.txt) include Capstone 5.0.9 and pefile 2024.8.26. The root wrappers use `tomllib`, so use the project's Python 3.12 environment. [CMake dependencies](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/cmake/Dependencies.cmake#L25) fetch SDL 3.4.16 and glslang 16.6.0 on desktop macOS, including code for other graphics paths. Video defaults on and brings in [hash-pinned FFmpeg 7.1.1](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/cmake/Dependencies.cmake#L225). A recursive clone alone does not cache those downloads. LLVM clang and ld64.lld serve the freestanding path. Hosted development uses Apple's SDK and Command Line Tools.

### Player path

1. The Objective-C [launcher](../../app/launcher/launcher.m#L1596) runs isolated Python. [firstrun.py](../../tools/firstrun/firstrun.py#L115) distinguishes `needs-import`, `needs-build`, `build-resumable` and `ready`. [sources.py](../../tools/firstrun/sources.py#L108) recognizes installed folders, wrappers and installers, warns about a sibling expansion and identifies AoC-only selections for rejection. [inno.py](../../tools/firstrun/inno.py#L88) limits extraction. Recognizing the sibling does not import its resources.
2. [verify.py](../../tools/firstrun/verify.py#L27) and [importer.py](../../tools/firstrun/importer.py#L145) enforce SHA-256 for the nine module identities, then presence, sizes and MD5 for the 294-entry base manifest with optional-file exceptions. MD5 checks consistency here. The README's blanket SHA-256 description overstates what runs. A folder-only modified-data option does not relax the module gates. Keep it off for multiplayer.
3. The importer stages and recovers partial copies, carries over eligible user files without overwriting existing ones and derives registry values from the user's installation. [gogdb.py](../../tools/firstrun/gogdb.py#L74) filters for the base product. Missing key material can produce a warning even when import succeeds. [Home](../../tools/firstrun/paths.py#L39) places Game, Build, registry and profile under one root. Import publishes by rename. Profile copies and registry seeding occur before that rename, so rollback of Game alone would not roll back every write.
4. [pipeline.py](../../tools/firstrun/pipeline.py#L148) hashes module pins, configuration, input digests, selected translation code, headers, build flags and tool versions. It [mirrors the base checkout layout](../../tools/firstrun/pipeline.py#L347), resumes work per module and invokes [bundle.py](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/tools/recomp/bundle.py#L93) to compile freestanding arm64 objects and check undefined symbols. [Publication](../../tools/firstrun/pipeline.py#L528) records bundle hashes and load order, updates `Build/current.json` and cleans other keyed directories. Sharing one Build directory could evict another edition even with distinct keys.
5. [host_environment](../../app/launcher/launcher.m#L726) checks file existence and supplies code directory, symbols, EXE, profile and registry paths. [exec_host](../../app/launcher/launcher.m#L847) executes the native host. [code_dir.cpp](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/code_dir.cpp#L38) reads the ordered list, validates filenames, loads bundles and checks registration. The status and load checks examined here do not rehash each cached bundle against its publication record. Include a corruption-and-rebuild test.
6. [stage_toolchain.py](../../tools/stage_toolchain.py) and [package_app.py](../../tools/package_app.py#L109) stage tools, selected source, manifests, notices and a clean host. [check_app.py](../../tools/check_app.py) runs [before archives](../../tools/package_app.py#L375). Extend packaging checks for both edition trees and continue excluding generated code, local data and private diagnostics.

## From process entry to a running match

```mermaid
flowchart TD
  S["SDL main or ee_boot"] --> B["boot_load"]
  B --> M["Map EXE and DLLs, relocate, bind IAT"]
  M --> R["Bind translated modules, initialize DX and hooks"]
  R --> D["boot_run → attach DLLs → TLS → CRT"]
  D --> G["Guest main, render, simulation and network threads"]
  G <-->|"Guest calls and callbacks"| W["Win32 and COM dispatch"]
  W --> F["Files, resources, registry"]
  W --> N["Winsock → OS sockets"]
  W --> A["Miles and DirectMusic → SDL audio"]
  W --> V["DDraw7 and D3D7 → Metal or software"]
  I["SDL events or scripts"] --> W
  V --> P["Presentation and GDI composition"]
  G --> T["Checksums, scripted milestones, reports"]
```

**Loading and dispatch.** [SDL entry](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/sdl/main.cpp#L2409) and [headless entry](../../app/ee_main.cpp#L682) converge at [boot_load](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/boot.cpp#L532). [loader.cpp](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/loader.cpp#L945) validates the main PE including its digest, maps sections, initializes Win32, maps the configured auxiliary images, applies relocations and binds imports after all exports are available. The entry RVA comes from the PE. A mismatch with the configured expected entry produces a warning. Static imports bind to guest exports or shim trampolines. A linked host uses generated dispatch tables. A player host registers separately loaded code through the module registry. Host code loading precedes DX shim registration, mod discovery and game load steps. [run_entry](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/loader.cpp#L1269) acquires static dependencies, runs initializers and thread-local storage callbacks, then transfers to the EXE startup. [Module acquisition](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/loader.cpp#L737) also supports later guest LoadLibrary calls.

**Windows compatibility.** Win32 calls enter [imports_dispatch](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/imports.cpp#L423). It takes scheduler checkpoints, captures arguments for observers, calls a shim and restores the guest return address and stack according to calling convention. An unknown stdcall count can stop strict execution. A known-arity call with no implementation can still log and return zero. Check the called-import report as well as process status. The kit implements CRT families, [MSVC exceptions](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/msvc_eh.cpp), [structured exceptions](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/seh.cpp), USER32 messaging, GDI text and surfaces, registry services and COM objects. A [limited interpreter](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/interp.h#L1) exists for small dynamic integer routines. It offers no general fallback for an unclassified expansion executable.

**Memory and time.** Guest pointers remain 32-bit offsets into a host arena. [memory.cpp](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/memory.cpp#L561) attempts a guarded 4 GiB virtual reservation with a configured 640 MiB usable region for EE and can grow the guest heap around reserved ranges. This is distinct from resident memory. [x86.h](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/x86.h#L50) reserves stack, thread environment and shim ranges. Recheck PE sizes, relocated extents, those reservations, heap headroom and any formerly unused sentinel addresses before increasing the arena.

Each guest thread has register state and a stack, but one holds the right to execute guest code at any given moment. Waiting, sleeping, imports and generated safe points let the [scheduler](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/kernel32.cpp#L3324) transfer that right. Blocking a host thread holding it can stall the simulation. [Boot callbacks](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/boot.h#L57) pump the event loop from guest timing and waiting paths. [boot_run](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/boot.cpp#L606) adds fault reporting and optional watchdogs. Shutdown requests mod teardown, retires the main guest thread and allows workers bounded time to unwind.

**FPU behavior.** Generated code carries flags and x87 state. The common 53-bit, round-to-nearest case uses a double fast path. [x87.c](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/x87.c#L1) handles harder cases via extended values and SoftFloat. Some status flags are partial, and [ADR-002](../decisions/002-exact-x87.md) describes transcendental limitations. Inspect the expansion's actual control words and exercised math paths. A successful base replay gives no guarantee for new simulation paths.

**Observable startup.** [Headless milestones](../../app/ee_main.cpp#L102) identify module load, CRT, registry, plugin scan, window, threads, DirectDraw creation, movies and menu activity. The final menu heuristic uses frames and message pumping. [Upstream's base trace](../reference/boot.md#L62) describes string resources from Language.dll, directory scanning, plugin negotiation and display mode selection. Verify the screen and issue an input before declaring a menu usable. Entering a skirmish adds map generation, server binding, world loading and ongoing simulation. Revalidate each milestone predicate against AoC.

## Subsystems and reuse limits

### Storage, resources and saves

The translated engine retains game-specific resource lookup, archive interpretation and save serialization. The kit supplies [PE resources](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/resources.cpp), Win32 path normalization, directory listing, file operations and mapping. [MapViewOfFile](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/kernel32.cpp#L1322) allocates a guest span, tries an aligned file mapping, then falls back to reading. A writable mapped view is not persisted to the file by this implementation. Trace a new save path before assuming its writes survive restart.

The normal [overlay](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/mods/overlay.cpp#L138) resolves reads from profile, reverse mod order, then original game. It copies up for mutation. The [EE constructor](../../app/ee_standins.cpp#L32) sets profile and registry defaults before main. Set both `RECOMP_PROFILE_DIR` and `RECOMP_REGISTRY` explicitly for isolated runs, or a separate `EE_HOME` for each packaged run. Keep saves, scenarios, users, logs, registry and mutable settings separate by edition. A profile can shadow game files even when the import manifest is pristine.

**Inferred risk.** [boot_load](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/boot.cpp#L577) can skip mod loading when `RECOMP_NO_MODS` is set. [mods_load_all](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/mods/loader.cpp#L579) normally installs [the file resolver](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/mods/overlay.cpp#L207). [Without it](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/kernel32.cpp#L431), mutations may resolve to the game directory. Leave the variable unset, use a private working copy and verify original-file hashes before and after a save. Confirm this edge on a disposable fixture before relying on a disabled-mod run for isolation.

### Graphics, input and audio

* **Rendering.** The translated display plugins call [DirectDraw 7](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/dx/ddraw7.cpp#L1569) and [D3D7](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/dx/d3d7.cpp). Flip rotates surface contents and CPU/GPU validity while preserving guest interface identities. Frame-limit waits yield to other guest threads. [d3d7_render.cpp](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/d3d7_render.cpp#L789) encodes fixed-function transform, lighting, fog, alpha, texture stage and depth state via the GPU interface and [Metal shaders](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/gpu/metal/shaders_msl.h). [Presentation](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/present.cpp#L262) copies the texture into a retained frame, seals it and composes the GDI overlay. Respect that lifetime across threads. A graphics hook must not hand the presenter mutable guest buffers. Exercise surface locking, mixed GDI/game windows, fog and new effects on both [software reference](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/dx/d3d7_soft.cpp) and Metal.
* **Input.** [SDL events](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/sdl/main.cpp#L1229) feed window messages and device state. [DirectInput polling](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/dx/dinput.cpp#L221) handles buffered input and activation. The base profile uses relative mouse motion and a game-drawn cursor. [ee_input.cpp](../../app/ee_input.cpp#L115) scales keyboard camera increments at specific call sites. A changed UI loop, zoom function or object layout requires new evidence. The headless script sink tests internal actions. It bypasses real focus, pointer capture and event delivery from macOS.
* **Sound and movies.** The guest mixer plugin uses [Miles shims](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/dx/mss32.cpp#L1) for PCM and streamed MP3 with no 3D providers. [DirectMusic](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/dx/dmusic.cpp#L1) implements a COM surface over GothicKit/dmusic and a synthesizer. Notifications, secondary segments and some timing behavior are incomplete. The mixer feeds [SDL audio](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/audio/sdl_sink.cpp#L20) on the selected hardware backend. [Bink](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/dx/bink.cpp#L1) uses FFmpeg when compiled in. With video disabled, a completed placeholder can conceal a missing movie. Exercise real tracks, transitions, effects and video with audio enabled.

### Simulation and networking

The guest owns the simulation, AI, commands, world checksums and game protocol. A communications tick (CT) carries orders and the physics ticks (PTs) to execute. A rendered frame is a third clock. [simparity.c](../../mods/simparity/simparity.c#L1) observes world checksums, RNG, units and optional player and call state. Seed forcing, disabling reports or timers and forced lockstep change the test conditions. Record every such intervention and also test an unmodified session. The [scheduler reporter](../../app/ee_sched.cpp#L80) and [seed hook](../../app/ee_main.cpp#L497) read hardcoded base addresses.

[Winsock](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/winsock.cpp#L1) translates guest socket handles to nonblocking host descriptors. Blocking semantics yield through guest events. [Adapter enumeration](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/net_adapters.cpp#L101) orders LAN ahead of overlay and tunnel interfaces, bounds the guest-visible list and accepts `RECOMP_NET_ADAPTERS` for controlled testing. [Broadcast handling](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/winsock.cpp#L1598) fans out limited broadcasts and handles directed broadcasts separately. Inspect the selected adapter and advertised IP on both peers. Interface recognition alone proves neither discovery nor connectivity.

The [upstream base sessions](../reference/lansession.md) describe discovery on UDP 8585, a room on TCP 33336, version and data checks, then game traffic on UDP 33334 and TCP 33335. The [launcher's port check](../../app/launcher/launcher.m#L754) covers the latter three fixed ports. Its test override changes that check only. [game_ports.py](../../tools/game_ports.py#L25) serializes cooperating local tests. Independent profiles do not isolate sockets. Use two Macs for the target topology, first on physical LAN and then on separate networks over ZeroTier. Treat AoC's discovery, ports, version and checksum semantics as unknown until captured.

## Regression gates and architectural debt

| Finding | What to do before relying on it |
|---|---|
| **Linked and packaged hooks may differ.** [Freestanding table emission](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/tools/recomp/translate.py#L6710) registers the main image as a module. The strong [index lookup](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/tools/recomp/translate.py#L6786) is in the other branch. The [weak host fallback](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/dispatch.cpp#L37) returns −1. [Sort installation](../../app/ee_sort.cpp#L309) and [mod hooks](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/mods/hooks.cpp#L738) require this lookup. | **Static inference.** Compare positive sort and keyboard hook messages in both hosts. Require the sort self-test to run and check results. [The isolated replay test](../../tests/test_sort.py) cannot show a hook actually fired. Review module-aware lookup and dispatch if the packaged run reports missing symbols. |
| Addresses also live in [assertion diagnostics](../../app/ee_assertions.cpp#L107), sort, input, scheduler, probes, test defaults and Windows scripts. A matching number can identify a different function. | Gate hooks by validated module identity, signature and structure layout. Register none for an unverified edition. Preserve base behavior and test the absence of accidental hooks. |
| [tools/test.py](../../tools/test.py#L39) routes distinct tests. The default collects top-level Python suites and portable kit checks. Windows traces live outside Git. | Explicitly request M1 map and exception harnesses, boot, menus, lobby, windowed frames and simulation parity. Record absent Windows references separately. Derive frame limits from configuration. The test wrapper's historical 60 fps text differs from the current 120 fps setting. |
| [compare.py](../../tools/simparity/compare.py#L251) compares the intersection of PTs and can omit the secondary checksum when flags differ. [mac_session.py](../../tools/lan/mac_session.py#L355) can return zero when no peers share checksums. The host's own checksum need not be on the wire. | Require matching seeds, flags, expected tick coverage and endpoints, actual completion, both peer traces and no out-of-sync events. Check autosaves and subsequent AI behavior. Short common prefixes cannot certify parity. |
| [Frame logs](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/host/d3d7_render.cpp#L245) record game presents. [Guest profiling](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/profile.cpp#L40) samples wall time including waits. | Keep submission intervals, actual display cadence, GPU duration and CPU cost separate. Use a clean windowed run for performance and instrumented reruns for diagnosis. |

The smallest reusable seam is an edition-specific game directory, configuration, metadata and output root passed to the existing kit. Keep the loader, translator, schedulers and host APIs shared. Change those only for a specific measured incompatibility with a small reproducible test. See [Feasibility](AOC_FEASIBILITY.md) and [Implementation plan](IMPLEMENTATION_PLAN.md).
