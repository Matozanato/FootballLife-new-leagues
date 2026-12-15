"""Reconstruct project-specific replacement instructions for the pinned FL27 build."""
from keystone import Ks, KS_ARCH_X86, KS_MODE_64


def project_fields():
    engine = Ks(KS_ARCH_X86, KS_MODE_64)

    def assemble(text):
        return bytes(engine.asm(text)[0])

    # Full match keys in the result strip. The caller fills in the handler,
    # drawing and cleanup destinations before the card is displayed.
    strip = assemble("""
        mov rcx, r14
        lea rdx, [rsp+72]
        mov r8d, [rsp+64]
        movabs rax, 0
        call rax
        cmp eax, -1
        je cleanup
        mov edx, eax
        jmp qword ptr [rip]
        .quad 0
        cleanup:
        jmp qword ptr [rip]
        .quad 0
    """)
    # These are layout checks for the expanded profile.
    nine = assemble("jmp 0x230f70c5") + assemble("nop") * 8
    tables = assemble("cmp eax, 3600")
    # Zero is the neutral result for an empty squad.
    size_a = assemble("mov rbx,[rbp-9]; test ebx,ebx; je empty; div ebx; jmp done; empty: xor eax,eax; done:")
    size_b = assemble("imul eax,ebp,100; test r8d,r8d; je empty; div r8d; jmp done; empty: xor eax,eax; done:")
    panel_a = assemble("mov ecx,[rbp]; nop")
    panel_b = assemble("mov ecx,[r14]; nop")
    window = assemble("cmp r9d,3; ja end; cmp cl,0xf2; je end; mov [rbp+rdx*4-64],ecx; inc edx; end:")
    # The tier and region tests are bound to the edition at runtime.
    access = assemble("""
        push rbx
        sub rsp,32
        mov rbx,rcx
        call after_tier
        after_tier:
        test eax,eax
        jnz done
        mov rcx,rbx
        call done
        done:
        add rsp,32
        pop rbx
        ret
    """)
    return dict(strip=strip, nine=nine, tables=tables, size_a=size_a, size_b=size_b,
                panel_a=panel_a, panel_b=panel_b, window=window, access=access)
