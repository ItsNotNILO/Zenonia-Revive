#!/usr/bin/env python3
"""Host prototype: load Zenonia 2 1.0.5 ARM32 ELF in Unicorn and call JNI entries.

This validates the loader design (segments, relocations, import trampolines,
fake JNIEnv/JavaVM) before porting the same architecture to the arm64 APK.
"""
import os
import struct
import sys
import zipfile
from elftools.elf.elffile import ELFFile
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_HOOK_CODE, UcError
from unicorn.arm_const import (
    UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
    UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_PC,
)

BASE = 0x40000000
MEM_SIZE = 0x04000000          # 64 MiB guest space
HEAP = BASE + 0x02000000
STACK_TOP = BASE + 0x03F00000
TRAMP = BASE + 0x03000000      # import trampolines, 16 bytes each
JNI_TRAMP = BASE + 0x03100000  # JNIEnv vtable trampolines
VM_TRAMP = BASE + 0x03200000   # JavaVM vtable trampolines
ENV_PTR = BASE + 0x03300000
VM_PTR = BASE + 0x03301000
RETURN_SENTINEL = 0xDEAD0000

R_ARM_ABS32 = 2
R_ARM_GLOB_DAT = 21
R_ARM_JUMP_SLOT = 22
R_ARM_RELATIVE = 23


