"""Pack a Vita ELF into an eboot.bin that rePatch loads. Format follows vitasdk/vita-toolchain (src/vita-make-fself/vita-make-fself.c)."""
import hashlib,struct,zlib

DIGEST_CONST = bytes([
    0x62, 0x7C, 0xB1, 0x80, 0x8A, 0xB9, 0x38, 0xE3, 0x2C, 0x8C,
    0x09, 0x17, 0x08, 0x72, 0x6A, 0x57, 0x9E, 0x25, 0x86, 0xE4,
])

def make_fself(elf_bytes: bytes, orig_eboot: bytes | None = None, compressed: bool = True) -> bytes:
    """Pack a Vita ELF into a decrypted FSELF eboot.bin (exact port of vita-make-fself.c)."""
    ehdr_fmt = '<16sHHIIIIIHHHHHH'
    (e_ident, e_type, e_machine, e_version, e_entry, e_phoff, e_shoff, e_flags,
     e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx) = struct.unpack_from(ehdr_fmt, elf_bytes, 0)
    assert e_ident[:4] == b'\x7fELF', 'Not an ELF file'

    elf_digest = hashlib.sha256(elf_bytes).digest()

    HEADER_LEN = 0x1000
    SCE_HDR_SZ = 0x80
    APPINFO_SZ = 0x20
    EHDR_SZ = 0x34
    PHDR_SZ = 0x20
    SINFO_SZ = 0x20
    SCEVER_SZ = 0x10
    C4_SZ, C5_SZ, C6_SZ, C7_SZ = 0x50, 0x110, 0x110, 0x50

    appinfo_off = 0x80
    elf_off = SCE_HDR_SZ + APPINFO_SZ  # 0xA0
    phdr_off = (elf_off + EHDR_SZ + 0xF) & ~0xF  # 0xE0
    sec_info_off = phdr_off + PHDR_SZ * e_phnum
    scever_off = sec_info_off + SINFO_SZ * e_phnum
    cinfo_off = scever_off + SCEVER_SZ
    cinfo_sz = C4_SZ + C5_SZ + C6_SZ + C7_SZ

    out = bytearray(HEADER_LEN)

    # Preserve retail SCE_appinfo (authid, vendor_id, self_type, version) if orig_eboot is provided
    if orig_eboot and orig_eboot[:4] == b'SCE\x00':
        orig_app_off, = struct.unpack_from('<Q', orig_eboot, 0x38)
        appinfo = orig_eboot[orig_app_off:orig_app_off + APPINFO_SZ]
    else:
        appinfo = struct.pack('<QIIQQ', 0x2F00000000000001, 0, 8, 0x1000000000000, 0)
    out[appinfo_off:appinfo_off + APPINFO_SZ] = appinfo

    # ELF header inside SELF
    my_ehdr = struct.pack(
        ehdr_fmt, b'\x7fELF\x01\x01\x01' + b'\x00' * 9,
        e_type, 0x28, 1, e_entry, 0x34, 0, 0x05000000,
        0x34, 0x20, e_phnum, 0, 0, 0,
    )
    out[elf_off:elf_off + EHDR_SZ] = my_ehdr

    # Program headers + segment data
    phdrs = []
    for i in range(e_phnum):
        ph = list(struct.unpack_from('<IIIIIIII', elf_bytes, e_phoff + i * e_phentsize))
        if ph[7] > 0x1000:
            ph[7] = 0x1000
        phdrs.append(ph)
        struct.pack_into('<IIIIIIII', out, phdr_off + i * PHDR_SZ, *ph)

    # SCE_version
    struct.pack_into('<IIII', out, scever_off, 1, 0, 16, 0)

    # Control infos 4, 5, 6, 7
    c4 = struct.pack('<IIII20s32sIQ', 4, C4_SZ, 1, 0, DIGEST_CONST, elf_digest, 0, 0)
    c5 = struct.pack('<IIII', 5, C5_SZ, 1, 0) + b'\x00' * 0x100
    c6 = struct.pack('<IIII', 6, C6_SZ, 1, 0) + struct.pack('<I', 1) + b'\x00' * (0x100 - 4)
    c7 = struct.pack('<IIII', 7, C7_SZ, 0, 0) + b'\x00' * 0x40
    out[cinfo_off:cinfo_off + cinfo_sz] = c4 + c5 + c6 + c7

    # Append segments starting at 0x1000
    for i, ph in enumerate(phdrs):
        p_offset, p_filesz = ph[1], ph[4]
        seg_raw = elf_bytes[p_offset:p_offset + p_filesz]
        seg_off = len(out)
        if compressed:
            payload = zlib.compress(seg_raw, 9)
            comp = 2
        else:
            payload = seg_raw
            comp = 1
        pad4 = ((len(payload) + 3) & ~3) - len(payload)
        out.extend(payload)
        out.extend(b'\x00' * pad4)
        seg_len = len(payload) + pad4
        struct.pack_into('<QQQQ', out, sec_info_off + i * SINFO_SZ, seg_off, seg_len, comp, 2)
        if i + 1 != e_phnum:
            pad16 = (0x10 - (len(out) & 0xF)) & 0xF
            out.extend(b'\x00' * pad16)

    # Final SCE_header
    sce_hdr = struct.pack(
        '<IIHHIQQQQQQQQQQQQQQ',
        0x00454353, 3, 0xC0, 1, 0x600,
        HEADER_LEN, len(elf_bytes), len(out), 0, 4,
        appinfo_off, elf_off, phdr_off, 0, sec_info_off,
        scever_off, cinfo_off, cinfo_sz, 0,
    )
    assert len(sce_hdr) == SCE_HDR_SZ
    out[0:SCE_HDR_SZ] = sce_hdr
    return bytes(out)
