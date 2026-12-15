# Art of Conquest executable review

**Continue to the metadata feasibility gate.** The compiler structures look familiar enough to try the existing discovery tools. Start fresh for the expansion. Among 16,443 sampled base functions, zero have identical bytes at their old virtual address. The base profile cannot safely supply hook locations, capture layouts or translated inputs.

This is a static review of a single third-party sample. The [sample provenance](AOC_FEASIBILITY.md#evidence-boundary) and [ownership limits](AOC_FEASIBILITY.md#owner-inputs-and-licensing-limits) apply. The base SHA-256 matches [game.toml](../../game.toml). The observed AoC SHA-256 is `632246d25f0d7ab9729581a77b62de389422f3cdb638355ce59ad6deee9f9e0d`. No independent expansion reference was available. Only existing archive and analysis tools processed the files. No installer or game code was run, loaded as a library, emulated or translated. No gameplay, build or performance claims follow from these results.

## What survived the change?

The [base EXE database](../../db/functions/empire-earth.exe.json) contains 36,887 eligible records under the [sidecar rules](../../tools/inputs/sidecar.py#L12-L17). Of those, 25,033 have kind `function`. The comparison selects contiguous, ordinary functions of at least 32 bytes in the regular code section. It excludes split bodies, stubs, exception handlers, thunks and excluded regions. The 3,970,600 sampled bytes are summed base lengths. The library/game split uses repository tags.

| Base group | Sample | One candidate | Multiple | None | Base bytes with one candidate |
|---|---:|---:|---:|---:|---:|
| Game | 12,390 | 6,055 | 2,990 | 3,345 | 1,060,949 / 2,751,289 (38.6%) |
| Libraries | 4,053 | 3,278 | 745 | 30 | 958,998 / 1,219,311 (78.7%) |
| All | 16,443 | 9,333 | 3,735 | 3,375 | 2,019,947 / 3,970,600 (50.9%) |

Of 9,333 single candidates, 1,482 were byte-identical, 2,334 required only changed external direct branch operands and 5,517 required additional possible address adjustments. The single candidates occupy 9,330 distinct target starts. A second check followed 42,274 direct calls leaving those sampled spans. Both ends had unique candidates for 20,280 calls. Of these, 20,274 reached the proposed counterpart and **six disagreed**. This is an internal consistency check on the subset, with no independent reference for the remaining 21,994 calls.

**Method and control.** Decode only the base bodies with Capstone. Search all expansion code offsets for the longest invariant fragment, then require every other unmasked byte to match. A five-byte direct call or jump leaving the span must still point outside it within the code section. A four-byte immediate or displacement resembling an absolute address must still identify the same section class or the exact same imported symbol. Both EXEs lack PE relocation tables. This heuristic is looser than the [DLL comparison](AOC_FEASIBILITY.md#two-ways-to-measure-change). It may mask a real constant or a change in which global is used. Candidate boundaries in AoC are unknown. Tiny edits can also eliminate a true counterpart. No percentage here measures equivalent behavior, newly written code or work saved.

The self-comparison found all 16,443 original spans at their known addresses. Even on this control, 3,812 had multiple candidates. All 34,868 checkable control calls agreed. Among 64 [community counterpart fields](../../db/community-symbols.json), 49 describe functions, 12 patch sites and three globals. Of 48 functions in the sample, only 16 matched at the proposed address and only 14 were unique there. Treat the other leads as unresolved. Never enable hooks from a fingerprint alone.

## Six inconsistent calls

All six caller and target records carry the base database's game tag. For each inconsistent call, compare the location predicted by the base target's fingerprint with the location actually named by the expansion call. Decode a window at each location using the base target's byte length. Compare instruction names in order, ignoring operands. A partial decode is inconclusive. The support column counts other checked call sites that reached the predicted target.

| Base caller / target bytes | AoC target comparison | Other supporting sites | Next verification |
|---|---|---:|---|
| 35 / 41 | Incomplete window decode | 0 | Establish both function ends first. |
| 51 / 93 | Different instruction sequence | 0 | Recheck the caller pairing and alternate target. |
| 45 / 35 | Same sequence, changed operands | 0 | Validate object field offsets and call destination. |
| 41 / 97 | Same sequence, changed operands | 36 | Check the changed arithmetic operand against object layout. |
| 85 / 35 | Same sequence, changed operand | 41 | Verify the offset against the receiver type. |
| 450 / 57 | Same sequence, changed operands | 226 | Compare the shift constant and the alternate routine's callers. |

Prioritize the first two pairs, then the third. The last three have independent support from other call sites for the *predicted* target. That leaves the specific caller pairing and any genuine change of destination unresolved. A match on instruction names alone cannot establish equivalence. The base-to-base control produces no discrepancies. In the JSON, `same_mnemonics` is null for an incomplete decode.

The 48 sampled community hints break down into 14 unique matches at the proposed location, two ambiguous matches including that location, one unique candidate elsewhere and 31 with no match. All 52 changed table lengths are accounted for by 42 growing one slot, five growing two, two growing three, two shrinking one and one shrinking three. An added slot can affect later virtual calls. Check slot position and signature independently.

## Can the existing analysis pipeline work?

| Static observation | Base | AoC | Engineering consequence |
|---|---:|---:|---|
| PE32 x86 image size | 6,823,936 | 6,795,264 | Same preferred base, seven sections, no TLS or delay-import directory. Entry moved by 105,056 bytes. |
| File-backed code bytes | 4,331,133 | 4,415,488 | The roughly 2% increase conceals widespread changes. |
| Uninitialized data tail | 486,518 | 528,868 | Verify initial zeroing and guest memory use. |
| Inferred MSVC runtime types | 1,879 | 1,903 | 1,855 shared names. |
| Virtual tables / slots | 1,842 / 23,800 | 1,874 / 25,023 | 1,818 paired by type and subobject offset. 52 differ in length. |
| Exception stubs / distinct unwind / catch targets | 2,395 / 8,777 / 47 | 2,367 / 8,665 / 47 | Same recognized compiler metadata family. Validate reachability and coverage independently. |

The base class names and virtual table lengths reproduced the checked-in database. Inferred slot counts changed for `EEUnit` (30 → 31), `EEUnitClass` (55 → 56), `EEPhysicsModel` (22 → 23) and `EETechTree` (5 → 2). Equal lengths elsewhere cannot establish slot ordering. Recheck [RTTI extraction](../../tools/ghidra/rtti.py#L19-L88) and [exception discovery](../../tools/ghidra/build_db.py#L349-L439) before relying on indirect targets.

The expansion code section already has execute permission. Its first raw offset agrees with its 4,096-byte header. The [base header workaround](../../tools/ghidra/setup_program.py#L37-L56) should stay conditional. At the kit pin the [loader warns on an unexpected entry](https://github.com/maxgraf96/recomp-kit/blob/052ca9fe059f7f8b93b7a52df6e5d800a09045c3/runtime/loader.cpp#L1207-L1208). Require a separate edition preflight that fails on identity, section extent or entry mismatch.

## Targeted static observations

The following findings come from separate inspections of import references, resource directories, object accesses and call chains. Names and roles inferred from base observations remain hypotheses. The aggregate helper below does not reconstruct these paths.

| Area | Observed in the files | What must be tested later |
|---|---|---|
| Map generation | All 11 map plugin lookups retain order. Their destination offsets all move by 44 bytes. Allocation grows 1,040 → 1,084 bytes. The gap between the apparent context start and first function pointer grows 976 → 1,020 bytes. Likely size/epoch/player fields shift by 16 bytes, dimensions and seed by 20, filter by 40. A conditional random draw appears before placement. | Confirm actual bounds before copying any memory. Capture the RNG state on both paths, placement, retries, stage outputs and playability on land and space maps. Review [seed handling](../../app/ee_main.cpp#L497-L513), [Mac replay](../../tests/m1/replay/rmg_record_mac.cpp#L469-L556) and [Windows capture](../../windows/frida/rmg_capture.js#L500-L541). |
| Simulation | Following the physics virtual entry to the message pump gives a plausible world checksum chain in both. The checksum span to the first return grows 1,061 → 1,110 bytes and direct calls grow 14 → 18. One conditional path appears to read two extra fields. Both sampled callers pass flag 1, so relevance of that branch is unresolved. Seven sampled base globals have no literal address occurrences in AoC code. A likely player resource array shifts four bytes. | Re-derive globals and validate the 12-word player capture on [Mac](../../mods/simparity/simparity.c#L94-L124) and [Windows](../../windows/frida/checksum_trace.js#L134). Compare RNG, unit, resource and tick streams independently. |
| Network | The same 28 WSOCK32 imports persist. Host, client and adapter candidates each have one structural counterpart. Port constants persist. The apparent version-checksum helper keeps six file categories but grows 516 → 603 bytes. | Keep the [version checks](../reference/netcode.md#L386-L395) and confirm actual file selection, routing, packets and checksum cadence. Test the same edition on both peers. Wire and lockstep compatibility are open. |
| Resources and registry | Resource leaves grow 6 → 11, including one → six icons. All four paired type/ID/language entries differ. There are 234 apparent expansion registry references plus two reads referring to the base installation volume and directory. | Observe a clean owner installation with and without the base sibling available. Verify actual reads, write isolation and asset precedence before adding a read-only fallback. Review [registry seeding](../../tools/boot/seed_user.py#L98-L104) and [GOG metadata](../../tools/firstrun/gogdb.py#L74-L91). |

## Reproduce the aggregate measurements

Use the existing assessment venv, Python 3.12.16, Capstone package 5.0.9 and pefile 2024.8.26. [compare_exe.py](compare_exe.py) needs only the two EXEs in their original sibling folders, plus the pinned repository. It emits counts and hashes only. Two sample runs produced byte-identical JSON. The base self-comparison, synthetic branch and address controls, and a wrong-digest negative test also passed. The controls run on data without invoking the game.

```sh
: "${GOLD:?Set GOLD to the private parent of both game directories}"
(
  set -eu
  umask 077
  mkdir -p analysis
  out=$(mktemp -d "$PWD/analysis/exe.XXXXXXXX")
  for run in first repeat; do
    .venv/bin/python -IB docs/assessment/compare_exe.py "$GOLD" > "$out/$run.json"
  done
  cmp "$out/first.json" "$out/repeat.json"
  .venv/bin/python -IB docs/assessment/compare_exe.py --control "$GOLD" > "$out/control.json"
  echo "$out"
)
```

**Decision gate.** Confirm both identities against privately owned media. For a matching revision, confirm the six call-site classifications and inspect changed virtual layouts, validate the context boundary and derive an edition-specific hook inventory. Reassess [M2](IMPLEMENTATION_PLAN.md#what-changed-after-the-dll-review) before any implementation. This review does not authorize execution of the sample.