class Guest:
    def __init__(self, path):
        self.data = open(path, 'rb').read()
        self.elf = ELFFile(open(path, 'rb'))
        self.uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
        self.uc.mem_map(BASE, MEM_SIZE)
        self.heap_ptr = HEAP
        self.imports = {}       # trampoline addr -> name
        self.import_addr = {}   # name -> trampoline addr
        self.symbols = {}
        self.calls = []
        apk = os.environ.get(
            'ZENONIA2_APK',
            os.path.expanduser('~/workspace/user/files/zenonia2-1-0-5_0_2ni9.apk'))
        self.apk = zipfile.ZipFile(apk) if os.path.exists(apk) else None
        self.jni_strings = {}
        self.jni_bytes = {}
        self.jni_methods = {}
        self.jni_next = 0x60010000
        self._load_segments()
        self._collect_symbols()
        self._relocate()
        self._setup_jni()
        self.uc.hook_add(UC_HOOK_CODE, self._hook_code)

    # ---------- loading ----------
    def _load_segments(self):
        for seg in self.elf.iter_segments():
            if seg['p_type'] != 'PT_LOAD':
                continue
            off, vaddr = seg['p_offset'], seg['p_vaddr']
            filesz = seg['p_filesz']
            self.uc.mem_write(BASE + vaddr, self.data[off:off + filesz])

    def _collect_symbols(self):
        dynsym = self.elf.get_section_by_name('.dynsym')
        for sym in dynsym.iter_symbols():
            if sym.name:
                self.symbols[sym.name] = sym

    def _trampoline_for(self, name):
        if name not in self.import_addr:
            addr = TRAMP + 16 * len(self.import_addr)
            self.import_addr[name] = addr
            self.imports[addr] = name
            # bx lr placeholder; the code hook intercepts before execution
            self.uc.mem_write(addr, struct.pack('<I', 0xE12FFF1E))
        return self.import_addr[name]

    def _symbol_value(self, sym):
        if sym['st_shndx'] == 'SHN_UNDEF':
            if sym['st_info']['type'] == 'STT_OBJECT':
                # e.g. __stack_chk_guard: give it a writable guest word
                addr = self._trampoline_for(sym.name)
                self.uc.mem_write(addr, struct.pack('<I', 0xC0FFEE11))
                return addr
            return self._trampoline_for(sym.name)
        return BASE + sym['st_value']

    def _relocate(self):
        dynsym = self.elf.get_section_by_name('.dynsym')
        for sec_name in ('.rel.dyn', '.rel.plt'):
            sec = self.elf.get_section_by_name(sec_name)
            if sec is None:
                continue
            for rel in sec.iter_relocations():
                rtype = rel['r_info_type']
                offset = BASE + rel['r_offset']
                current = struct.unpack('<I', self.uc.mem_read(offset, 4))[0]
                if rtype == R_ARM_RELATIVE:
                    value = BASE + current
                elif rtype in (R_ARM_ABS32, R_ARM_GLOB_DAT, R_ARM_JUMP_SLOT):
                    sym = dynsym.get_symbol(rel['r_info_sym'])
                    value = self._symbol_value(sym)
                    if rtype == R_ARM_ABS32:
                        value += current
                else:
                    raise ValueError(f'relocation type {rtype} not supported')
                self.uc.mem_write(offset, struct.pack('<I', value & 0xFFFFFFFF))

    def _setup_jni(self):
        # JNIEnv: *ENV_PTR = vtable; vtable[i] = JNI_TRAMP + i*16
        env_table = BASE + 0x03302000
        vm_table = BASE + 0x03303000
        for i in range(240):
            self.uc.mem_write(JNI_TRAMP + i * 16, struct.pack('<I', 0xE12FFF1E))
            self.uc.mem_write(env_table + i * 4, struct.pack('<I', JNI_TRAMP + i * 16))
        for i in range(16):
            self.uc.mem_write(VM_TRAMP + i * 16, struct.pack('<I', 0xE12FFF1E))
            self.uc.mem_write(vm_table + i * 4, struct.pack('<I', VM_TRAMP + i * 16))
        self.uc.mem_write(ENV_PTR, struct.pack('<I', env_table))
        self.uc.mem_write(VM_PTR, struct.pack('<I', vm_table))

    # ---------- guest helpers ----------
    def read_cstr(self, addr, limit=512):
        if not (BASE <= addr < BASE + MEM_SIZE):
            return f'<bad ptr {addr:#x}>'
        out = bytearray()
        while len(out) < limit:
            b = self.uc.mem_read(addr + len(out), 1)[0]
            if b == 0:
                break
            out.append(b)
        return out.decode('utf-8', 'replace')

    def malloc(self, size):
        size = (size + 15) & ~15
        addr = self.heap_ptr
        self.heap_ptr += max(size, 16)
        return addr

    def regs(self):
        return [self.uc.reg_read(r) for r in
                (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)]

    def set_r0(self, value):
        self.uc.reg_write(UC_ARM_REG_R0, value & 0xFFFFFFFF)

    # ---------- import / JNI handling ----------
    def _hook_code(self, uc, address, size, user_data):
        if TRAMP <= address < TRAMP + 0x10000 and address in self.imports:
            self._handle_import(self.imports[address])
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
        elif JNI_TRAMP <= address < JNI_TRAMP + 240 * 16:
            index = (address - JNI_TRAMP) // 16
            self._handle_jni(index)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))
        elif VM_TRAMP <= address < VM_TRAMP + 16 * 16:
            index = (address - VM_TRAMP) // 16
            self._handle_vm(index)
            uc.reg_write(UC_ARM_REG_PC, uc.reg_read(UC_ARM_REG_LR))

    def _handle_vm(self, index):
        r0, r1, r2, r3 = self.regs()
        self.calls.append(f'JavaVM[{index}]')
        if index in (4, 6, 7):  # AttachCurrentThread / GetEnv / AttachAsDaemon
            self.uc.mem_write(r1, struct.pack('<I', ENV_PTR))
            self.set_r0(0)  # JNI_OK
        else:
            self.set_r0(0)

    def _jni_handle(self):
        self.jni_next += 0x10
        return self.jni_next

    def _asset_bytes(self, path):
        if self.apk is None:
            return None
        for candidate in (f'assets/{path}', path):
            try:
                return self.apk.read(candidate)
            except KeyError:
                pass
        return None

    def _call_java(self, method_addr, va_addr):
        name, sig = self.jni_methods.get(method_addr, ('?', '?'))
        args = [struct.unpack('<I', self.uc.mem_read(va_addr + 4 * i, 4))[0]
                for i in range(4)] if va_addr else [0, 0, 0, 0]
        detail = f'{name}{sig}'
        result = 0
        if name == 'isAssetExist':
            path = self.jni_strings.get(args[0], '?')
            data = self._asset_bytes(path)
            result = len(data) if data is not None else 0
            detail += f' {path} -> {result}'
        elif name in ('readAssete', 'loadFile'):
            path = self.jni_strings.get(args[0], '?')
            data = self._asset_bytes(path)
            if data is None:
                result = 0
                detail += f' {path} -> null'
            else:
                # Dalvik-era code treats jbyteArray as a raw pointer and
                # reads the payload at +0x10 (array header). Mirror that.
                result = self.malloc(16 + len(data))
                self.uc.mem_write(result + 16, data)
                self.jni_bytes[result] = data
                detail += f' {path} -> {len(data)} bytes'
        elif name == 'getPhoneModel':
            data = b'POCO F6\0'
            result = self.malloc(16 + len(data))
            self.uc.mem_write(result + 16, data)
            self.jni_bytes[result] = data
        elif name in ('getPhoneNumber', 'getVersion', 'getLanguage', 'getCountry'):
            result = self._jni_handle()
            self.jni_strings[result] = {
                'getVersion': '1.0.5', 'getLanguage': 'pt',
                'getCountry': 'BR'}.get(name, '')
        else:
            detail += ' args=' + ','.join(hex(a) for a in args)
        self.calls.append(f'Java {detail}')
        return result

    def _handle_jni(self, index):
        r0, r1, r2, r3 = self.regs()
        sp = self.uc.reg_read(UC_ARM_REG_SP)
        stack0 = struct.unpack('<I', self.uc.mem_read(sp, 4))[0]
        names = {6: 'FindClass', 21: 'NewGlobalRef', 33: 'GetMethodID',
                 35: 'CallObjectMethodV', 50: 'CallVoidMethodV',
                 65: 'CallIntMethodV', 113: 'GetStaticMethodID',
                 115: 'CallStaticObjectMethodV', 130: 'CallStaticIntMethodV',
                 142: 'CallStaticVoidMethodV', 167: 'NewStringUTF',
                 169: 'GetStringUTFChars', 170: 'ReleaseStringUTFChars',
                 171: 'GetArrayLength', 176: 'NewByteArray',
                 184: 'GetByteArrayElements', 193: 'ReleaseByteArrayElements',
                 208: 'SetByteArrayRegion', 215: 'RegisterNatives',
                 219: 'GetJavaVM'}
        name = names.get(index, f'JNIEnv[{index}]')
        detail = ''
        if index == 6:
            detail = self.read_cstr(r1)
            self.set_r0(0x60001000)
        elif index == 21:
            self.set_r0(r1)
        elif index in (33, 113):
            method = self._jni_handle()
            self.jni_methods[method] = (self.read_cstr(r2), self.read_cstr(r3))
            detail = f'{self.read_cstr(r2)}{self.read_cstr(r3)}'
            self.set_r0(method)
        elif index in (115, 130, 142):
            # (env, class, methodID, va_list)
            self.set_r0(self._call_java(r2, r3))
            return
        elif index in (35, 50, 65):
            # (env, object, methodID, va_list)
            self.set_r0(self._call_java(r2, r3))
            return
        elif index == 167:
            handle = self._jni_handle()
            self.jni_strings[handle] = self.read_cstr(r1)
            detail = self.jni_strings[handle]
            self.set_r0(handle)
        elif index == 169:
            text = self.jni_strings.get(r1, '')
            addr = self.malloc(len(text) + 1)
            self.uc.mem_write(addr, text.encode() + b'\0')
            self.set_r0(addr)
        elif index == 171:
            self.set_r0(len(self.jni_bytes.get(r1, b'')))
        elif index == 176:
            handle = self._jni_handle()
            self.jni_bytes[handle] = bytes(r1)
            self.set_r0(handle)
        elif index == 184:
            data = self.jni_bytes.get(r1, b'')
            addr = self.malloc(max(len(data), 1))
            if data:
                self.uc.mem_write(addr, data)
            detail = f'{len(data)} bytes -> {addr:#x}'
            self.set_r0(addr)
        elif index == 208:
            # SetByteArrayRegion(env, array, start, len, buf)
            data = bytes(self.uc.mem_read(stack0, r3))
            old = bytearray(self.jni_bytes.get(r1, b''))
            old[r2:r2 + r3] = data
            self.jni_bytes[r1] = bytes(old)
            self.set_r0(0)
        elif index == 219:
            self.uc.mem_write(r1, struct.pack('<I', VM_PTR))
            self.set_r0(0)
        else:
            self.set_r0(0)
        self.calls.append(f'JNI {name} {detail}'.strip())

    def _handle_import(self, name):
        r0, r1, r2, r3 = self.regs()
        sp = self.uc.reg_read(UC_ARM_REG_SP)
        stack = [struct.unpack('<I', self.uc.mem_read(sp + 4 * i, 4))[0]
                 for i in range(8)]
        args = [r0, r1, r2, r3] + stack
        result = 0
        detail = ''
        if name == 'malloc':
            result = self.malloc(r0)
            detail = f'{r0} -> {result:#x}'
        elif name in ('free',):
            detail = f'{r0:#x}'
        elif name in ('memcpy', 'memmove'):
            detail = f'dst={r0:#x} src={r1:#x} n={r2}'
            if not (BASE <= r1 < BASE + MEM_SIZE and BASE <= r0 < BASE + MEM_SIZE):
                self.calls.append(f'import {name} {detail} INVALID')
                self.set_r0(r0)
                return
            data = bytes(self.uc.mem_read(r1, r2))
            self.uc.mem_write(r0, data)
            result = r0
        elif name == 'memset':
            self.uc.mem_write(r0, bytes([r1 & 0xFF]) * r2)
            result = r0
        elif name == 'memcmp':
            a = bytes(self.uc.mem_read(r0, r2)); b = bytes(self.uc.mem_read(r1, r2))
            result = (a > b) - (a < b)
        elif name == 'strlen':
            result = len(self.read_cstr(r0, 100000))
        elif name in ('strcpy', 'strcat'):
            src = self.read_cstr(r1, 100000).encode()
            dst = r0 if name == 'strcpy' else r0 + len(self.read_cstr(r0, 100000))
            self.uc.mem_write(dst, src + b'\0')
            result = r0
        elif name == 'strcmp':
            a, b = self.read_cstr(r0), self.read_cstr(r1)
            result = (a > b) - (a < b)
            detail = f'{a!r} {b!r}'
        elif name == 'strncmp':
            a, b = self.read_cstr(r0)[:r2], self.read_cstr(r1)[:r2]
            result = (a > b) - (a < b)
        elif name == 'strchr':
            s = self.read_cstr(r0, 100000)
            i = s.find(chr(r1 & 0xFF))
            result = r0 + i if i >= 0 else 0
        elif name == 'strstr':
            s, sub = self.read_cstr(r0, 100000), self.read_cstr(r1)
            i = s.find(sub)
            result = r0 + i if i >= 0 else 0
        elif name in ('fopen', 'access', 'stat', 'rename', 'unlink'):
            detail = self.read_cstr(r0)
            result = 0 if name == 'fopen' else -1
        elif name == '__android_log_print':
            detail = f'{self.read_cstr(r1)}: {self.read_cstr(r2)}'
        elif name in ('__cxa_guard_acquire',):
            guard = struct.unpack('<I', self.uc.mem_read(r0, 4))[0]
            result = 0 if guard & 1 else 1
        elif name in ('__cxa_guard_release', '__cxa_guard_abort'):
            if name == '__cxa_guard_release':
                self.uc.mem_write(r0, b'\x01')
        elif name == 'time':
            self.fake_time = getattr(self,'fake_time',1765718400) + 1
            result = self.fake_time
            if r0:
                self.uc.mem_write(r0, struct.pack('<I', result))
        elif name in ('localtime', 'gmtime'):
            # struct tm: sec,min,hour,mday,mon,year,wday,yday,isdst,gmtoff,zone
            result = BASE + 0x03304000
            import time as _t
            tt=_t.gmtime(getattr(self,'fake_time',1765718400))
            tm = (tt.tm_sec, tt.tm_min, tt.tm_hour, tt.tm_mday, tt.tm_mon-1, tt.tm_year-1900, tt.tm_wday, tt.tm_yday, 0, 0, 0)
            self.uc.mem_write(result, struct.pack('<11i', *tm))
        elif name == 'atoi':
            s = self.read_cstr(r0).strip()
            sign = -1 if s.startswith('-') else 1
            digits = ''
            for ch in s.lstrip('+-'):
                if not ch.isdigit():
                    break
                digits += ch
            result = sign * int(digits or '0')
        elif name == 'strncpy':
            src = self.read_cstr(r1, 100000).encode()[:r2]
            self.uc.mem_write(r0, src + b'\0' * (r2 - len(src)))
            result = r0
        elif name == 'strncat':
            src = self.read_cstr(r1, 100000).encode()[:r2]
            dst = r0 + len(self.read_cstr(r0, 100000))
            self.uc.mem_write(dst, src + b'\0')
            result = r0
        elif name in ('vsprintf', 'printf', 'vprintf'):
            fmt_addr = r1 if name == 'vsprintf' else r0
            va = r2 if name == 'vsprintf' else sp + 4
            text = self._format(fmt_addr, va)
            detail = text
            if name == 'vsprintf':
                self.uc.mem_write(r0, text.encode() + b'\0')
            result = len(text)
        elif name == '__errno':
            result = BASE + 0x03305000
        elif name == 'glGenTextures':
            for i in range(r0):
                self.uc.mem_write(r1 + 4 * i, struct.pack('<I', 100 + i))
            detail = f'n={r0}'
        elif name.startswith('gl'):
            detail = ' '.join(hex(a) for a in args[:9])
            if name in ('glVertexPointer','glColorPointer','glTexCoordPointer'):
                detail += ' data=' + bytes(self.uc.mem_read(args[3],48)).hex()
            if name == 'glTexSubImage2D':
                w,h,pix = args[4],args[5],args[8]
                data = bytes(self.uc.mem_read(pix, w*h*2))
                import collections
                top = collections.Counter(struct.unpack('<%dH'%(w*h),data)).most_common(5)
                detail += f' pix={pix:#x} top={[(hex(k),v) for k,v in top]}'
                open('/tmp/frame565.bin','wb').write(bytes(self.uc.mem_read(0x42000030,768000)))
                region=bytes(self.uc.mem_read(0x42000030,768000))
                nz=sum(1 for b in region if b)
                detail+=f' region_nonzero={nz}'
            result = 0
        else:
            detail = ' '.join(hex(a) for a in args[:9])
            result = 0
        self.calls.append(f'import {name} {detail}'.strip())
        self.set_r0(result)

    def _format(self, fmt_addr, va_addr):
        fmt = self.read_cstr(fmt_addr, 10000)
        out, i, argi = [], 0, 0
        def next_arg():
            nonlocal argi
            value = struct.unpack(
                '<I', self.uc.mem_read(va_addr + 4 * argi, 4))[0]
            argi += 1
            return value
        while i < len(fmt):
            if fmt[i] != '%':
                out.append(fmt[i]); i += 1; continue
            i += 1
            spec = ''
            while i < len(fmt) and fmt[i] in '-+ #0123456789.*lh':
                spec += fmt[i]; i += 1
            if i >= len(fmt):
                break
            conv = fmt[i]; i += 1
            if conv == '%':
                out.append('%')
            elif conv in 'di':
                v = next_arg()
                if v >= 0x80000000:
                    v -= 0x100000000
                out.append(str(v))
            elif conv == 'u':
                out.append(str(next_arg()))
            elif conv in 'xX':
                out.append(format(next_arg(), conv))
            elif conv == 'c':
                out.append(chr(next_arg() & 0xFF))
            elif conv == 's':
                out.append(self.read_cstr(next_arg()))
            elif conv in 'fFgGeE':
                lo, hi = next_arg(), next_arg()
                v = struct.unpack('<d', struct.pack('<II', lo, hi))[0]
                out.append(str(v))
            else:
                out.append('%' + spec + conv)
        return ''.join(out)

    # ---------- calling ----------
    def call(self, symbol, args=(), max_insns=5_000_000):
        sym = self.symbols[symbol]
        addr = BASE + sym['st_value']
        self.uc.reg_write(UC_ARM_REG_SP, STACK_TOP)
        self.uc.reg_write(UC_ARM_REG_LR, RETURN_SENTINEL)
        for reg, value in zip(
                (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3), args):
            self.uc.reg_write(reg, value & 0xFFFFFFFF)
        before = len(self.calls)
        try:
            self.uc.emu_start(addr, RETURN_SENTINEL, count=max_insns)
        except Exception as e:
            pc = self.uc.reg_read(UC_ARM_REG_PC)
            print(f'{symbol}: {type(e).__name__} {e} at PC={pc:#x} '
                  f'(offset {pc - BASE:#x})')
            for line in self.calls[before:]:
                print('   ', line)
            raise
        result = self.uc.reg_read(UC_ARM_REG_R0)
        print(f'{symbol}({", ".join(hex(a) for a in args)}) -> {result:#x}')
        shown = [l for l in self.calls[before:]
                 if not l.startswith(('import memset', 'import memcpy'))]
        for line in shown[:200]:
            print('   ', line)
        if len(shown) > 200:
            print(f'    ... +{len(shown) - 200} calls')
        return result


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else '/tmp/zenonia2-inspect/libzenonia2.so'
    g = Guest(path)
    print(f'loaded {path}: {len(g.imports)} import trampolines')
    g.call('JNI_OnLoad', [VM_PTR, 0])
    g.call('Java_com_gamevil_nexus2_Natives_InitializeJNIGlobalRef',
           [ENV_PTR, 0x60004000])
    # NativeInit(env, thiz, width, height) — signature confirmed from Java side later
    g.call('Java_com_gamevil_nexus2_Natives_NativeInit',
           [ENV_PTR, 0x60004000, 800, 480], max_insns=20_000_000)
    g.call('Java_com_gamevil_nexus2_Natives_NativeResize',
           [ENV_PTR, 0x60004000, 800, 480], max_insns=20_000_000)
    g.call('Java_com_gamevil_nexus2_Natives_NativeResumeClet',[ENV_PTR,0x60004000],max_insns=20_000_000)
    for frame in range(10):
        print(f'-- frame {frame}')
        g.call('Java_com_gamevil_nexus2_Natives_NativeRender',
               [ENV_PTR, 0x60004000], max_insns=50_000_000)
    print('HOST_LOADER_OK')


if __name__ == '__main__':
    main()
