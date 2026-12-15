"""Compare two installed Gold trees as data. Emit counts, hashes and symbol deltas.

Usage from the checkout root: .venv/bin/python -IB docs/assessment/compare_dlls.py GOLD
No loading, emulation, translation, installer access or writes. Requires the pinned
base game. Structural matches are candidates, never input to a loader or translator.
"""

import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import struct
import tomllib

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[2]
ENGINE = 'low-level engine.dll'
INTERNAL = (ENGINE, 'sxlrt233.dll')


class Image:
    def __init__(self, path, expected=None):
        data = path.read_bytes()
        self.sha = hashlib.sha256(data).hexdigest()
        if expected is not None and expected != self.sha:
            raise ValueError(f"Unexpected base module hash for {path.name}")
        pe = pefile.PE(data=data, fast_load=True)
        if pe.FILE_HEADER.Machine != 0x14c:
            raise ValueError("Expected PE32 x86")
        pe.parse_data_directories(directories=[0, 1, 2, 5, 13])
        if hasattr(pe, 'DIRECTORY_ENTRY_DELAY_IMPORT'):
            raise ValueError("Review delay imports separately")
        self.image_size = pe.OPTIONAL_HEADER.SizeOfImage
        self.entry_rva = pe.OPTIONAL_HEADER.AddressOfEntryPoint
        self.imports = set()
        for mod in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', []):
            # pefile's validated .dll field can reject names with spaces.
            dll = pe.get_string_at_rva(mod.struct.Name).decode('ascii').lower()
            for item in mod.imports:
                name = item.name.decode('ascii') if item.name else f'#{item.ordinal}'
                self.imports.add((dll, name))
        self.exports = {}
        for sym in getattr(getattr(pe, 'DIRECTORY_ENTRY_EXPORT', None), 'symbols', []):
            if not sym.name or sym.forwarder:
                raise ValueError("Review unnamed or forwarded export")
            self.exports[sym.name.decode('ascii')] = (sym.ordinal, sym.address)
        self.rva, self.code = 0, b''
        for section in pe.sections:
            if section.Name.rstrip(b'\0') == b'.text':
                self.rva = section.VirtualAddress
                self.code = section.get_data()[:section.Misc_VirtualSize]
        self.vtables = {}
        if path.name.lower() == ENGINE:
            # Estimate slot count from adjacent pointers into this module's code.
            start = pe.OPTIONAL_HEADER.ImageBase + self.rva
            for name, (_, address) in self.exports.items():
                if name.startswith('??_7'):
                    slots = 0
                    while start <= (pe.get_dword_at_rva(address + slots*4) or 0) < start+len(self.code):
                        slots += 1
                    self.vtables[name] = slots
        self.reloc = sorted(r.rva - self.rva
                            for block in getattr(pe, 'DIRECTORY_ENTRY_BASERELOC', [])
                            for r in block.entries if r.type == 3
                            and 0 <= r.rva - self.rva <= len(self.code) - 4)
        normalized = bytearray(self.code)
        for offset in self.reloc:
            normalized[offset:offset+4] = bytes(4)
        self.normalized = bytes(normalized)
        self.strings = {}
        self.string_ends = {}
        if path.name == 'Language.dll':
            for group in pe.DIRECTORY_ENTRY_RESOURCE.entries:
                if group.id != 6:  # RT_STRING
                    continue
                for block in group.directory.entries:
                    for lang in block.directory.entries:
                        info = lang.data.struct
                        raw = pe.get_data(info.OffsetToData, info.Size)
                        pos = 0
                        for slot in range(16):
                            size = struct.unpack_from('<H', raw, pos)[0] * 2
                            pos += 2
                            if size:
                                key = (lang.id, (block.id-1)*16+slot)
                                self.strings[key] = raw[pos:pos+size]
                                self.string_ends[key] = info.OffsetToData + pos + size
                            pos += size
                        if pos != len(raw):
                            raise ValueError("Unexpected string block length")
        pe.close()

    def fixups(self, start, size):
        lo = bisect_left(self.reloc, start)
        hi = bisect_left(self.reloc, start + size)
        return [i-start for i in self.reloc[lo:hi]]


