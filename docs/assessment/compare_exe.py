"""Static PE comparison. Run with the private parent directory of the two Gold installs.

Reads the base DB and two files as data. Outputs aggregate counts, never addresses,
code, or a correspondence table. No game loader, emulator or translator is used.
"""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import struct

import capstone
import pefile

ROOT = Path(__file__).resolve().parents[2]
U32 = struct.Struct('<I')
I32 = struct.Struct('<i')


class Image:
    def __init__(self, path, expected=None):
        raw = path.read_bytes()
        self.digest = sha256(raw).hexdigest()
        if expected and self.digest != expected:
            raise ValueError("Unrecognized base executable")
        pe = pefile.PE(data=raw, fast_load=True)
        if pe.FILE_HEADER.Machine != 0x14c or pe.OPTIONAL_HEADER.Magic != 0x10b:
            raise ValueError("Expected a PE32 x86 image")
        pe.parse_data_directories(directories=[1, 13])
        if hasattr(pe, 'DIRECTORY_ENTRY_DELAY_IMPORT'):
            raise ValueError("Review delay imports separately")
        self.iat = {}
        for mod in pe.DIRECTORY_ENTRY_IMPORT:
            dll = pe.get_string_at_rva(mod.struct.Name).lower()
            for imp in mod.imports:
                self.iat[imp.address] = (dll, imp.name or imp.ordinal)
        self.base = pe.OPTIONAL_HEADER.ImageBase
        self.entry = pe.OPTIONAL_HEADER.AddressOfEntryPoint
        self.size = pe.OPTIONAL_HEADER.SizeOfImage
        if not 0 < self.size <= 32 * 1024 * 1024:
            raise ValueError("Unexpected Gold image size")
        self.data = bytearray(self.size)
        self.sections = {}
        for section in pe.sections:
            name = section.Name.rstrip(b'\0')
            start = self.base + section.VirtualAddress
            self.sections[name] = (start, start + section.Misc_VirtualSize)
            if section.VirtualAddress + section.Misc_VirtualSize > self.size:
                raise ValueError("Section outside image")
            if name in (b'.text', b'.rdata', b'.data', b'.idata'):
                contents = section.get_data()[:section.Misc_VirtualSize]
                self.data[section.VirtualAddress:section.VirtualAddress+len(contents)] = contents
            if name == b'.text':
                self.start = start
                self.code = section.get_data()[:section.Misc_VirtualSize]
        pe.close()

    def role(self, value):
        if value in self.iat:
            return self.iat[value]
        for section in (b'.text', b'.rdata', b'.data'):
            lo, hi = self.sections[section]
            if lo <= value < hi:
                return section
        return None


def metadata(image):
    """Estimate MSVC class tables and exception targets from static records."""
    def word(va):
        if image.base <= va <= image.base + image.size - 4:
            return U32.unpack_from(image.data, va - image.base)[0]
        return 0

    def pointers():
        for name in (b'.rdata', b'.data', b'.idata'):
            start, end = image.sections[name]
            yield from range(start, end - 3, 4)

    def code_pointer(va):
        return image.start <= va < image.start + len(image.code)

    descriptors = {}
    for m in re.finditer(rb'\.\?A[VUW][\x21-\x7e]{1,2000}?@@\x00', image.data):
        va = image.base + m.start() - 8
        if va % 4 == 0 and word(va + 4) == 0:
            descriptors[va] = m[0][:-1].decode('ascii')
    common_type = Counter(word(d) for d in descriptors).most_common(1)[0][0]
    types = {d: name for d, name in descriptors.items() if word(d) == common_type}
    locators = {}
    for va in pointers():
        if word(va) or word(va + 12) not in types:
            continue
        hierarchy = word(va + 16)
        if (word(hierarchy) == 0 and word(hierarchy + 4) <= 3
                and 1 <= word(hierarchy + 8) <= 256
                and image.base <= word(hierarchy + 12) < image.base + image.size):
            locators[va] = (types[word(va + 12)], word(va + 4))
    prefixes = {va for va in pointers() if word(va) in locators}
    tables = {}
    for va in prefixes:
        key = locators[word(va)]
        if key in tables:
            raise ValueError("Ambiguous type and subobject offset")
        p = va + 4
        while p not in prefixes and code_pointer(word(p)):
            p += 4
        tables[key] = (p - va - 4) // 4

    # Compiler stub pattern plus a recognized FuncInfo signature.
    infos = []
    for match in re.finditer(rb'\xb8....\xe9....', image.code, re.S):
        ptr = U32.unpack_from(match[0], 1)[0]
        if word(ptr) in (0x19930520, 0x19930521, 0x19930522):
            infos.append(ptr)
    unwind, catches = set(), set()
    for ptr in set(infos):
        states, actions = word(ptr + 4), word(ptr + 8)
        tries, blocks = word(ptr + 12), word(ptr + 16)
        if states >= 10000 or tries >= 1000:
            raise ValueError("Unexpected exception metadata counts")
        for i in range(states):
            unwind.add(word(actions + 8*i + 4))
        for i in range(tries):
            count, handlers = word(blocks + 20*i + 12), word(blocks + 20*i + 16)
            if count >= 100:
                raise ValueError("Unexpected handler count")
            for j in range(count):
                catches.add(word(handlers + 16*j + 12))
    counts = dict(types=len(types), tables=len(tables), slots=sum(tables.values()),
                  stubs=len(infos), unwind=sum(map(code_pointer, unwind)),
                  catches=sum(map(code_pointer, catches)))
    return set(types.values()), tables, counts


