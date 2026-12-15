"""HOM-01-27: fl26match.dll (93243272, o do 0.4.1b) com o alocador ciente de gemeos.

Com FIRST 65536 o m_alloc (rva 0x2370, ramo padrao 0x252f) entrega primeiro [65536, cap) e depois
[0, 65536). Os ids das rodadas sao palavras de 16 bits: a linha alta H = L + 65536 so e alcancada
pela palavra L (resgate do m_lookup) enquanto a linha baixa L esta livre. Uma linha alta tomada com
a baixa viva nasce sombreada: ko_match(L) devolve a baixa (HOM-01-27, cor-0127-t, ids 4246-4248).

Ordem nova, so no ramo padrao (twins desligado), primeira livre de cada passo:
  1. alta H com a gemea baixa livre                 (FIRST como antes)
  2. baixa L qualquer                               (o wrap de antes, sem mudanca)
  3. alta H com a gemea viva                        (ultimo recurso: a capacidade continua 131.000)
Preferir baixas com a gemea alta livre custaria 2x por pedido com o bloco alto cheio (teste_alocador.c)
e nao e preciso aqui. Contadores do DLL: 1 e 3 em handed out; 2 em handed out + wrap (0x2643).

uso: python fl26match_gemeos.py <entrada.dll> <saida.dll>
"""
import hashlib, sys, os
if not __debug__: raise SystemExit("Run with assertions enabled")
import pefile, keystone

SHA_IN = "9324327262a50a5f10b96048ddfde9eae81914463bfd87cdf577179775856e8f"
# rva -> comprimento e hash das instruções
SITES = {0x2584: (6, "1d6d58252325a16cd928cd000c0cac49864c2b9e951358006945052b65d1610a"), 0x262d: (6, "00a50a14c5ff89907973ef5b9d9a38cfa15670de3b6b737ed9a97bb2762aff7c")}
G_OFF, G_CAP, G_FIRST, G_ALLOC, G_FULL = 0x1190c4, 0x1190c8, 0x1190e8, 0x1190fc, 0x119100
CAVE = 0x12e50                  # folga 0xcc do .text (VirtualSize 0x11e46, bruto 0x12000)
TEXT_END = 0x13000

CAVE_ASM = f"""
alta:                               ; passo 1 -- substitui cmp/jne em 0x2584 (rax = linha, edx = indice)
  cmp word ptr [rax], 0xffff
  jne alta_pula
  cmp edx, 0x10000
  jb alta_toma
  cmp word ptr [rax - 0x2540000], 0xffff
  jne alta_pula
alta_toma:
  jmp {0x258a:#x}
alta_pula:
  jmp {0x2570:#x}

baixa_fim:                          ; substitui je 0x2746 em 0x262d: a varredura baixa acabou sem livre
alta_qq:                            ; passo 4
  mov r8d, dword ptr [rip + {G_CAP:#x} - $ - 0]
  mov r9d, dword ptr [rip + {G_FIRST:#x} - $ - 0]
  cmp r9d, r8d
  jae cheia
  mov eax, dword ptr [rip + {G_OFF:#x} - $ - 0]
  add rax, rcx
  mov r10d, r9d
  imul r10, r10, 0x254
  add rax, r10
q_laco:
  cmp r9w, 0xffff
  je q_prox
  cmp word ptr [rax], 0xffff
  jne q_prox
  mov dword ptr [rax], r9d
  lea rdx, [rip + {G_ALLOC:#x} - $ - 0]
  jmp {0x2748:#x}
q_prox:
  inc r9d
  add rax, 0x254
  cmp r9d, r8d
  jb q_laco
cheia:
  lea rdx, [rip + {G_FULL:#x} - $ - 0]
  jmp {0x2746:#x}
"""


def assemble(src, addr):
    """keystone sem '$' confiavel em rip-relativo: monta linha a linha com o endereco certo"""
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_64)
    # 1a passada: rotulos (tamanhos com alvos provisorios -> rel32 sempre; repete ate estabilizar)
    lines = [l.split(";")[0].strip() for l in src.splitlines()]
    lines = [l for l in lines if l]
    labels = {}
    for _ in range(4):
        pc, out = addr, []
        for l in lines:
            if l.endswith(":"):
                labels[l[:-1]] = pc
                continue
            code = _one(ks, l, pc, labels)
            out.append((pc, l, code))
            pc += len(code)
    return b"".join(c for _, _, c in out), labels, out


