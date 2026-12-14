#pragma once
// Minimal Unicorn C API declarations (ABI-compatible with Unicorn 2.x).
// The real library is linked at build time; this avoids depending on
// header layout in the source tree.
#include <cstddef>
#include <cstdint>

extern "C" {
typedef struct uc_engine uc_engine;
typedef int uc_err;
typedef void* uc_hook;

enum {
    UC_ARCH_ARM = 1,
    UC_MODE_ARM = 0,
    UC_HOOK_CODE = 4,
    UC_PROT_ALL = 7,
    UC_ARM_REG_LR = 10,
    UC_ARM_REG_PC = 11,
    UC_ARM_REG_SP = 12,
    UC_ARM_REG_R0 = 66,
    UC_ARM_REG_R1 = 67,
    UC_ARM_REG_R2 = 68,
    UC_ARM_REG_R3 = 69,
};

uc_err uc_open(int arch, int mode, uc_engine** uc);
uc_err uc_close(uc_engine* uc);
uc_err uc_mem_map(uc_engine* uc, uint64_t address, size_t size, uint32_t perms);
uc_err uc_mem_write(uc_engine* uc, uint64_t address, const void* bytes, size_t size);
uc_err uc_mem_read(uc_engine* uc, uint64_t address, void* bytes, size_t size);
uc_err uc_reg_read(uc_engine* uc, int regid, void* value);
uc_err uc_reg_write(uc_engine* uc, int regid, const void* value);
uc_err uc_emu_start(uc_engine* uc, uint64_t begin, uint64_t until,
                    uint64_t timeout, size_t count);
uc_err uc_emu_stop(uc_engine* uc);
typedef void (*uc_cb_hookcode_t)(uc_engine* uc, uint64_t address,
                                 uint32_t size, void* user_data);
uc_err uc_hook_add(uc_engine* uc, uc_hook* hh, int type, void* callback,
                   void* user_data, uint64_t begin, uint64_t end);
const char* uc_strerror(uc_err code);
}
