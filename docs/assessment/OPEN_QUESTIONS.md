# Resume here

**Checkpoint · 2026-12-15.** Assessment branch `assessment/art-of-conquest` in [the fork](https://github.com/taylorjdawson/ee-macos). Base [136d78fdf6608c869f0621942c7dfeba144a74e4](https://github.com/maxgraf96/ee-macos/commit/136d78fdf6608c869f0621942c7dfeba144a74e4), kit [052ca9fe059f7f8b93b7a52df6e5d800a09045c3](https://github.com/maxgraf96/recomp-kit/tree/052ca9fe059f7f8b93b7a52df6e5d800a09045c3). No game integration or Rust changes. M0 is partial. Read [the measurement record](PERFORMANCE_BASELINE.md) before repeating any work.

## Parallel investigation checkpoint

Read [the executable report](EXE_STATIC_REVIEW.md) and [Rust audit](RUST_MODERNIZATION.md#independent-rust-rts-audit) first. Base source and kit pins remain unchanged. Both reviews were static. An independent floating-point calculation reproduced the Rust timing sensitivity. No owner media, launch, game performance or peer trial was added. The Rust checkout is pinned in the report and has no local changes. Cargo and rustc were absent.

The next decision is whether an owner-supplied AoC EXE matches the sample. Repeat [the aggregate checks](EXE_STATIC_REVIEW.md#reproduce-the-aggregate-measurements), keep the JSON private and investigate the six direct-call discrepancies on a confirmed revision. Treat the 52 changed virtual table lengths, apparent base registry reads and map context growth as focused leads. Only 14 of 48 sampled community hints matched uniquely at the proposed address. Do not reuse base hooks or preload the third-party sample.

## Static DLL follow-up

Seven independent DLL reviews and a common [repeatable census](AOC_FEASIBILITY.md#reproduce-the-static-census) used a third-party sample as data only. No payload was run. Base pins matched. Expansion authenticity and rights remain unverified. Do not use that sample for launch, source generation, trusted pins or distribution. The [revised effort model](IMPLEMENTATION_PLAN.md#what-changed-after-the-dll-review) includes the six changed code DLLs, a larger language image and fresh map fixtures. M0 and the game performance baseline are unchanged.

On an owner copy, repeat the census, compare digests, check the four missing base-engine symbols, review `strspn` coverage, then verify the candidate EXE boundaries and map context independently. If a digest differs, revisit the affected findings. The census cannot validate call targets, gameplay or networking.

## One missing input for the next local session

Provide only a **local path** to the owner's English Windows [Empire Earth Gold Edition](https://www.gog.com/en/game/empire_earth_gold_edition) offline backup installer, with any numbered `.bin` files beside it. Check the [GOG account library](https://www.gog.com/account) before considering another purchase. In the game entry choose **Download offline backup game installers → Windows → English**. Upstream tested `setup_empire_earth_gold_2.0.0.2974_gog_v3_(78415).exe`. A different filename merits checking the actual contents. See [install guide](../INSTALL.md) and [current README](../../README.md). No need to run the Windows executable. The old CD and Steam builds are outside this port's supported hash set.

An alternative is the full installed Gold directory from a private Windows, Wine or CrossOver installation, with `Empire Earth/Empire Earth.exe`, `Empire Earth - The Art of Conquest/EE-AOC.exe`, all data and sibling GOG metadata. A base directory alone can unblock part of M0. Preserve `goggame-1207658777.script` privately for registry setup. Never paste the script, license key, installer, binaries or GOG credentials into a message.

No owner installation was identified. Spotlight and checks of normal app, home and wrapper locations found no match. A wider search and a Downloads listing stalled and were stopped. This was not an exhaustive filesystem inventory. The standard app support directory was absent initially and empty at recheck. Local tests can create that directory. No profile or save was imported. The release app under `build/assessment/release/` contains the runtime, launcher and build tools. It provides no game files.

## Existing Mac and clean setup

GitHub CLI authenticated via the keyring as `taylorjdawson`. The CLI's Git preference was SSH. This checkout explicitly uses HTTPS. The original GitHub project is a read-only source for this work. No GitHub token or global configuration change is required by the instructions below. The location is outside a default Codex conversation directory, so some sessions will need filesystem and network access for the checkout.

```sh
cd "$HOME/code/src/github.com/taylorjdawson/ee-macos"
git status --short --branch
git remote -v
git rev-parse upstream/main
git submodule status --recursive
git merge-base --is-ancestor 136d78fdf6608c869f0621942c7dfeba144a74e4 HEAD
source .venv/bin/activate
```

On a **fresh** Mac with Apple Silicon, Git, Command Line Tools, Python 3 and GitHub CLI, reproduce the starting revision independently. Use this only for a new checkout. To resume the documents themselves, switch to `assessment/art-of-conquest` from the fork when available and verify the recorded ancestor.

```sh
mkdir -p "$HOME/code/src/github.com/taylorjdawson"
cd "$HOME/code/src/github.com/taylorjdawson"
git clone --recurse-submodules https://github.com/taylorjdawson/ee-macos.git
cd ee-macos
git remote add upstream https://github.com/maxgraf96/ee-macos.git
git fetch upstream main
git switch --detach 136d78fdf6608c869f0621942c7dfeba144a74e4
git submodule update --init --recursive
mkdir -p build/assessment
python3 -m pip install --target build/assessment/bootstrap uv==0.13.15
uv="$PWD/build/assessment/bootstrap/bin/uv"
"$uv" venv --python 3.12.16 .venv
"$uv" pip install --python .venv/bin/python -r kit/requirements-dev.txt
source .venv/bin/activate
```

The existing checkout already has this venv and a uv-managed Python. uv may cache Python under the user's data directory. No Homebrew or full Xcode install was performed. For a fresh checkout the following optional block reproduces the upstream release tools without installing a system compiler. Verify the digest before unpacking. Reuse the existing verified copy on this Mac.

```sh
rel="$PWD/build/assessment/release"
mkdir -p "$rel"
(
  set -eu
  cd "$rel"
  gh release download v0.8.2 -R maxgraf96/ee-macos --pattern 'EmpireEarth-0.8.2.zip'
  echo '66d45b590a4fea649342a6cec5743eb52f83eed92a57a13ed3367a4b361c658f  EmpireEarth-0.8.2.zip' | shasum -a 256 -c -
  ditto -x -k EmpireEarth-0.8.2.zip .
  codesign --verify --deep --strict EmpireEarth.app
)
```

Reestablish the following session variables on this Mac. These apply to freestanding bundles and the importer. Avoid putting the stripped compiler first on PATH for normal native development.

```sh
app="$PWD/build/assessment/release/EmpireEarth.app"
r="$app/Contents/Resources"
export RECOMP_FREESTANDING_CC="$r/toolchain/llvm/bin/clang"
export RECOMP_LD64_LLD="$r/toolchain/llvm/bin/ld64.lld"
export EE_INNOEXTRACT="$r/ee/bin/innoextract"
"$RECOMP_FREESTANDING_CC" --version
"$RECOMP_LD64_LLD" --version
"$EE_INNOEXTRACT" --version
.venv/bin/python tools/check_app.py "$app"
command -v timeout || echo "Simulation and perf wrappers need a timeout executable"
```

The toolchain is usable for the tested synthetic cases. The release ZIP is not the complete toolchain staging cache or a source package build. Ghidra is unnecessary for normal base exports. For new module work follow [the game database guide](../reference/function-db.md) and its version pins. Before `--simparity` and `tools/perf/run.py` provide a tested GNU-compatible `timeout` on PATH or implement subprocess-group timeouts with fixture tests. No such command was found locally. Full Xcode is a later requirement for the proposed Instruments workflow.

## Next session sequence

1. Record the installer SHA-256 privately. Check `"$EE_INNOEXTRACT" --gog-game-id "$GOLD_INSTALLER"` and `"$EE_INNOEXTRACT" --list "$GOLD_INSTALLER"`. Use a fresh private directory outside tracked paths for the full tree. When the input is a verified English GOG offline installer, use `umask 077`, `mkdir -p original`, `scratch=$(mktemp -d "$PWD/original/gold.XXXXXXXX")` and `"$EE_INNOEXTRACT" --extract --output-dir "$scratch" "$GOLD_INSTALLER"`. Locate both EXEs and their metadata before setting `GOLD`. The app's own import intentionally leaves AoC behind.
2. Run the [read-only comparisons](AOC_FEASIBILITY.md), then the [developer setup and launch sequence](AUTOMATED_TESTING.md). Keep the source tree unchanged. Stop at unrecognized hashes or missing data. With an authorized game copy available, collect the first genuine game baseline, including headless and windowed menu screenshots. Use the packaged path separately.
3. Prioritize a base local match on two Macs. Both users need legitimate access, matching versions and assets, Local Network permission and a free session. Confirm ZeroTier access and authorization on each endpoint before the remote trial. No other Mac, Windows reference host or virtual network was provisioned in this assessment.
4. Update the measurement log with the exact tested SHAs and per-trial manifest, unresolved items below and first failing stage. Keep raw evidence private. Obtain approval before implementation beyond this assessment or opening any upstream PR.

## Decision register

| Priority | Open question | Evidence that resolves it |
|---|---|---|
| P0 | Which Gold revision and which rights apply? | Local installer and product hashes, language, publisher terms and scope of allowed analysis and sharing. |
| P0 | Does the owner copy also share only one DLL, and which assets are required across roots? | Full relative file and PE diff, load events, dynamic imports, registry names, sibling path access and Windows reference captures. |
| P0 | Can the base build and player host both activate their fixes? | Positive key and sort hook logs and `RECOMP_EE_SORT_SELFTEST=1` in a disposable local match on each path. Confirm no source writes. |
| P1 | How can correctness be established without a Windows reference? | Obtain authorized stock reference runs. Until then, distinguish Mac repeatability and paired agreement from fidelity. |
| P1 | Will two Macs see each other over both networks? | Physical LAN control and an authorized virtual LAN trial with independent local traces, verified routes, checksum coverage and roles reversed. |
| P1 | Can save data, registry and cache stay isolated? | Alternate products across restart, repair, update and rollback, verifying the nonselected tree by content digest. |
| P2 | Will upstream accept a second edition and separate hosts? | Maintainer discussion after a bounded demo, with explicit approval before contacting upstream. Consider submitting standalone test improvements separately. |

## Upstream activity reviewed

As of the assessment, GitHub reported one upstream branch (`main`), two issues and one draft PR in the all-state searches. [#1](https://github.com/maxgraf96/ee-macos/issues/1) concerned resolution, zoom and scrolling. [#3](https://github.com/maxgraf96/ee-macos/issues/3) concerned Intel. [PR #2](https://github.com/maxgraf96/ee-macos/pull/2) concerned mouse release and fullscreen guidance and identified a dependency on [kit PR #1](https://github.com/maxgraf96/recomp-kit/pull/1). Avoid relying on Escape releasing capture at the pin. The issue comment search found no expansion lead. Discussions were disabled (HTTP 410). No public implementation was identified in those surfaces. This cannot exclude private work or other forks.

Recent history includes [0.8.2 sort correction](https://github.com/maxgraf96/ee-macos/commit/6f22480), [licensing and release packaging](https://github.com/maxgraf96/ee-macos/commit/7cb98cc), [performance changes](https://github.com/maxgraf96/ee-macos/commit/e175179) and [the kit bump](https://github.com/maxgraf96/ee-macos/commit/1028e04). A history search matched the [first-run importer](https://github.com/maxgraf96/ee-macos/commit/d68fbf9), which addresses recognition and exclusion. [Plan D1](../PLAN.md) excludes AoC from current scope. [The README](../../README.md) leaves it as a possible later project.

```sh
git log -20 --oneline 136d78f
git log 136d78f --oneline -i --grep='conquest\|aoc\|expansion'
gh issue list -R maxgraf96/ee-macos --state all --limit 100
gh pr list -R maxgraf96/ee-macos --state all --limit 100
gh api repos/maxgraf96/ee-macos --jq .has_discussions
gh api repos/maxgraf96/ee-macos/branches --paginate --jq '.[].name'
```
