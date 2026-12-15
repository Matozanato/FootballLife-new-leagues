"""HOM-BILH-1212-02: POST_FNS do upstream 0.5.0 (ed095ed) portado por patch sobre o fl26match.dll instalado
(407e9731 = 0.4.1b a73a888 + HOM-01-27). O fonte a73a888 nao refaz o DLL byte a byte (zig 0.15.2 gera outro
binario), por isso o caminho e o mesmo do HOM-01-27: patch do binario com keystone.

Causa: 0x1412fd680 (UpdatePostMatchThread / UpdateDayEndThread) le a palavra do id da partida corrente no
contexto (0x1412fd8fc, ctx+8 tem so 16 bits) e a passa aos tratadores pos-jogo da ML: 0x14133dfc0 (bilheteria
e dinheiro: lookup em 0x14133e00b, mais fundo 0x141567540 / 0x141510f00 / 0x141568bb0), 0x14132add0
(0x14132ae80), 0x1413365d0 (0x1413366ec). Com a partida do usuario alta (id >= 65536) e a gemea baixa viva,
o m_lookup so devolvia a alta nos 4 lookups proprios da funcao (CUR_SITES); os outros recebiam a gemea baixa,
partida de outra competicao: a linha da bilheteria ganhava o regulamento da gemea (outra liga no
lugar da ativa) e o resto do pos-jogo lia a partida errada.

Correcao (a do upstream, mesmas regras): um lookup da palavra baixa da partida corrente (g_cur == id + 0x10000)
com um quadro de 0x1412fd680 [0x12fd680, 0x12fe5d0) na pilha e a partida corrente, salvo quando a gemea baixa
e jogada no MESMO dia (o passe de fim de dia simula as outras partidas do dia: ai fica a baixa).
  - ctx_site (+0x5e60): marca [rbp] (folga de 8 B do quadro) quando um quadro cai na faixa POST; no fim do laco
    sem quadro de CTX_FNS devolve 2 (so POST) em vez de 0. CTX_FNS continua devolvendo 1 como antes.
  - m_lookup (+0x2c0f): 1 = como antes; 2 = a alta se as datas (+8) diferem; 0 = como antes.
Diferenca do upstream: 6 quadros (o tamanho do buffer do ctx_site), nao 8; a cadeia mais funda vista
(0x14151502c) poe 0x1412fe2cd no 6o quadro. Contagem: soma em "its low word looked up from the context".

uso: python fl26match_post.py <entrada 407e9731.dll> <saida.dll>
"""
import hashlib, sys
if not __debug__: raise SystemExit("Run with assertions enabled")
import pefile, keystone