def compare_metadata(a, b, db):
    names, left, first = metadata(a)
    other, right, second = metadata(b)
    expected = {(c['mangled'], v['offset']): len(v['slots'])
                for c in db['classes'] for v in c.get('vtables', [])}
    if left != expected or names != {c['mangled'] for c in db['classes']}:
        raise ValueError("Class scan disagrees with pinned base DB")
    shared = left.keys() & right.keys()
    changes = Counter(right[k] - left[k] for k in shared if left[k] != right[k])
    return dict(base=first, target=second, shared_types=len(names & other),
                shared_tables=len(shared),
                changed_lengths=sum(changes.values()),
                slot_count_deltas=dict(sorted(changes.items())))


def fields_for(decoder, image, start, body):
    """Mark direct external .text branches and possible absolute address operands."""
    fields = []
    end = 0
    for ins in decoder.disasm(body, start):
        pos = ins.address - start
        end = pos + ins.size
        if ins.size == 5 and body[pos] in (0xe8, 0xe9):
            target = start + end + I32.unpack_from(body, pos + 1)[0]
            if not start <= target < start + len(body) and image.role(target) == b'.text':
                fields.append((pos + 1, 'branch'))
            continue
        if ins.group(capstone.CS_GRP_JUMP) or ins.group(capstone.CS_GRP_CALL):
            if ins.imm_size:
                continue
        for offset, length in ((ins.disp_offset, ins.disp_size), (ins.imm_offset, ins.imm_size)):
            if length == 4 and offset:
                role = image.role(U32.unpack_from(body, pos + offset)[0])
                if role:
                    fields.append((pos + offset, role))
    if end != len(body):
        raise ValueError("Incomplete base decode")
    return fields


def candidates(target, body, fields):
    """Find spans by their longest invariant fragment, then check all other fields."""
    parts = []
    pos = 0
    for field, _ in fields:
        if field < pos or field + 4 > len(body):
            raise ValueError("Invalid operand extent")
        parts.append((pos, body[pos:field]))
        pos = field + 4
    parts.append((pos, body[pos:]))
    shift, anchor = max(parts, key=lambda part: len(part[1]))
    code = target.code
    at = code.find(anchor)
    while at >= 0:
        s = at - shift
        at = code.find(anchor, at + 1)
        if s < 0 or s + len(body) > len(code):
            continue
        if not all(code.startswith(piece, s + offset) for offset, piece in parts):
            continue
        level = 0
        for offset, role in fields:
            p = s + offset
            changed = code[p:p+4] != body[offset:offset+4]
            if role == 'branch':
                dest = p + 4 + I32.unpack_from(code, p)[0]
                if not 0 <= dest < len(code) or s <= dest < s + len(body):
                    break
                if changed:
                    level = max(level, 1)
            elif target.role(U32.unpack_from(code, p)[0]) != role:
                break
            elif changed:
                level = 2
        else:
            yield target.start + s, level


