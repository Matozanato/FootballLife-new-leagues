"""Executa o leitor de regulamentos do FL27 em memória emulada, com o perfil de capacidade da candidata."""
import argparse
import hashlib
from pathlib import Path
import re
import struct

import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_64
from unicorn.x86_const import UC_X86_REG_RAX, UC_X86_REG_RCX, UC_X86_REG_RDX, UC_X86_REG_RIP, UC_X86_REG_RSP

def ensaiar(exe, profile):
    if hashlib.sha256(exe.read_bytes()).hexdigest() != 'b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b':
        raise ValueError('Executável diferente do FL27 de referência')
    pe = pefile.PE(str(exe), fast_load=True)
    base = pe.OPTIONAL_HEADER.ImageBase
    leitor = base + 0x14bb000
    busca = base + 0x14b7fe0
    rotinas = {leitor:bytearray(pe.get_data(leitor-base,165)), busca:bytearray(pe.get_data(busca-base,121))}
    perfil = profile.read_bytes()
    for va, antigo, novo in re.findall(rb'\{va=(0x[\da-fA-F]+),\s*old="([\da-fA-F]+)",\s*new="([\da-fA-F]+)"',perfil):
        for endereco, rotina in rotinas.items():
            inicio = int(va,16)-endereco
            if 0 <= inicio < len(rotina):
                antes, depois = bytes.fromhex(antigo.decode()), bytes.fromhex(novo.decode())
                assert rotina[inicio:inicio+len(antes)]==antes and len(antes)==len(depois)
                rotina[inicio:inicio+len(antes)] = depois

    cpu = Uc(UC_ARCH_X86, UC_MODE_64)
    for endereco, rotina in rotinas.items():
        cpu.mem_map(endereco & ~4095,8192)
        cpu.mem_write(endereco,bytes(rotina))
    bloco, pilha, retorno = 0x30000000, 0x100000, 0x120000
    cpu.mem_map(pilha,8192)
    cpu.mem_map(retorno,4096)
    cpu.mem_write(pilha+4096,struct.pack('<Q',retorno))
    codigo = rotinas[leitor]
    numero = lambda off: struct.unpack_from('<I',codigo,off)[0]
    tabela, total, vazio, modo, capacidade = (numero(i) for i in (0x32,0x72,0x1a,0x26,0x46))
    assert capacidade==2000 and vazio!=tabela

    # O leitor só acessa estas três regiões do bloco de carreira.
    paginas=set()
    for off,tamanho in ((tabela,capacidade*0x314),(total,4),(modo,4),(vazio,2)):
        paginas.update(range((bloco+off)//4096,(bloco+off+tamanho-1)//4096+1))
    for pagina in sorted(paginas):
        cpu.mem_map(pagina*4096,4096)

    def consultar(rid):
        cpu.reg_write(UC_X86_REG_RCX,bloco)
        cpu.reg_write(UC_X86_REG_RDX,rid)
        cpu.reg_write(UC_X86_REG_RSP,pilha+4096)
        cpu.emu_start(leitor,retorno,count=80000)
        assert cpu.reg_read(UC_X86_REG_RIP)==retorno
        return cpu.reg_read(UC_X86_REG_RAX)

    def verificar(registros):
        indices={rid:i for i,rid in enumerate(registros)}
        massa=bytearray(capacidade*0x314)
        for i in range(capacidade):
            struct.pack_into('<H',massa,i*0x314,0xffff)
        for rid,i in indices.items():
            struct.pack_into('<H',massa,i*0x314,rid)
        cpu.mem_write(bloco+tabela,bytes(massa))
        cpu.mem_write(bloco+total,struct.pack('<I',len(indices)))
        for estado in (2,0):
            cpu.mem_write(bloco+modo,struct.pack('<I',estado))
            chaves = tuple(indices) if estado == 0 else tuple(indices)[::137] + (max(indices),)
            for rid in (*chaves, 0, 33333, 65535):
                esperado = bloco+tabela+indices[rid]*0x314 if rid in indices else bloco+vazio
                if consultar(rid)!=esperado:
                    raise AssertionError(f'O leitor nativo não localizou o RID {rid} em modo {estado}')
        print(f'Leitor FL27 com capacidade {capacidade}: {len(indices)} registros conferidos '
              'na busca ordenada e controles na busca linear.')

    for size in (31, capacidade):
        verificar(sorted(set(range(1, size - 5)) | {3072, 4096, 32280, 62464, 63488, 65534}))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable Python assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("profile", type=Path)
    args = parser.parse_args()
    ensaiar(args.executable, args.profile)