SHA_IN = "407e97314610c85e03a403fe27e8c941a39738b596ba48df7eb18f99d2ddf8e7"
POST_B, POST_E = 0x12fd680, 0x12fe5d0          # rva do exe: 0x1412fd680, uma entrada de .pdata
CAVE = 0x12ef0                                  # folga 0xcc do .text depois da cave do HOM-01-27 (ate 0x12eec)
TEXT_END = 0x13000
# rva -> (comprimento e hash das instruções, rotulo da cave) ; cada sitio vira jmp rel32 + nops
SITES = {
    0x5e6d: ((7, "72a0df9df0e5f7a3e2bbe6f55ac5968e740e2ee436a74908acfe368e96c48c83"), "ini"),              # xorps xmm0,xmm0; movaps [rbp-0x10],xmm0
    0x5ee0: ((9, "34c120f84fdc340eec074f378e9b66c5deebc07dd54bd0098561d1d9ab10e829"), "quadro"),       # sub r10d,ecx; mov r11d,0x74
    0x5ec0: ((9, "76de9bec4ca13e51cc43c257c18629325cd46eefad3ea2168cf721241920de17"), "prox"),         # add r8,1; cmp r8,rax; je 0x5f21
    0x2c0f: ((12, "49464bd4da11d5ad91a319435ec164f78c02a03edcc8a2dca7e496d93fed44de"), "decide"), # mov rdx,r15; mov ecx,eax; mov rax,rbx; test ecx,ecx; je 0x2c30
}
CAVE_ASM = f"""
ini:
  mov byte ptr [rbp], 0
  xorps xmm0, xmm0
  movaps xmmword ptr [rbp - 0x10], xmm0
  jmp 0x5e74
quadro:
  sub r10d, ecx
  cmp r10d, {POST_B:#x}
  jb quadro_ctx
  cmp r10d, {POST_E:#x}
  jae quadro_ctx
  mov byte ptr [rbp], 1
quadro_ctx:
  mov r11d, 0x74
  jmp 0x5ee9
prox:
  add r8, 1
  cmp r8, rax
  je prox_fim
  jmp 0x5ec9
prox_fim:
  movzx esi, byte ptr [rbp]
  add esi, esi
  jmp 0x5f23
decide:
  mov rdx, r15
  mov ecx, eax
  mov rax, rbx
  test ecx, ecx
  je 0x2c30
  cmp ecx, 1
  je 0x2c1b
  mov ecx, dword ptr [rbx + 8]
  cmp ecx, dword ptr [rdi + 8]
  je 0x2c30
  jmp 0x2c1b
"""
JCC = {"jmp": b"\xe9", "je": b"\x0f\x84", "jne": b"\x0f\x85", "jb": b"\x0f\x82", "jae": b"\x0f\x83"}


def assemble(src, addr):
    """rotulos locais; saltos sempre rel32 (tamanho fixo entre passadas)"""
    ks = keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_64)
    lines = [l.split(";")[0].strip() for l in src.splitlines()]
    lines = [l for l in lines if l]
    labels = {}
    for _ in range(3):
        pc, out = addr, []
        for l in lines:
            if l.endswith(":"):
                labels[l[:-1]] = pc
                continue
            op, _, arg = l.partition(" ")
            if op in JCC:
                tgt = labels.get(arg, pc) if not arg.startswith("0x") else int(arg, 16)
                n = len(JCC[op]) + 4
                code = JCC[op] + ((tgt - (pc + n)) & 0xffffffff).to_bytes(4, "little")
            else:
                code = bytes(ks.asm(l, pc)[0])
            out.append(code)
            pc += len(code)
    return b"".join(out), labels


def build(dll_in, dll_out):
    data = bytearray(open(dll_in, "rb").read())
    if hashlib.sha256(data).hexdigest() != SHA_IN:
        raise SystemExit("entrada nao e o fl26match.dll 407e9731 (0.4.1b + HOM-01-27)")
    pe = pefile.PE(data=bytes(data))
    text = pe.sections[0]
    assert text.Name.startswith(b".text") and text.VirtualAddress == 0x1000
    off = lambda rva: rva - text.VirtualAddress + text.PointerToRawData
    for rva, (hx, _) in SITES.items():
        assert hashlib.sha256(data[off(rva):off(rva) + hx[0]]).hexdigest() == hx[1], hex(rva)
    code, labels = assemble(CAVE_ASM, CAVE)
    assert CAVE + len(code) <= TEXT_END, len(code)
    assert set(data[off(CAVE):off(CAVE) + len(code)]) == {0xcc}
    data[off(CAVE):off(CAVE) + len(code)] = code
    for rva, (hx, lab) in SITES.items():
        n = hx[0]
        rel = (labels[lab] - (rva + 5)) & 0xffffffff
        data[off(rva):off(rva) + n] = b"\xe9" + rel.to_bytes(4, "little") + b"\x90" * (n - 5)
    pe = pefile.PE(data=bytes(data))
    pe.OPTIONAL_HEADER.CheckSum = pe.generate_checksum()
    out = pe.write()
    open(dll_out, "xb").write(out)
    print(f"cave {CAVE:#x}..{CAVE + len(code):#x} ({len(code)} B), sitios {', '.join(hex(r) for r in SITES)}")
    print(dll_out, hashlib.sha256(out).hexdigest())


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