def _one(ks, line, pc, labels):
    import re
    l = line
    # rip + ABS - $ - 0 -> deslocamento resolvido pelo keystone com endereco: usa [rip + (ABS - fim)]; monta 2x
    m = re.search(r"\[rip \+ (0x[0-9a-f]+) - \$ - 0\]", l)
    toks = l.split()
    if toks[0] in ("jmp", "jb", "jne", "je", "jae", "jnz") and toks[1] in labels:
        l = "%s %#x" % (toks[0], labels[toks[1]])
    elif toks[0] in ("jmp", "jb", "jne", "je", "jae", "jnz") and not toks[1].startswith("0x"):
        l = "%s %#x" % (toks[0], pc + 0x1000)    # provisorio, rel32
    if m:
        target = int(m.group(1), 16)
        trial = l.replace(m.group(0), "[rip + 0x7fffffff]")
        enc, _ = ks.asm(trial, pc)
        n = len(enc)
        d = target - (pc + n)
        l = l.replace(m.group(0), "[rip + %#x]" % d if d >= 0 else "[rip - %#x]" % -d)
        enc, _ = ks.asm(l, pc)
        assert len(enc) == n, (line, n, len(enc))
        return bytes(enc)
    if toks[0] in ("jmp", "jb", "jne", "je", "jae", "jnz"):
        # forca rel32 para o tamanho nao mudar entre passadas
        tgt = int(l.split()[1], 16)
        op = {"jmp": b"\xe9", "jb": b"\x0f\x82", "jne": b"\x0f\x85", "je": b"\x0f\x84", "jae": b"\x0f\x83", "jnz": b"\x0f\x85"}[toks[0]]
        n = len(op) + 4
        return op + ((tgt - (pc + n)) & 0xffffffff).to_bytes(4, "little")
    enc, _ = ks.asm(l, pc)
    return bytes(enc)


def jmp_to(src, dst, n):
    rel = (dst - (src + 5)) & 0xffffffff
    return b"\xe9" + rel.to_bytes(4, "little") + b"\x90" * (n - 5)


def build(dll_in, dll_out):
    data = bytearray(open(dll_in, "rb").read())
    if hashlib.sha256(data).hexdigest() != SHA_IN:
        raise SystemExit("entrada nao e o fl26match.dll 93243272 (0.4.1b)")
    pe = pefile.PE(data=bytes(data))
    text = pe.sections[0]
    assert text.Name.startswith(b".text") and text.VirtualAddress == 0x1000
    off = lambda rva: rva - text.VirtualAddress + text.PointerToRawData
    for rva, hx in SITES.items():
        assert hashlib.sha256(data[off(rva):off(rva) + hx[0]]).hexdigest() == hx[1], hex(rva)
    code, labels, _ = assemble(CAVE_ASM, CAVE)
    assert CAVE + len(code) <= TEXT_END, len(code)
    assert set(data[off(CAVE):off(CAVE) + len(code)]) == {0xcc}
    data[off(CAVE):off(CAVE) + len(code)] = code
    for rva, lab in ((0x2584, "alta"), (0x262d, "baixa_fim")):
        n = SITES[rva][0]
        if rva == 0x262d:   # je condicional (fim da varredura baixa), nao jmp
            data[off(rva):off(rva) + 6] = b"\x0f\x84" + ((labels[lab] - (rva + 6)) & 0xffffffff).to_bytes(4, "little")
        else:
            data[off(rva):off(rva) + n] = jmp_to(rva, labels[lab], n)
    # VirtualSize do .text cobre a caverna
    vs_off = text.get_file_offset() + 8
    data[vs_off:vs_off + 4] = (0x12000).to_bytes(4, "little")
    open(dll_out, "xb").write(data)
    return labels, len(code)


if __name__ == "__main__":
    labels, n = build(sys.argv[1], sys.argv[2])
    print("caverna %d bytes em %#x; rotulos %s" % (n, CAVE, {k: hex(v) for k, v in labels.items()}))
    print("sha256", hashlib.sha256(open(sys.argv[2], "rb").read()).hexdigest())
