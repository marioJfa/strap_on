"""
Parse STRAP Model 2 binary files to extract support reactions.
Attempts to decode POSTP002.DAT and RESEV002.DAT from mario_building.
"""
import struct
import os
import numpy as np

BASE = '/mnt/d/Users/mario/Desktop/claude/Aya_Strap/work/mario_building'
M2EXP = '/mnt/d/Users/mario/Desktop/claude/Aya_Strap/model2_export'

# Known reference: Model 1, node 12, combo 1 (shirot) FZ = 117.710 kN
# Model 1, node 12 FZ_max (envelope) = 214.250 kN
REF_FZ = 214.250

def read_file(path, max_bytes=None):
    with open(path, 'rb') as f:
        data = f.read(max_bytes) if max_bytes else f.read()
    return data

def try_parse_postp(path, label):
    data = read_file(path)
    print(f"\n{'='*60}")
    print(f"POSTP: {label} | size={len(data)} bytes")
    print(f"First 64 bytes hex: {data[:64].hex()}")

    # Try to find readable strings
    import re
    text_chunks = re.findall(b'[\x20-\x7e]{4,}', data[:512])
    print(f"Text in first 512 bytes: {[t.decode() for t in text_chunks]}")

    # Try to read as array of float32
    # Known node 12 FZ_max envelope = 214.250 kN
    ref_bytes = struct.pack('<f', REF_FZ)
    pos = data.find(ref_bytes)
    if pos >= 0:
        print(f"  Found float32({REF_FZ}) at offset 0x{pos:x} ({pos})")
        ctx = data[max(0,pos-16):pos+32]
        print(f"  Context: {ctx.hex()}")

    # Try int32 node numbers near start
    print(f"\nFirst 20 int32 LE values:")
    for i in range(0, min(80, len(data)), 4):
        v = struct.unpack_from('<i', data, i)[0]
        if 0 < v < 10000:
            print(f"  offset={i}: int32={v}")

def try_parse_resev(path, label):
    data = read_file(path, max_bytes=4096)
    print(f"\n{'='*60}")
    print(f"RESEV: {label} | total size={os.path.getsize(path)} bytes")
    print(f"First 32 bytes: {data[:32].hex()}")

    # RESEV appears to have 32-byte records starting at offset 0x80
    # Record: uint16 node + 5 float32 + 6 bytes?
    # Let's try different record sizes and offsets

    # Check record at 0x80 for node 4:
    # We expect nodes with non-zero reactions to have meaningful values
    print(f"\nTrying 32-byte records starting at 0x80:")
    for offset in range(0x80, min(0x80 + 32*20, len(data)), 32):
        node = struct.unpack_from('<H', data, offset)[0]
        # Try 5 float32 after the 2-byte node
        floats = [struct.unpack_from('<f', data, offset+2+i*4)[0] for i in range(5)]
        if node < 200 and any(0.1 < abs(f) < 50000 for f in floats):
            print(f"  offset=0x{offset:x} node={node} vals={[f'{v:.3f}' for v in floats]}")
        elif node < 200:
            print(f"  offset=0x{offset:x} node={node} (all zero or tiny)")

    # Try 4-byte node + 6 float32 + 4 bytes = 32 bytes total
    print(f"\nTrying: uint32 node + 6×float32 + 4bytes at 0x20:")
    for offset in range(0x20, min(0x20 + 32*20, len(data)), 32):
        node = struct.unpack_from('<I', data, offset)[0]
        floats = [struct.unpack_from('<f', data, offset+4+i*4)[0] for i in range(6)]
        if 0 < node < 10000 and any(0.1 < abs(f) < 50000 for f in floats):
            print(f"  offset=0x{offset:x} node={node} FX+={floats[0]:.2f} FY+={floats[1]:.2f} FZ+={floats[2]:.2f} FX-={floats[3]:.2f} FY-={floats[4]:.2f} FZ-={floats[5]:.2f}")
        elif 0 < node < 1000000:
            print(f"  offset=0x{offset:x} node={node} (zero)")