def hits(image, template, fixups, branches):
    """Find matching spans, allowing only relocation fields and external rel32 calls/jumps."""
    parts = []
    start = 0
    for field in branches:
        parts.append((start, template[start:field]))
        start = field + 4
    parts.append((start, template[start:]))
    shift, anchor = max(parts, key=lambda p: len(p[1]))
    at = image.normalized.find(anchor)
    while at >= 0:
        s = at-shift
        n = len(template)
        if (0 <= s <= len(image.code)-n and
                all(image.normalized.startswith(piece, s+i) for i, piece in parts) and
                image.fixups(s, n) == fixups):
            targets = [s+i+4+struct.unpack_from('<i', image.code, s+i)[0] for i in branches]
            if all(0 <= t < len(image.code) and not s <= t < s+n for t in targets):
                yield s
        at = image.normalized.find(anchor, at+1)


def branch_fields(decoder, code):
    """Offsets of rel32 operands targeting outside this span, or None for a short decode."""
    fields = []
    end = 0
    for i, size, _, _ in decoder.disasm_lite(code, 0):
        end = i + size
        if size == 5 and code[i] in (0xe8, 0xe9):
            target = end + struct.unpack_from('<i', code, i+1)[0]
            if not 0 <= target < len(code):
                fields.append(i+1)
    return fields if end == len(code) else None


def exported_spans(a, b, records):
    """Anchor at shared named exports. Count aliases once and exclude split/ambiguous starts."""
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    db = {int(r['rva'], 16)-a.rva: r for r in records if r['sec'] == '.text'}
    forward, reverse = defaultdict(set), defaultdict(set)
    for name in a.exports.keys() & b.exports.keys():
        x = a.exports[name][1]-a.rva
        y = b.exports[name][1]-b.rva
        if 0 <= x < len(a.code) and 0 <= y < len(b.code):
            forward[x].add(y)
            reverse[y].add(x)
    starts = sorted(reverse)
    limits = dict(zip(starts, starts[1:] + [len(b.code)]))

    def classify(x, y, n):
        if y+n > limits[y]:
            return 'crossed'
        if a.code[x:x+n] == b.code[y:y+n]:
            return 'raw'
        if a.fixups(x, n) != b.fixups(y, n):
            return 'different'
        left = bytearray(a.normalized[x:x+n])
        right = bytearray(b.normalized[y:y+n])
        if left == right:
            return 'relocated'
        fields = branch_fields(decoder, a.code[x:x+n])
        if fields is None or fields != branch_fields(decoder, b.code[y:y+n]):
            return 'different'
        for i in fields:
            left[i:i+4] = right[i:i+4] = bytes(4)
        return 'branches' if left == right else 'different'

    counts = defaultdict(Counter)
    for x, targets in sorted(forward.items()):
        if len(targets) != 1 or x not in db or db[x].get('chunks'):
            continue
        y, = targets
        if len(reverse[y]) != 1:
            continue
        n = db[x]['size']
        category = classify(x, y, n)
        groups = ['all']
        if 'GETerrainMesh' in db[x]['name']:
            groups.append('GETerrainMesh')
        for group in groups:
            row = counts[group]
            row['eligible'] += 1
            row['bytes'] += n
            row[category] += 1
            if category in ('raw', 'relocated', 'branches'):
                row['matched'] += 1
                row['matched_bytes'] += n
    return dict(counts)


def bodies(a, b, records):
    """Base DB boundaries only. Keep internal branches, short jumps and literals intact."""
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    counts = Counter(eligible=0, bytes=0, exact_same_rva=0, unique=0, unique_bytes=0,
                     unique_raw_equal=0, ambiguous=0, no_match=0)
    for record in records:
        n = record['size']
        if n < 32 or record.get('chunks') or record['sec'] != '.text':
            continue
        s = int(record['rva'], 16) - a.rva
        code = a.code[s:s+n]
        if s < 0 or len(code) != n:
            raise ValueError('Unexpected base function extent')
        fields = branch_fields(decoder, code)
        if fields is None:
            raise ValueError('Incomplete base decode')
        branches = [i for i in fields
                    if 0 <= s+i+4+struct.unpack_from('<i', code, i)[0] < len(a.code)]
        counts['eligible'] += 1
        counts['bytes'] += n
        counts['exact_same_rva'] += b.code[s:s+n] == code
        matches = hits(b, a.normalized[s:s+n], a.fixups(s, n), branches)
        first = next(matches, None)
        if first is None:
            counts['no_match'] += 1
        elif next(matches, None) is not None:
            counts['ambiguous'] += 1
        else:
            counts['unique'] += 1
            counts['unique_bytes'] += n
            counts['unique_raw_equal'] += b.code[first:first+n] == code
    return dict(counts)


