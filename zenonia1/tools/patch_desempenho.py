#!/usr/bin/env python3
"""Patches de desempenho para o libgameDSO.so (arm64) do Zenonia 1 - Rebuild.

Diagnóstico completo em docs/desempenho.md. Resumo: o jogo pede no máximo
23 fps (opção Speed 4) e há dois limitadores de ritmo em série (host e Java),
o que derruba o fps efetivo abaixo do alvo. Este script aplica, sobre uma
cópia da lib extraída do APK:

1. --sem-sleep-host: desliga o clock_nanosleep de pacing do NativeRender do
   wrapper (o pacing do Java, NexusGLThread, continua valendo sozinho).
   Patch: em 0x1bfc88 (vaddr) / 0x1bbc88 (offset no arquivo),
   `b.pl` (540002e5) -> `b` (14000017), pulando o bloco de sleep.

2. --fps-base N: troca a constante de COptionSaveData::ReturnFPS no ELF32
   embutido (fps = speed*5 + base; speed 0..3, exibido como Speed 1..4).
   Original base=8 -> 8/13/18/23 fps. Base=10 -> 10/15/20/25 fps.
   Patch: byte em guest 0x11add6 (adds r0, #base; halfword 0x3008), dentro do ELF embutido
   no offset 0x427d0 da lib.

Uso:
  patch_desempenho.py libgameDSO.so libgameDSO-patched.so [--sem-sleep-host] [--fps-base 10]

Não monta APK; só gera a lib patchada para teste.
"""
import argparse
import struct
import sys

HOST_SLEEP_BRANCH_OFF = 0x1BBC88
HOST_SLEEP_BRANCH_ORIG = bytes.fromhex("e5020054")  # b.pl 0x1bfce4
HOST_SLEEP_BRANCH_NEW = bytes.fromhex("17000014")   # b    0x1bfce4

GUEST_EMBED_OFF = 0x427D0
RETURNFPS_ADDS_OFF = GUEST_EMBED_OFF + 0x11ADD6    # adds r0, #8 (Thumb: 30 08)
RETURNFPS_ADDS_OPCODE = 0x30


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("entrada")
    ap.add_argument("saida")
    ap.add_argument("--sem-sleep-host", action="store_true",
                    help="desliga o sleep de pacing do wrapper (fica só o do Java)")
    ap.add_argument("--fps-base", type=int, default=None,
                    help="nova base do ReturnFPS (8=original/23fps max, 10=25fps max)")
    args = ap.parse_args()

    data = bytearray(open(args.entrada, "rb").read())

    if args.sem_sleep_host:
        atual = bytes(data[HOST_SLEEP_BRANCH_OFF:HOST_SLEEP_BRANCH_OFF + 4])
        if atual != HOST_SLEEP_BRANCH_ORIG:
            print(f"ERRO: bytes inesperados no branch de sleep: {atual.hex()}")
            return 1
        data[HOST_SLEEP_BRANCH_OFF:HOST_SLEEP_BRANCH_OFF + 4] = HOST_SLEEP_BRANCH_NEW
        print("patch: sleep de pacing do host desligado")

    if args.fps_base is not None:
        if not 1 <= args.fps_base <= 60:
            print("ERRO: --fps-base fora de 1..60")
            return 1
        imm, op = data[RETURNFPS_ADDS_OFF], data[RETURNFPS_ADDS_OFF + 1]
        if op != RETURNFPS_ADDS_OPCODE:
            print(f"ERRO: opcode inesperado em ReturnFPS: {imm:02x} {op:02x}")
            return 1
        print(f"patch: ReturnFPS base {imm} -> {args.fps_base} "
              f"(Speed 4: {3 * 5 + imm} -> {3 * 5 + args.fps_base} fps)")
        data[RETURNFPS_ADDS_OFF] = args.fps_base

    open(args.saida, "wb").write(data)
    print(f"ok: {args.saida} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