def search_for_value(data, target_kn, label=""):
    """Search for a float value in data."""
    for fmt, name in [('<f', 'float32_LE'), ('>f', 'float32_BE'), ('<d', 'float64_LE')]:
        size = 4 if 'f' in fmt else 8
        try:
            target_bytes = struct.pack(fmt, target_kn)
            pos = data.find(target_bytes)
            if pos >= 0:
                print(f"  {label}: Found {name}({target_kn}) at 0x{pos:x}")
                return pos, name
        except:
            pass
    # Try approximate (within 0.1%)
    arr = np.frombuffer(data, dtype=np.float32)
    close = np.where(np.abs(arr - target_kn) < abs(target_kn)*0.001)[0]
    if len(close) > 0:
        print(f"  {label}: Found float32≈{target_kn} at indices {close[:5]} (offsets {close[:5]*4})")
    return None, None

print("="*60)
print("STRAP Model 2 Binary Parser")
print("="*60)

# === Parse POSTP002 ===
postp_path = os.path.join(BASE, 'POSTP002.DAT')
try_parse_postp(postp_path, 'mario_building POSTP002')

# === Parse RESEV002 ===
resev_path = os.path.join(BASE, 'RESEV002.DAT')
try_parse_resev(resev_path, 'mario_building RESEV002')

# === Search for known reaction values ===
print(f"\n{'='*60}")
print("Searching for known reference values in binary files...")

# From reactions_m1.csv Model 1: node 12 FZ_max=214.250, combo1 FZ=117.710
for fname, targets in [
    ('POSTP002.DAT', [214.250, 117.710, 104.761]),
    ('RESEV002.DAT', [214.250, 117.710]),
    ('RESLT002.DAT', [214.250, 117.710]),
]:
    fpath = os.path.join(BASE, fname)
    print(f"\n{fname}:")
    data = read_file(fpath, max_bytes=5*1024*1024)  # first 5MB
    for t in targets:
        search_for_value(data, t, f"  {t} kN")

# === Try to parse POSTP002 as structured data ===
print(f"\n{'='*60}")
print("POSTP002 structure analysis:")
data = read_file(postp_path)
sz = len(data)
print(f"Size: {sz} bytes")

# Try various record sizes
for rec_size in [24, 28, 32, 36, 40, 44, 48, 52, 56]:
    n_recs = sz // rec_size
    print(f"  If record={rec_size}B: {n_recs} records")

# The POSTP001 (770KB) works with stbatch for 574 nodes × 44 combos
# Try to correlate: 574 nodes × 44 combos = 25,256 entries
# 770*1024 / 25256 ≈ 31.2 bytes/entry — close to 32
# For POSTP002 (1.4MB = 1,441,792 bytes):
# With 44 combos: 1,441,792 / (44+1) / 32 = 999 nodes? Not clean
# With 44 combos + envelope: 1,441,792 / 45 = 32,039 entries
# If 32B each: 32,039 / 32 ≈ 1001 — not clean
# Let me try to read the first few records

print("\nFirst 10 records at 32-byte stride from offset 0:")
for i in range(10):
    off = i * 32
    if off + 32 > sz:
        break
    chunk = data[off:off+32]
    # Try uint32 + 6 float32 + 4 pad
    node = struct.unpack_from('<I', chunk, 0)[0]
    floats = [struct.unpack_from('<f', chunk, 4+j*4)[0] for j in range(6)]
    print(f"  rec={i} node={node} vals={[f'{v:.3f}' for v in floats]}")

print("\nSearching for node 12 integer in POSTP002:")
for i in range(0, min(sz-4, 50000), 4):
    v = struct.unpack_from('<I', data, i)[0]
    if v == 12:
        floats = [struct.unpack_from('<f', data, i+4+j*4)[0] for j in range(6)]
        if any(0.1 < abs(f) < 100000 for f in floats):
            print(f"  Found node=12 at offset 0x{i:x}={i}, next 6 floats: {[f'{v:.3f}' for v in floats]}")