def overlap(a, b):
    """Multiset intersection of all overlapping relocation-masked 32-byte windows."""
    windows = Counter(a[i:i+32] for i in range(len(a)-31))
    common = 0
    for i in range(len(b)-31):
        key = b[i:i+32]
        if windows[key]:
            common += 1
            windows[key] -= 1
    return [common, len(a)-31, len(b)-31]


def compare(a, b):
    left, right = a.exports.keys(), b.exports.keys()
    common = left & right
    result = dict(sha256=[a.sha, b.sha], image_sizes=[a.image_size, b.image_size],
                  text_sizes=[len(a.code), len(b.code)],
                  imports=[len(a.imports), len(b.imports), len(b.imports-a.imports),
                           len(a.imports-b.imports)],
                  exports=[len(left), len(right), len(common)],
                  common_same_ordinal=sum(a.exports[k][0] == b.exports[k][0] for k in common),
                  common_same_rva=sum(a.exports[k][1] == b.exports[k][1] for k in common))
    result['added_imports'] = sorted(b.imports-a.imports)
    result['new_terrain_exports'] = sum('GETerrainMesh' in k for k in right-left)
    if a.vtables or b.vtables:
        tables = sorted(a.vtables.keys() & b.vtables.keys())
        result['common_vtables'] = len(tables)
        result['slot_count_changes'] = {
            k: [a.vtables[k], b.vtables[k]] for k in tables if a.vtables[k] != b.vtables[k]}
    if a.strings or b.strings:
        shared = a.strings.keys() & b.strings.keys()
        result['strings'] = [len(a.strings), len(b.strings), len(shared),
                             sum(a.strings[k] == b.strings[k] for k in shared)]
        result['resource_only_check'] = [img.entry_rva == 0 and not img.code and
                                         not img.imports and not img.exports for img in (a, b)]
        result['past_base_extent'] = sum(end > a.image_size for end in b.string_ends.values())
        result['english_probe_lengths'] = {
            i: [len(img.strings.get((1033, i), b'')) // 2 for img in (a, b)]
            for i in (50, 1339, 32068, 33005)}
    return result


def analyze(gold):
    cfg = tomllib.loads((ROOT/'game.toml').read_text())
    modules = {m['name']: m['sha256'] for m in cfg['modules']['aux'].values()}
    modules[cfg['game']['executable']] = cfg['game']['sha256']
    rows = {}
    sets = [{}, {}]
    for name, digest in modules.items():
        other = name if name.endswith('.dll') else 'EE-AOC.exe'
        a = Image(gold/'Empire Earth'/name, digest)
        b = Image(gold/'Empire Earth - The Art of Conquest'/other)
        sets[0][name.lower()] = a
        sets[1][other.lower()] = b
        rows[name] = compare(a, b)
        if name.endswith('.dll') and a.code:
            db = ROOT/'db/functions'/(name.lower().replace(' ', '-')+'.json')
            facts = json.loads(db.read_text())
            if facts['module']['sha256'] != digest:
                raise ValueError('Unexpected database revision')
            rows[name]['bodies'] = bodies(a, b, facts['functions'])
            rows[name]['exported_spans'] = exported_spans(a, b, facts['functions'])
            rows[name]['windows'] = overlap(a.normalized, b.normalized)
    external = []
    for group in sets:
        pairs = set().union(*(img.imports for img in group.values()))
        external.append({(dll, key) for dll, key in pairs if dll not in INTERNAL})
        if any(key not in group[dll].exports for dll, key in pairs if dll in INTERNAL):
            raise ValueError('Unresolved internal name or ordinal')
    rows['external'] = dict(counts=list(map(len, external)), added=sorted(external[1]-external[0]),
                            removed=sorted(external[0]-external[1]))
    rows['missing_base_engine_exports_for_aoc'] = sorted({
        (name, key) for name, img in sets[1].items() for dll, key in img.imports
        if dll == ENGINE and key not in sets[0][ENGINE].exports})
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gold', type=Path)
    print(json.dumps(analyze(parser.parse_args().gold), indent=2))