def review_calls(decoder, image, edges, unique, records):
    """Compare the predicted and observed target spans for inconsistent calls."""
    db = {int(r['va'], 16): r for r in records}
    checked = [(caller, src, dst) for caller, src, dst in edges if src in unique]
    disagreements = [(c, t, d) for c, t, d in checked if unique[t] != d]
    support = Counter(t for _, t, d in checked if unique[t] == d)
    results = []

    def mnemonics(address, size):
        pos = address - image.start
        if pos < 0 or pos + size > len(image.code):
            return None
        ops = list(decoder.disasm_lite(image.code[pos:pos+size], 0))
        if sum(op[1] for op in ops) != size:
            return None
        return [op[2] for op in ops]

    for caller, src, dst in disagreements:
        size = db[src]['size']
        predicted = mnemonics(unique[src], size)
        observed = mnemonics(dst, size)
        # A changed function can end earlier or later than the base-sized span.
        same = None if predicted is None or observed is None else predicted == observed
        results.append(dict(caller_size=db[caller]['size'], target_size=size,
                            caller_tag=db[caller]['tag'], target_tag=db[src]['tag'],
                            same_mnemonics=same, supported_sites=support[src]))
    return dict(direct_calls=len(edges), checkable=len(checked),
                consistent=len(checked)-len(disagreements), discrepancies=results)


def census(a, b, records):
    decoder = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)
    decoder.detail = True
    rows = defaultdict(Counter)
    unique = {}
    edges = []
    hints = {int(r['va'], 16): int(r['aoc_counterpart_va'], 16)
             for r in json.loads((ROOT/'db/community-symbols.json').read_text())['entries']
             if r['module'] == 'Empire Earth.exe' and r['kind'] == 'function'
             and r.get('aoc_counterpart_va')}
    checks = Counter()
    for r in records:
        if (r['tag'] == 'drm' or r['sec'] != '.text' or r['kind'] != 'function'
                or r.get('chunks') or r['size'] < 32):
            continue
        start = int(r['va'], 16)
        pos = start - a.start
        n = r['size']
        body = a.code[pos:pos+n]
        if pos < 0 or len(body) != n:
            raise ValueError("Unexpected base range")
        fields = fields_for(decoder, a, start, body)
        matches = candidates(b, body, fields)
        if start in hints:
            hits = list(matches)
            checks['sampled'] += 1
            checks['proposed_address_matches'] += any(x == hints[start] for x, _ in hits)
            checks['unique_at_proposed_address'] += len(hits) == 1 and hits[0][0] == hints[start]
            checks['no_candidate'] += not hits
            checks['unique_elsewhere'] += len(hits) == 1 and hits[0][0] != hints[start]
            matches = iter(hits)
        first = next(matches, None)
        if first is None:
            category = 'absent'
        elif next(matches, None) is not None:
            category = 'multiple'
        else:
            dest, level = first
            unique[start] = dest
            category = ('exact', 'branch_only', 'address_adjusted')[level]
            for offset, role in fields:
                if role == 'branch' and body[offset-1] == 0xe8:
                    src = start + offset + 4 + I32.unpack_from(body, offset)[0]
                    dst = dest + offset + 4 + I32.unpack_from(b.code, dest-b.start+offset)[0]
                    edges.append((start, src, dst))
        groups = ['all', 'game' if r['tag'] == 'game' else 'library']
        if r.get('name_src') == 'community':
            groups.append('community')
        for group in groups:
            row = rows[group]
            row['sample'] += 1
            row['sample_bytes'] += n
            row['identical_at_old_va'] += b.code[start-b.start:start-b.start+n] == body
            row[category] += 1
            if category not in ('absent', 'multiple'):
                row['unique'] += 1
                row['unique_bytes'] += n
    if a is b:
        checks.clear()  # The community targets refer to the expansion only.
    return dict(sha256=[a.digest, b.digest], text_bytes=[len(a.code), len(b.code)],
                image_bytes=[a.size, b.size], same_image_base=a.base == b.base,
                same_entry=a.entry == b.entry, groups=rows, function_hints=checks,
                distinct_destinations=len(set(unique.values())),
                **review_calls(decoder, b, edges, unique, records))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gold', type=Path)
    parser.add_argument('--control', action='store_true', help='compare the base to itself')
    args = parser.parse_args()
    db = json.loads((ROOT/'db/functions/empire-earth.exe.json').read_text())
    base = Image(args.gold/'Empire Earth'/'Empire Earth.exe', db['module']['sha256'])
    expansion = base if args.control else Image(
        args.gold/'Empire Earth - The Art of Conquest'/'EE-AOC.exe')
    report = census(base, expansion, db['functions'])
    report['metadata'] = compare_metadata(base, expansion, db)
    print(json.dumps(report, indent=2))
