
#include "guest.h"
#include "unicorn_api.h"

#include <android/asset_manager.h>
#include <android/log.h>
#include <GLES/gl.h>

#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <map>
#include <string>
#include <unordered_map>
#include <vector>

#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, "Zenonia2Guest", __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, "Zenonia2Guest", __VA_ARGS__)

namespace {

// Guest memory layout (mirrors tools/host_loader.py, which proved the design).
constexpr uint32_t BASE = 0x40000000;
constexpr uint32_t MEM_SIZE = 0x04000000;  // 64 MiB
constexpr uint32_t HEAP = BASE + 0x02000000;
constexpr uint32_t STACK_TOP = BASE + 0x03F00000;
constexpr uint32_t TRAMP = BASE + 0x03000000;
constexpr uint32_t JNI_TRAMP = BASE + 0x03100000;
constexpr uint32_t VM_TRAMP = BASE + 0x03200000;
constexpr uint32_t ENV_PTR = BASE + 0x03300000;
constexpr uint32_t VM_PTR = BASE + 0x03301000;
constexpr uint32_t RETURN_SENTINEL = 0xDEAD0000;

uc_engine* g_uc = nullptr;
AAssetManager* g_assets = nullptr;
std::string g_filesDir;
uint32_t g_heapPtr = HEAP;
bool g_ready = false;
long g_frames=0,g_draws=0,g_tex=0,g_binds=0,g_assetsLoaded=0,g_fbNonzero=0,g_texW=0,g_texH=0;
uint32_t g_lastClear=0; int g_vpW=0,g_vpH=0; std::string g_initMsg;
int g_width = 800, g_height = 480;
// Pending input event, mirroring NexusGLRenderer.currentMotionEvent (8 = none).
int g_pendingType = 8, g_pendingP1 = 0, g_pendingP2 = 0;
std::vector<int> g_uiStatusQueue;
bool g_mapIconShow = false, g_mapIconDirty = false, g_saveIconShow = false;
int g_lastTouchType = 0, g_lastTouchX = 0, g_lastTouchY = 0;
std::vector<guest::SoundEvent> g_soundEvents;

std::unordered_map<uint32_t, std::string> g_imports;      // trampoline -> name
std::unordered_map<std::string, uint32_t> g_importAddr;   // name -> trampoline
std::unordered_map<std::string, uint32_t> g_symbols;      // name -> guest addr
std::unordered_map<uint32_t, std::string> g_jniStrings;   // handle -> text
std::unordered_map<uint32_t, std::vector<uint8_t>> g_jniBytes;
std::unordered_map<uint32_t, std::pair<std::string, std::string>> g_jniMethods;
uint32_t g_jniNext = 0x60010000;
std::map<uint32_t, FILE*> g_files;
uint32_t g_nextFile = 0x50001000;

// GLES client-array state for guest->host copies at draw time.
struct ArrayState { int size = 0; int type = 0; int stride = 0; uint32_t ptr = 0; bool enabled = false; };
ArrayState g_vertex, g_texcoord, g_color, g_normal;

uint32_t rd32(uint32_t addr) {
    uint32_t v = 0;
    uc_mem_read(g_uc, addr, &v, 4);
    return v;
}
void wr32(uint32_t addr, uint32_t v) { uc_mem_write(g_uc, addr, &v, 4); }
uint32_t reg(int id) { uint32_t v = 0; uc_reg_read(g_uc, id, &v); return v; }
void setReg(int id, uint32_t v) { uc_reg_write(g_uc, id, &v); }
uint32_t r0() { return reg(UC_ARM_REG_R0); }
uint32_t r1() { return reg(UC_ARM_REG_R1); }
uint32_t r2() { return reg(UC_ARM_REG_R2); }
uint32_t r3() { return reg(UC_ARM_REG_R3); }
uint32_t stackArg(int i) { return rd32(reg(UC_ARM_REG_SP) + 4 * i); }

bool guestOk(uint32_t addr, uint32_t len = 1) {
    return addr >= BASE && addr + len >= addr && addr + len <= BASE + MEM_SIZE;
}

std::string readCStr(uint32_t addr, size_t limit = 4096) {
    if (!guestOk(addr)) return "";
    std::string out;
    for (size_t i = 0; i < limit; i++) {
        char c = 0;
        uc_mem_read(g_uc, addr + i, &c, 1);
        if (!c) break;
        out += c;
    }
    return out;
}

uint32_t guestMalloc(uint32_t size) {
    size = (size + 15) & ~15u;
    uint32_t addr = g_heapPtr;
    g_heapPtr += std::max<uint32_t>(size, 16);
    return addr;
}

std::vector<uint8_t> readAsset(const std::string& path) {
    std::vector<uint8_t> out;
    if (!g_assets) return out;
    AAsset* a = AAssetManager_open(g_assets, path.c_str(), AASSET_MODE_BUFFER);
    if (!a) return out;
    off_t len = AAsset_getLength(a);
    out.resize(len);
    if (len > 0) AAsset_read(a, out.data(), len);
    AAsset_close(a);
    return out;
}

// Game assets live under assets/game/ in our APK.
std::vector<uint8_t> readGameAsset(const std::string& path) {
    return readAsset("game/" + path);
}

uint32_t trampolineFor(const std::string& name) {
    auto it = g_importAddr.find(name);
    if (it != g_importAddr.end()) return it->second;
    uint32_t addr = TRAMP + 16 * (uint32_t)g_importAddr.size();
    g_importAddr[name] = addr;
    g_imports[addr] = name;
    wr32(addr, 0xE12FFF1E);  // bx lr placeholder; hook intercepts first
    return addr;
}

// ---------- ELF32 loading ----------
struct Elf32_Ehdr {
    uint8_t e_ident[16]; uint16_t e_type, e_machine; uint32_t e_version;
    uint32_t e_entry, e_phoff, e_shoff, e_flags;
    uint16_t e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum, e_shstrndx;
};
struct Elf32_Phdr {
    uint32_t p_type, p_offset, p_vaddr, p_paddr, p_filesz, p_memsz, p_flags, p_align;
};
struct Elf32_Shdr {
    uint32_t sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size;
    uint32_t sh_link, sh_info, sh_addralign, sh_entsize;
};
struct Elf32_Sym {
    uint32_t st_name, st_value, st_size; uint8_t st_info, st_other; uint16_t st_shndx;
};
struct Elf32_Rel { uint32_t r_offset, r_info; };

bool loadElf(const std::vector<uint8_t>& elf) {
    if (elf.size() < sizeof(Elf32_Ehdr)) return false;
    const auto* eh = reinterpret_cast<const Elf32_Ehdr*>(elf.data());
    if (memcmp(eh->e_ident, """ELF", 4) != 0) return false;

    for (int i = 0; i < eh->e_phnum; i++) {
        const auto* ph = reinterpret_cast<const Elf32_Phdr*>(
            elf.data() + eh->e_phoff + i * eh->e_phentsize);
        if (ph->p_type != 1) continue;  // PT_LOAD
        uc_mem_write(g_uc, BASE + ph->p_vaddr, elf.data() + ph->p_offset, ph->p_filesz);
    }

    auto section = [&](const char* name) -> const Elf32_Shdr* {
        const auto* shstr = reinterpret_cast<const Elf32_Shdr*>(
            elf.data() + eh->e_shoff + eh->e_shstrndx * eh->e_shentsize);
        const char* names = reinterpret_cast<const char*>(elf.data() + shstr->sh_offset);
        for (int i = 0; i < eh->e_shnum; i++) {
            const auto* sh = reinterpret_cast<const Elf32_Shdr*>(
                elf.data() + eh->e_shoff + i * eh->e_shentsize);
            if (strcmp(names + sh->sh_name, name) == 0) return sh;
        }
        return nullptr;
    };

    const Elf32_Shdr* dynsym = section(".dynsym");
    const Elf32_Shdr* dynstr = section(".dynstr");
    if (!dynsym || !dynstr) return false;
    const char* strs = reinterpret_cast<const char*>(elf.data() + dynstr->sh_offset);
    int nsyms = dynsym->sh_size / sizeof(Elf32_Sym);
    auto symAt = [&](int i) {
        return reinterpret_cast<const Elf32_Sym*>(elf.data() + dynsym->sh_offset) + i;
    };
    for (int i = 0; i < nsyms; i++) {
        const Elf32_Sym* s = symAt(i);
        if (s->st_name && s->st_shndx != 0) g_symbols[strs + s->st_name] = BASE + s->st_value;
    }

    auto symbolValue = [&](const Elf32_Sym* s) -> uint32_t {
        if (s->st_shndx != 0) return BASE + s->st_value;
        std::string name = strs + s->st_name;
        uint32_t addr = trampolineFor(name);
        if ((s->st_info & 0xf) == 1) wr32(addr, 0xC0FFEE11);  // STT_OBJECT, e.g. stack guard
        return addr;
    };

    for (const char* relName : {".rel.dyn", ".rel.plt"}) {
        const Elf32_Shdr* rel = section(relName);
        if (!rel) continue;
        int n = rel->sh_size / sizeof(Elf32_Rel);
        for (int i = 0; i < n; i++) {
            const auto* r = reinterpret_cast<const Elf32_Rel*>(elf.data() + rel->sh_offset) + i;
            uint32_t type = r->r_info & 0xff;
            uint32_t offset = BASE + r->r_offset;
            uint32_t current = rd32(offset);
            uint32_t value = 0;
            if (type == 23) value = BASE + current;                    // R_ARM_RELATIVE
            else if (type == 21 || type == 22)                         // GLOB_DAT / JUMP_SLOT
                value = symbolValue(symAt(r->r_info >> 8));
            else if (type == 2)                                        // ABS32
                value = symbolValue(symAt(r->r_info >> 8)) + current;
            else { LOGE("unsupported relocation %u", type); return false; }
            wr32(offset, value);
        }
    }
    return true;
}

void setupJniTables() {
    uint32_t envTable = BASE + 0x03302000;
    uint32_t vmTable = BASE + 0x03303000;
    for (int i = 0; i < 240; i++) {
        wr32(JNI_TRAMP + i * 16, 0xE12FFF1E);
        wr32(envTable + i * 4, JNI_TRAMP + i * 16);
    }
    for (int i = 0; i < 16; i++) {
        wr32(VM_TRAMP + i * 16, 0xE12FFF1E);
        wr32(vmTable + i * 4, VM_TRAMP + i * 16);
    }
    wr32(ENV_PTR, envTable);
    wr32(VM_PTR, vmTable);
}

bool callGuest(const char* symbol, std::vector<uint32_t> args) {
    auto it = g_symbols.find(symbol);
    if (it == g_symbols.end()) { LOGE("missing symbol %s", symbol); return false; }
    setReg(UC_ARM_REG_SP, STACK_TOP);
    setReg(UC_ARM_REG_LR, RETURN_SENTINEL);
    const int regs[4] = {UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3};
    for (size_t i = 0; i < args.size() && i < 4; i++) setReg(regs[i], args[i]);
    // AAPCS: arguments past r3 go on the stack at SP.
    for (size_t i = 4; i < args.size(); i++)
        uc_mem_write(g_uc, STACK_TOP + 4 * (i - 4), &args[i], 4);
    uc_err err = uc_emu_start(g_uc, it->second, RETURN_SENTINEL, 0, 0);
    if (err != 0) {
        LOGE("%s failed: %s at PC=%#x", symbol, uc_strerror(err), reg(UC_ARM_REG_PC));
        return false;
    }
    return true;
}

// ---------- Java callbacks the game invokes through fake JNI ----------
uint32_t jniHandle() { g_jniNext += 0x10; return g_jniNext; }

uint32_t guestByteArray(const std::vector<uint8_t>& data) {
    // Dalvik-era code treats jbyteArray as a raw pointer, payload at +0x10.
    uint32_t addr = guestMalloc(16 + (uint32_t)data.size());
    if (!data.empty()) uc_mem_write(g_uc, addr + 16, data.data(), data.size());
    g_jniBytes[addr] = data;
    return addr;
}

uint32_t callJava(uint32_t methodAddr, uint32_t vaAddr) {
    auto it = g_jniMethods.find(methodAddr);
    std::string name = it == g_jniMethods.end() ? "?" : it->second.first;
    uint32_t args[4] = {0, 0, 0, 0};
    if (vaAddr) for (int i = 0; i < 4; i++) args[i] = rd32(vaAddr + 4 * i);

    if (name == "isAssetExist") {
        std::string path = g_jniStrings[args[0]];
        auto data = readGameAsset(path);
        LOGI("isAssetExist %s -> %zu", path.c_str(), data.size());
        return (uint32_t)data.size();
    }
    if (name == "readAssete" || name == "loadFile") {
        std::string path = g_jniStrings[args[0]];
        auto data = readGameAsset(path);
        if (data.empty() && name == "loadFile") {
            FILE* f = fopen((g_filesDir + "/" + path).c_str(), "rb");
            if (f) {
                fseek(f, 0, SEEK_END); long len = ftell(f); fseek(f, 0, SEEK_SET);
                data.resize(len);
                if (len > 0) fread(data.data(), 1, len, f);
                fclose(f);
            }
        }
        if (data.empty()) { LOGI("%s %s -> null", name.c_str(), path.c_str()); return 0; }
        return guestByteArray(data);
    }
    if (name == "saveFile") {
        std::string path = g_jniStrings[args[0]];
        auto data = g_jniBytes[args[1]];
        FILE* f = fopen((g_filesDir + "/" + path).c_str(), "wb");
        if (f) { fwrite(data.data(), 1, data.size(), f); fclose(f); }
        return 0;
    }
    if (name == "getPhoneModel") {
        std::string model = "POCO F6";
        return guestByteArray(std::vector<uint8_t>(model.begin(), model.end() + 1));
    }
    if (name == "getVersion" || name == "getLanguage" || name == "getCountry" ||
        name == "getPhoneNumber") {
        uint32_t h = jniHandle();
        g_jniStrings[h] = name == "getVersion" ? "1.0.5"
                        : name == "getLanguage" ? "pt"
                        : name == "getCountry" ? "BR" : "";
        return h;
    }
    if (name == "getGLOptionLinear") return 1;
    if (name == "OnSoundPlay") {  // (sndID, vol, isLoop) per original dex
        g_soundEvents.push_back({0, (int)args[0], (int)args[1], (int)args[2]});
        return 0;
    }
    if (name == "OnStopSound") { g_soundEvents.push_back({1, 0, 0, 0}); return 0; }
    if (name == "OnVibrate") { g_soundEvents.push_back({2, (int)args[0], 0, 0}); return 0; }
    if (name == "OnUIStatusChange" || name == "changeUIStatus") {
        g_uiStatusQueue.push_back((int)args[0]); return 0;
    }
    if (name == "OnOpenMiniMap") { g_mapIconShow = !args[0]; g_mapIconDirty = true; return 0; }
    if (name == "OnShowSaveButton") { g_saveIconShow = args[0] != 0; return 0; }
    LOGI("Java callback %s (stub)", name.c_str());
    return 0;
}

void handleVm(int index) {
    if (index == 4 || index == 6 || index == 7) {  // Attach/GetEnv
        wr32(r1(), ENV_PTR);
        setReg(UC_ARM_REG_R0, 0);
    } else {
        setReg(UC_ARM_REG_R0, 0);
    }
}

void handleJni(int index) {
    switch (index) {
        case 6:  // FindClass
            setReg(UC_ARM_REG_R0, 0x60001000);
            break;
        case 21:  // NewGlobalRef
            setReg(UC_ARM_REG_R0, r1());
            break;
        case 33: case 113: {  // GetMethodID / GetStaticMethodID
            uint32_t h = jniHandle();
            g_jniMethods[h] = {readCStr(r2()), readCStr(r3())};
            setReg(UC_ARM_REG_R0, h);
            break;
        }
        case 35: case 50: case 65:     // Call{Object,Void,Int}MethodV
        case 115: case 130: case 142:  // CallStatic{Object,Int,Void}MethodV
            setReg(UC_ARM_REG_R0, callJava(r2(), r3()));
            break;
        case 167: {  // NewStringUTF
            uint32_t h = jniHandle();
            g_jniStrings[h] = readCStr(r1());
            setReg(UC_ARM_REG_R0, h);
            break;
        }
        case 169: {  // GetStringUTFChars
            std::string text = g_jniStrings[r1()];
            uint32_t addr = guestMalloc((uint32_t)text.size() + 1);
            uc_mem_write(g_uc, addr, text.c_str(), text.size() + 1);
            setReg(UC_ARM_REG_R0, addr);
            break;
        }
        case 171:  // GetArrayLength
            setReg(UC_ARM_REG_R0, (uint32_t)g_jniBytes[r1()].size());
            break;
        case 176: {  // NewByteArray
            uint32_t h = jniHandle();
            g_jniBytes[h] = std::vector<uint8_t>(r1());
            setReg(UC_ARM_REG_R0, h);
            break;
        }
        case 184: {  // GetByteArrayElements
            auto data = g_jniBytes[r1()];
            uint32_t addr = guestMalloc(std::max<size_t>(data.size(), 1));
            if (!data.empty()) uc_mem_write(g_uc, addr, data.data(), data.size());
            setReg(UC_ARM_REG_R0, addr);
            break;
        }
        case 208: {  // SetByteArrayRegion(env, array, start, len, buf)
            uint32_t buf = stackArg(0);
            auto& data = g_jniBytes[r1()];
            if (r2() + r3() > data.size()) data.resize(r2() + r3());
            uc_mem_read(g_uc, buf, data.data() + r2(), r3());
            setReg(UC_ARM_REG_R0, 0);
            break;
        }
        case 219:  // GetJavaVM
            wr32(r1(), VM_PTR);
            setReg(UC_ARM_REG_R0, 0);
            break;
        default:
            setReg(UC_ARM_REG_R0, 0);
            break;
    }
}

// ---------- GLES forwarding ----------
int glTypeSize(int type) {
    switch (type) {
        case GL_BYTE: case GL_UNSIGNED_BYTE: return 1;
        case GL_SHORT: case GL_UNSIGNED_SHORT: return 2;
        default: return 4;
    }
}

// Each array needs its own buffer alive until glDrawArrays returns.
std::vector<uint8_t> g_bufV, g_bufT, g_bufC, g_bufN;
const void* copyInto(std::vector<uint8_t>& buf, const ArrayState& a, int count) {
    int elem = a.size * glTypeSize(a.type);
    int stride = a.stride ? a.stride : elem;
    size_t bytes = count > 0 ? (size_t)(stride * (count - 1) + elem) : 0;
    buf.assign(bytes, 0);
    if (bytes && guestOk(a.ptr, (uint32_t)bytes))
        uc_mem_read(g_uc, a.ptr, buf.data(), bytes);
    return buf.data();
}

int pixelBytes(int format, int type) {
    // Packed types carry all channels in one short (game uses RGB 5_6_5).
    if (type == GL_UNSIGNED_SHORT_5_6_5 || type == GL_UNSIGNED_SHORT_4_4_4_4 ||
        type == GL_UNSIGNED_SHORT_5_5_5_1)
        return 2;
    int channels = format == GL_RGBA ? 4 : format == GL_RGB ? 3
                 : format == GL_LUMINANCE_ALPHA ? 2 : 1;
    return channels * glTypeSize(type);
}

bool handleGl(const std::string& name) {
    uint32_t a0 = r0(), a1 = r1(), a2 = r2(), a3 = r3();
    uint32_t a4 = stackArg(0), a5 = stackArg(1), a6 = stackArg(2), a7 = stackArg(3);
    if (name == "glActiveTexture") glActiveTexture(a0);
    else if (name == "glBindTexture") { g_binds++; glBindTexture(a0, a1); }
    else if (name == "glClear") { g_lastClear=a0; glClear(a0); }
    else if (name == "glClearColorx") glClearColorx((GLfixed)a0, (GLfixed)a1, (GLfixed)a2, (GLfixed)a3);
    else if (name == "glColorPointer") g_color = {(int)a0, (int)a1, (int)a2, a3, g_color.enabled};
    else if (name == "glDisable") glDisable(a0);
    else if (name == "glDisableClientState") {
        glDisableClientState(a0);
        if (a0 == GL_VERTEX_ARRAY) g_vertex.enabled = false;
        if (a0 == GL_TEXTURE_COORD_ARRAY) g_texcoord.enabled = false;
        if (a0 == GL_COLOR_ARRAY) g_color.enabled = false;
        if (a0 == GL_NORMAL_ARRAY) g_normal.enabled = false;
    }
    else if (name == "glDrawArrays") {
        int count = (int)a2;
        if (g_vertex.enabled)
            glVertexPointer(g_vertex.size, g_vertex.type, g_vertex.stride,
                            copyInto(g_bufV, g_vertex, count));
        if (g_texcoord.enabled)
            glTexCoordPointer(g_texcoord.size, g_texcoord.type, g_texcoord.stride,
                              copyInto(g_bufT, g_texcoord, count));
        glDisableClientState(GL_COLOR_ARRAY);
        if (g_normal.enabled)
            glNormalPointer(g_normal.type, g_normal.stride,
                            copyInto(g_bufN, g_normal, count));
        g_draws++; glDrawArrays(a0, (GLint)a1, count);
    }
    else if (name == "glEnable") glEnable(a0);
    else if (name == "glEnableClientState") {
        glEnableClientState(a0);
        if (a0 == GL_VERTEX_ARRAY) g_vertex.enabled = true;
        if (a0 == GL_TEXTURE_COORD_ARRAY) g_texcoord.enabled = true;
        if (a0 == GL_COLOR_ARRAY) g_color.enabled = true;
        if (a0 == GL_NORMAL_ARRAY) g_normal.enabled = true;
    }
    else if (name == "glGenTextures") {
        std::vector<GLuint> ids(a0);
        glGenTextures(a0, ids.data());
        for (uint32_t i = 0; i < a0; i++) wr32(a1 + 4 * i, ids[i]);
    }
    else if (name == "glHint") glHint(a0, a1);
    else if (name == "glLoadIdentity") glLoadIdentity();
    else if (name == "glMatrixMode") glMatrixMode(a0);
    else if (name == "glNormalPointer") g_normal = {3, (int)a0, (int)a1, a2, g_normal.enabled};
    else if (name == "glOrthof") {
        auto f = [](uint32_t v) { float out; memcpy(&out, &v, 4); return out; };
        glOrthof(f(a0), f(a1), f(a2), f(a3), f(a4), f(a5));
    }
    else if (name == "glTexCoordPointer") g_texcoord = {(int)a0, (int)a1, (int)a2, a3, g_texcoord.enabled};
    else if (name == "glTexEnvf") {
        // Force REPLACE: guest colour array is zeroed and MODULATE darkens.
        glTexEnvf(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_REPLACE);
    }
    else if (name == "glTexImage2D" || name == "glTexSubImage2D") {
        bool sub = name == "glTexSubImage2D";
        int w = sub ? (int)a4 : (int)a3;
        int h = sub ? (int)a5 : (int)a4;
        int format = sub ? (int)a6 : (int)a6;
        int type = sub ? (int)a7 : (int)a7;
        uint32_t pixels = stackArg(4);
        size_t bytes = (size_t)w * h * pixelBytes(format, type);
        std::vector<uint8_t> buf(bytes, 0);
        if (pixels && guestOk(pixels, (uint32_t)bytes))
            uc_mem_read(g_uc, pixels, buf.data(), bytes);
        if (sub) { g_texW=w; g_texH=h; long nz=0; for (uint8_t b: buf) if (b) nz++; g_fbNonzero=nz; }
        g_tex++; if (sub) glTexSubImage2D(a0, a1, a2, a3, w, h, format, type, buf.data());
        else glTexImage2D(a0, a1, a2, w, h, a5, format, type, buf.data());
    }
    else if (name == "glTexParameterx") glTexParameterx(a0, a1, (GLfixed)a2);
    else if (name == "glVertexPointer") g_vertex = {(int)a0, (int)a1, (int)a2, a3, g_vertex.enabled};
    else if (name == "glViewport") {
        g_vpW=a2; g_vpH=a3;
int insetY = (int)a3 * 4 / 100;
        glViewport(a0, a1 + insetY, a2, a3 - insetY * 2);
    }
    else return false;
    return true;
}

// ---------- libc imports ----------
std::string formatGuest(uint32_t fmtAddr, uint32_t vaAddr) {
    std::string fmt = readCStr(fmtAddr, 10000);
    std::string out;
    int argi = 0;
    auto next = [&]() { return rd32(vaAddr + 4 * argi++); };
    for (size_t i = 0; i < fmt.size(); i++) {
        if (fmt[i] != '%') { out += fmt[i]; continue; }
        i++;
        std::string spec = "%";
        while (i < fmt.size() && strchr("-+ #0123456789.*lh", fmt[i])) spec += fmt[i++];
        if (i >= fmt.size()) break;
        char conv = fmt[i];
        spec += conv;
        char buf[512];
        if (conv == '%') out += '%';
        else if (conv == 's') { snprintf(buf, sizeof buf, "%s", readCStr(next()).c_str()); out += buf; }
        else if (strchr("diu", conv)) { snprintf(buf, sizeof buf, spec.c_str(), (int)next()); out += buf; }
        else if (strchr("xXo", conv)) { snprintf(buf, sizeof buf, spec.c_str(), next()); out += buf; }
        else if (conv == 'c') out += (char)next();
        else if (strchr("fFgGeE", conv)) {
            uint32_t lo = next(), hi = next();
            uint64_t bits = lo | ((uint64_t)hi << 32);
            double v; memcpy(&v, &bits, 8);
            snprintf(buf, sizeof buf, spec.c_str(), v); out += buf;
        } else out += spec;
    }
    return out;
}

void handleImport(const std::string& name) {
    uint32_t a0 = r0(), a1 = r1(), a2 = r2();
    uint32_t result = 0;
    if (name.rfind("gl", 0) == 0 && handleGl(name)) {
        setReg(UC_ARM_REG_R0, 0);
        return;
    }
    if (name == "malloc") result = guestMalloc(a0);
    else if (name == "free") result = 0;
    else if (name == "memcpy" || name == "memmove") {
        if (guestOk(a0, a2) && guestOk(a1, a2)) {
            std::vector<uint8_t> buf(a2);
            uc_mem_read(g_uc, a1, buf.data(), a2);
            uc_mem_write(g_uc, a0, buf.data(), a2);
        }
        result = a0;
    }
    else if (name == "memset") {
        if (guestOk(a0, a2)) {
            std::vector<uint8_t> buf(a2, (uint8_t)a1);
            uc_mem_write(g_uc, a0, buf.data(), a2);
        }
        result = a0;
    }
    else if (name == "strlen") result = (uint32_t)readCStr(a0, 100000).size();
    else if (name == "strcpy" || name == "strcat") {
        std::string src = readCStr(a1, 100000);
        uint32_t dst = name == "strcpy" ? a0 : a0 + (uint32_t)readCStr(a0, 100000).size();
        uc_mem_write(g_uc, dst, src.c_str(), src.size() + 1);
        result = a0;
    }
    else if (name == "strncpy") {
        std::string src = readCStr(a1, 100000).substr(0, a2);
        std::vector<uint8_t> buf(a2, 0);
        memcpy(buf.data(), src.data(), src.size());
        uc_mem_write(g_uc, a0, buf.data(), a2);
        result = a0;
    }
    else if (name == "strncat") {
        std::string src = readCStr(a1, 100000).substr(0, a2);
        uint32_t dst = a0 + (uint32_t)readCStr(a0, 100000).size();
        uc_mem_write(g_uc, dst, src.c_str(), src.size() + 1);
        result = a0;
    }
    else if (name == "strcmp" || name == "strncmp") {
        std::string x = readCStr(a0), y = readCStr(a1);
        if (name == "strncmp") { x = x.substr(0, a2); y = y.substr(0, a2); }
        result = (uint32_t)(x > y ? 1 : x < y ? -1 : 0);
    }
    else if (name == "strchr") {
        std::string s = readCStr(a0, 100000);
        size_t pos = s.find((char)a1);
        result = pos == std::string::npos ? 0 : a0 + (uint32_t)pos;
    }
    else if (name == "strstr") {
        std::string s = readCStr(a0, 100000), sub = readCStr(a1);
        size_t pos = s.find(sub);
        result = pos == std::string::npos ? 0 : a0 + (uint32_t)pos;
    }
    else if (name == "atoi") result = (uint32_t)atoi(readCStr(a0).c_str());
    else if (name == "fopen") {
        std::string path = readCStr(a0), mode = readCStr(a1);
        std::string base = path.substr(path.find_last_of('/') + 1);
        FILE* f = fopen((g_filesDir + "/" + base).c_str(), mode.c_str());
        if (f) { result = g_nextFile; g_files[g_nextFile] = f; g_nextFile += 0x10; }
        LOGI("fopen %s %s -> %s", path.c_str(), mode.c_str(), f ? "ok" : "null");
    }
    else if (name == "fread") {
        FILE* f = g_files[r3()];
        if (f && guestOk(a0, a1 * a2)) {
            std::vector<uint8_t> buf(a1 * a2);
            result = (uint32_t)fread(buf.data(), a1, a2, f);
            uc_mem_write(g_uc, a0, buf.data(), a1 * a2);
        }
    }
    else if (name == "fwrite") {
        FILE* f = g_files[r3()];
        if (f && guestOk(a0, a1 * a2)) {
            std::vector<uint8_t> buf(a1 * a2);
            uc_mem_read(g_uc, a0, buf.data(), a1 * a2);
            result = (uint32_t)fwrite(buf.data(), a1, a2, f);
        }
    }
    else if (name == "fclose") {
        auto it = g_files.find(a0);
        if (it != g_files.end()) { fclose(it->second); g_files.erase(it); }
    }
    else if (name == "access" || name == "stat" || name == "rename" || name == "unlink") {
        result = (uint32_t)-1;
    }
    else if (name == "time") {
        result = (uint32_t)time(nullptr);
        if (a0) wr32(a0, result);
    }
    else if (name == "localtime" || name == "gmtime") {
        time_t t = (time_t)rd32(a0);
        struct tm tmv;
        if (name == "localtime") localtime_r(&t, &tmv); else gmtime_r(&t, &tmv);
        result = BASE + 0x03304000;
        int32_t fields[11] = {tmv.tm_sec, tmv.tm_min, tmv.tm_hour, tmv.tm_mday,
                              tmv.tm_mon, tmv.tm_year, tmv.tm_wday, tmv.tm_yday,
                              tmv.tm_isdst, 0, 0};
        uc_mem_write(g_uc, result, fields, sizeof fields);
    }
    else if (name == "vsprintf") {
        std::string text = formatGuest(a1, a2);
        uc_mem_write(g_uc, a0, text.c_str(), text.size() + 1);
        result = (uint32_t)text.size();
    }
    else if (name == "printf" || name == "vprintf") {
        std::string text = formatGuest(a0, name == "vprintf" ? a1 : reg(UC_ARM_REG_SP) + 4);
        LOGI("guest: %s", text.c_str());
        result = (uint32_t)text.size();
    }
    else if (name == "__android_log_print") {
        LOGI("guest[%s]: %s", readCStr(a1).c_str(), formatGuest(a2, reg(UC_ARM_REG_SP)).c_str());
    }
    else if (name == "__cxa_guard_acquire") {
        uint8_t guard = 0;
        uc_mem_read(g_uc, a0, &guard, 1);
        result = guard & 1 ? 0 : 1;
    }
    else if (name == "__cxa_guard_release") {
        uint8_t one = 1;
        uc_mem_write(g_uc, a0, &one, 1);
    }
    else if (name == "__errno") result = BASE + 0x03305000;
    else if (name == "abort" || name == "__stack_chk_fail") {
        LOGE("guest abort (%s)", name.c_str());
        uc_emu_stop(g_uc);
    }
    else {
        LOGI("import stub %s", name.c_str());
        result = 0;
    }
    setReg(UC_ARM_REG_R0, result);
}

void hookCode(uc_engine*, uint64_t address, uint32_t, void*) {
    uint32_t addr = (uint32_t)address;
    auto it = g_imports.find(addr);
    if (it != g_imports.end()) {
        handleImport(it->second);
        setReg(UC_ARM_REG_PC, reg(UC_ARM_REG_LR));
    } else if (addr >= JNI_TRAMP && addr < JNI_TRAMP + 240 * 16) {
        handleJni((addr - JNI_TRAMP) / 16);
        setReg(UC_ARM_REG_PC, reg(UC_ARM_REG_LR));
    } else if (addr >= VM_TRAMP && addr < VM_TRAMP + 16 * 16) {
        handleVm((addr - VM_TRAMP) / 16);
        setReg(UC_ARM_REG_PC, reg(UC_ARM_REG_LR));
    }
}

}  // namespace

namespace guest {

std::string init(AAssetManager* assets, const std::string& filesDir) {
    if (g_ready) return "guest already running";
    g_assets = assets;
    g_filesDir = filesDir;

    auto elf = readAsset("game/libzenonia2.so");
    if (elf.empty()) return "libzenonia2.so not found in assets";

    uc_err err = uc_open(UC_ARCH_ARM, UC_MODE_ARM, &g_uc);
    if (err != 0) return std::string("uc_open failed: ") + uc_strerror(err);
    err = uc_mem_map(g_uc, BASE, MEM_SIZE, UC_PROT_ALL);
    if (err != 0) return std::string("uc_mem_map failed: ") + uc_strerror(err);

    if (!loadElf(elf)) return "ELF load failed";
    // Widescreen without distortion: widen the game's logical width from
    // 400 to 512 (texture is 512 wide; 532 overflowed it) by patching NativeInit's
    // movs r0,#0xc8 / lsls r0,r0,#1 into movs r0,#0x85 / lsls r0,r0,#2.
    // Framebuffer, camera and edge-anchored UI follow platformGetDeviceWidth.
    {
        uint16_t patch1 = 0x20c8, patch2 = 0x0040;  // original 400 (movs r0,#0xc8; lsls r0,r0,#1)
        uc_mem_write(g_uc, BASE + 0x530aa, &patch1, 2);
        uc_mem_write(g_uc, BASE + 0x530b2, &patch2, 2);
    }
    // Activate native ISO-8859-1 font path (docs/fonte-acentos.md, option a1;
    // a2 did not take effect on device: accented bytes fell into EUC-KR path).
    // CreateBFont passes ISO=NULL at 0x7718c (movs r5,#0; str r5,[sp]).
    // Replace with BL to a stub at BASE+0x1F0000 that stores the ISO font
    // path pointer into [sp] (4th arg) and returns.
    {
        const uint32_t stubAddr = BASE + 0x1F0000;
        uint16_t stub[] = {0x4D01, 0x9500, 0x4770, 0x46C0};  // ldr r5,[pc,#4]; str r5,[sp]; bx lr; nop
        uc_mem_write(g_uc, stubAddr, stub, sizeof(stub));
        uint32_t strPtr = stubAddr + 12;
        uc_mem_write(g_uc, stubAddr + 8, &strPtr, 4);
        const char* path = "font/exB9_11.ft2";
        uc_mem_write(g_uc, strPtr, path, strlen(path) + 1);
        uint16_t bl[] = {0xF178, 0xFF38};  // bl 0x1F0000 (capstone-verified)
        uc_mem_write(g_uc, BASE + 0x7718c, bl, sizeof(bl));
    }
    {
// Textos hardcoded PT-BR (docs/textos-hardcoded.md): patch no lugar,
// cada PT cabe no espaço EN+padding. Endereços = vaddr do ELF.
static const struct { uint32_t vaddr; const char* pt; } kTextPatches[] = {
    {0x0e95e4, "!C!cFFFFFFSIM"},
    {0x0e95f4, "!C!cFFFFFFNAO"},
    {0x0e996c, "!c00FFFFMeu celular. %s"},
    {0x0ea084, "!cFF2F2FO arquivo salvo nao po" "de ser carregado. Inicie um novo jogo"},
    {0x0ea30c, "Equipar"},
    {0x0ea318, "Habilidade"},
    {0x0ea324, "Fada"},
    {0x0ea330, "Missao"},
    {0x0ea33c, "Sistema"},
    {0x0ea348, "Loja"},
    {0x0ea354, "Combinar"},
    {0x0ea360, "Refinar"},
    {0x0ea36c, "Rede"},
    {0x0ea378, "Oponente"},
    {0x0ea390, "Oponente"},
    {0x0ea48c, "Definir cidade destino"},
    {0x0ea4a4, "Viajar p/ cidades"},
    {0x0ea4d8, "Reparar"},
    {0x0ea4e8, "Refinar"},
    {0x0ea588, "!C!cFFFFFFInfo PvP"},
    {0x0ea5b0, "!C!cFFFFFFNv.!NAtaque!NDefesa"},
    {0x0ea5f0, "!C!cFFFFFFJogar"},
    {0x0ea620, "!C!c000000SIM"},
    {0x0ea640, "!C!c000000NAO"},
    {0x0ea688, "O mapa nao pode ser visto daqui"},
    {0x0ea7d0, "Arma"},
    {0x0ea7db, "Elmo"},
    {0x0ea7e6, "Armadura"},
    {0x0ea7f1, "Luvas"},
    {0x0ea7fc, "Botas"},
    {0x0ea807, "Arma sec."},
    {0x0ea812, "Colar"},
    {0x0ea81d, "Capa"},
    {0x0ea828, "Anel"},
    {0x0ea833, "Amuleto"},
    {0x0ea83e, "Diversos"},
    {0x0ea854, "Gema"},
    {0x0ea960, "Forc" "a"},
    {0x0ea974, "Sau" "de"},
    {0x0ea97c, "Vigor"},
    {0x0ea984, "Ataque"},
    {0x0ea98c, "Defesa"},
    {0x0ea994, "Precisao"},
    {0x0ea9a0, "Evasao"},
    {0x0ea9a8, "Critico"},
    {0x0ea9b4, "Ataque de fogo"},
    {0x0ea9c4, "Ataque de gelo"},
    {0x0ea9d4, "Atq.sagrado"},
    {0x0ea9e0, "Ataque sombrio"},
    {0x0ea9f0, "Resist. fogo"},
    {0x0eaa00, "Resist. gelo"},
    {0x0eaa10, "Res.sagrada"},
    {0x0eaa1c, "Resist. sombria"},
    {0x0eaa2c, "Dano final"},
    {0x0eaa3c, "Dano critico"},
    {0x0eaa4c, "Uso de SP"},
    {0x0eaa58, "HP max."},
    {0x0eaa60, "SP max."},
    {0x0eaa68, "Recup. HP"},
    {0x0eaa74, "Recup. SP"},
    {0x0eaa80, "Recup. fome"},
    {0x0eaa90, "Evasao critica"},
    {0x0eaaa0, "Recarga"},
    {0x0eaaac, "Absorcao HP"},
    {0x0eaab8, "Absorcao SP"},
    {0x0eaac4, "Contra-ataque"},
    {0x0eaad4, "Derrubar"},
    {0x0eaae0, "Vel. movimento"},
    {0x0eaaf0, "Mais drops"},
    {0x0eaafc, "Mais ouro"},
    {0x0eac60, "%s %d ativo"},
    {0x0eac70, "%s %d%s ativo"},
    {0x0eacc4, "Nivel necessario %d"},
    {0x0eacf0, "Conj.%s"},
    {0x0ead5c, "%s!cFFFFFF/Peso %d"},
    {0x0ead88, "!c31E0C1Retorno:%s"},
    {0x0eadb4, "!cFF6EEDRetorno:nao definido"},
    {0x0eae00, "Durabilidade %d/%d"},
    {0x0eae38, "Magico"},
    {0x0eae40, "Raro"},
    {0x0eae48, "Epico"},
    {0x0eae50, "Unico"},
    {0x0eaf08, "Arma"},
    {0x0eaf13, "Elmo"},
    {0x0eaf1e, "Armadura"},
    {0x0eaf29, "Luvas"},
    {0x0eaf34, "Botas"},
    {0x0eaf3f, "Arma sec."},
    {0x0eaf4a, "Colar"},
    {0x0eaf55, "Capa"},
    {0x0eaf60, "Anel"},
    {0x0eaf6b, "Amuleto"},
    {0x0eaf76, "Diversos"},
    {0x0eaf8c, "Gema"},
    {0x0eb010, "Equipam."},
    {0x0eb01b, "Acessorio"},
    {0x0eb026, "Diversos"},
    {0x0eb031, "Ingred."},
    {0x0eb058, "Mover"},
    {0x0eb065, "Equipar"},
    {0x0eb072, "Desequipar"},
    {0x0eb07f, "Usar"},
    {0x0eb08c, "Descartar"},
    {0x0eb099, "Slot rapido"},
    {0x0eb0a6, "Liberar slot"},
    {0x0eb0b3, "Examinar"},
    {0x0eb0c0, "Reparar"},
    {0x0eb110, "Refinando  "},
    {0x0eb11c, "Refinando. "},
    {0x0eb128, "Refinando.."},
    {0x0eb140, "Refino conclui" "do"},
    {0x0eb190, "Combinando   "},
    {0x0eb1a0, "Combinando.  "},
    {0x0eb1b0, "Combinando.. "},
    {0x0eb1d0, "Combinacao pronta"},
    {0x0eb220, "Examinando   "},
    {0x0eb230, "Examinando.  "},
    {0x0eb240, "Examinando.. "},
    {0x0eb260, "Exame conclui" "do"},
    {0x0eb274, "E um equipamento util"},
    {0x0eb290, "E um equipamento util"},
    {0x0eb2ac, "E um equipamento util"},
    {0x0eb2c8, "E um equipamento util"},
    {0x0eb2e4, "E um equipamento util"},
    {0x0eb300, "E um equipamento util"},
    {0x0eb31c, "E um equipamento util"},
    {0x0eb338, "E um equipamento util?"},
    {0x0eb420, "!C!cFFFF00Selecione o item."},
    {0x0eb5c8, "Arma"},
    {0x0eb5d3, "Elmo"},
    {0x0eb5de, "Armadura"},
    {0x0eb5e9, "Luvas"},
    {0x0eb5f4, "Botas"},
    {0x0eb5ff, "Arma sec."},
    {0x0eb60a, "Colar"},
    {0x0eb615, "Capa"},
    {0x0eb620, "Anel"},
    {0x0eb62b, "Amuleto"},
    {0x0eb636, "Diversos"},
    {0x0eb64c, "Gema"},
    {0x0eb673, "Armadura"},
    {0x0eb67e, "Ingred."},
    {0x0eb689, "Outro"},
    {0x0eb6e4, "!cFFFFFFRestaurado com sucesso."},
    {0x0eb724, "!cFF0000Falha ao restaurar!"},
    {0x0eb760, "[%s] livro cheio"},
    {0x0ebaa8, "!CSIM"},
    {0x0ebab0, "!CNAO"},
    {0x0ebacc, "!cFFFFFFRetorno definido:!c00FF00%s"},
    {0x0ebb14, "!CMar Prius"},
    {0x0ebe74, "!C!cFFFF00* Marco *!N"},
    {0x0ebf74, "Norte"},
    {0x0ebf7a, "Leste"},
    {0x0ebf80, "Sul"},
    {0x0ebf86, "Oeste"},
    {0x0ec027, "Grupo PvP"},
    {0x0ec078, "Conectando"},
    {0x0ec084, "Enviando dados"},
    {0x0ec094, "Baixando dados"},
    {0x0ec0c8, "!CEnviar personagem"},
    {0x0ec0dc, "!CBaixar personagem"},
    {0x0ec0f0, "!CRegistrar grupo"},
    {0x0ec13c, "Rede"},
    {0x0ec1a0, "Nao ha registro de PvP."},
    {0x0ec234, "Ajuda"},
    {0x0ec244, "Opco" "es"},
    {0x0ec268, "!C%d-%d-%d %02d:%02d!NTempo:%dH %dMIN!N%s(Nivel %d)"},
    {0x0ec314, "!CVAZIO"},
    {0x0ec31c, "!C!cFF2F2FDeseja sair do jogo?"},
    {0x0ec41d, "Equipar"},
    {0x0ec42a, "Desequipar"},
    {0x0ec437, "Usar"},
    {0x0ec444, "Descartar"},
    {0x0ec451, "Slot rapido"},
    {0x0ec45e, "Liberar slot"},
    {0x0ec46b, "Examinar"},
    {0x0ec478, "Reparar"},
    {0x0ec4c8, "Arma"},
    {0x0ec4d8, "Ingred."},
    {0x0ec4e4, "Outro"},
    {0x0ec520, "Custo"},
    {0x0ec530, "!C!cFFFF00%d ouro"},
    {0x0ec564, "Remover"},
    {0x0ec574, "Por"},
    {0x0ec7fc, "!N!cFFFF00%d ouro"},
    {0x0ec920, "!CEnviar carta"},
    {0x0ec930, "!CLer carta"},
    {0x0ec940, "!CComprar"},
    {0x0ec9f0, "!cFFFF00[Oponente]"},
    {0x0eca04, "!c00ff00[Buscar]"},
    {0x0eca48, "!CRede"},
    {0x0eca60, "!c80FF00Selecione o item."},
    {0x0ecab0, "Fechar"},
    {0x0ecadc, "!cFF2F2FItem de missao nao vai"},
    {0x0ecb28, "!cFF2F2FItem especial nao vai"},
    {0x0ecb74, "!cFF2F2FSo item refinado e enviavel"},
    {0x0ecbc8, "!cFF2F2FEnvie pelo menu \"Enviar item refinado\""},
    {0x0ecc48, "!C!c80FF00Selecione o presente."},
    {0x0ecc90, "!cFF2F2FSelecione item refinado"},
    {0x0eccd4, "Enviar"},
    {0x0ecce8, "!cFFFFFFBuscar ID PvP"},
    {0x0ecd38, "!C!cFFFFFFCancelar"},
    {0x0ed067, "\n!C!NVoltar ao menu"},
    {0x0ed178, "EXP %d!N"},
    {0x0ed194, "Premio %d!N"},
    {0x0ed1ac, "Pontos hab. %d"},
    {0x0ed1cc, "%s!N %s obtido"},
    {0x0ed1f4, "!c%sExaminar %s!N"},
    {0x0ed21c, "!c%sIr para %s!N"},
    {0x0ed258, "Cac" "ar"},
    {0x0ed260, "Matar"},
    {0x0ed290, "!c%sColetar: %s %d/%d!N"},
    {0x0ed2fc, " !c%sConectar a rede !N"},
    {0x0ed330, "Falar:"},
    {0x0ed37c, "!cFFFF00[%s] missao conclui" "da."},
    {0x0ed3c4, "!cFF0000[%s] missao cancelada"},
    {0x0ed40c, "[%s] missao comecou"},
    {0x0ed44c, "Selecione"},
    {0x0ed468, "Suplemento"},
    {0x0ed480, "Refinar"},
    {0x0ed767, "Arma"},
    {0x0ed772, "Brac" "adeira"},
    {0x0ed77d, "Luvas"},
    {0x0ed788, "Arma sec."},
    {0x0ed7c4, "Arma"},
    {0x0ed7cf, "Elmo"},
    {0x0ed7da, "Armadura"},
    {0x0ed7e5, "Luvas"},
    {0x0ed7f0, "Botas"},
    {0x0ed7fb, "Arma sec."},
    {0x0ed806, "Colar"},
    {0x0ed811, "Capa"},
    {0x0ed81c, "Anel"},
    {0x0ed827, "Amuleto"},
    {0x0ed832, "Diversos"},
    {0x0ed848, "Gema"},
    {0x0ed8cc, "Pocao"},
    {0x0ed8dc, "Comida"},
    {0x0ed8ec, "Suplemento"},
    {0x0ed8fc, "Perg. teleporte"},
    {0x0ed90c, "Outro equipam."},
    {0x0ed91c, "Ingred."},
    {0x0ed964, "Especial 1"},
    {0x0ed973, "Especial 2"},
    {0x0ed982, "Especial 3"},
    {0x0ed991, "Conjuntos"},
    {0x0ed9c4, "Pocao de cura"},
    {0x0ed9e4, "!C!cFFFF00Preco:%d ouro"},
    {0x0eda20, "Ataque"},
    {0x0eda28, "Defesa"},
    {0x0eda30, "Resistencia magica"},
    {0x0eda44, "Confusao"},
    {0x0eda50, "Lento"},
    {0x0eda60, "Paralisia"},
    {0x0eda6c, "Sangramento"},
    {0x0eda78, "Vi" "cio"},
    {0x0eda84, "Protecao"},
    {0x0eda90, "Defesa SP"},
    {0x0eda9c, "Hab. HP"},
    {0x0edaa8, "-Ataque/+Defesa"},
    {0x0edac0, "+Ataque/-Defesa"},
    {0x0edad8, "+Critico/-Defesa"},
    {0x0edaf4, "+Critico/+Ataque"},
    {0x0edb0c, "Uso de SP"},
    {0x0edb18, "Recarga"},
    {0x0edb24, "+Ataque/+Defesa"},
    {0x0edb3c, "Evasao"},
    {0x0edb44, "Contra-ataque"},
    {0x0edb54, "Ataque limitado"},
    {0x0edb64, "Imunidade"},
    {0x0edb70, "Manto"},
    {0x0edb78, "Manto completo"},
    {0x0edb88, "Recup. HP"},
    {0x0edb94, "Vel. movimento"},
    {0x0edba4, "Mutacao"},
    {0x0edd18, "Dano final/HP"},
    {0x0edd34, "Recup. SP/SP"},
    {0x0edd50, "Defesa fisica"},
    {0x0edd64, "Ataque"},
    {0x0edd6c, "Defesa"},
    {0x0edd74, "Ataque magico"},
    {0x0edd84, "Defesa magica"},
    {0x0edd94, "Precisao"},
    {0x0edda0, "Evasao"},
    {0x0edda8, "Chance de critico"},
    {0x0eddc0, "Derrubar"},
    {0x0eddcc, "Mais ouro"},
    {0x0edddc, "Mais EXP"},
    {0x0eddec, "Dist. derrubar"},
    {0x0ede00, "Levantar"},
    {0x0ede0c, "Ataque critico"},
    {0x0ede1c, "Tentacao"},
    {0x0ede28, "Invocar"},
    {0x0ede30, "Projetil"},
    {0x0ede3c, "Converte SP"},
    {0x0ede48, "Recup. HP"},
    {0x0edfac, "Prox. nivel"},
    {0x0edfd8, "Dano adicional"},
    {0x0edff8, "Dano continuo(%d%s)"},
    {0x0ee0d0, "Forc" "a"},
    {0x0ee0e4, "Sau" "de"},
    {0x0ee0ec, "Vigor"},
    {0x0ee0f4, "Ataque"},
    {0x0ee0fc, "Defesa"},
    {0x0ee104, "Precisao"},
    {0x0ee110, "Evasao"},
    {0x0ee118, "Critico"},
    {0x0ee124, "Ataque de fogo"},
    {0x0ee134, "Ataque de gelo"},
    {0x0ee144, "Atq.sagrado"},
    {0x0ee150, "Ataque sombrio"},
    {0x0ee160, "Resist. fogo"},
    {0x0ee170, "Resist. gelo"},
    {0x0ee180, "Res.sagrada"},
    {0x0ee18c, "Resist. sombria"},
    {0x0ee19c, "Dano final"},
    {0x0ee1ac, "Dano critico"},
    {0x0ee1bc, "Uso de SP"},
    {0x0ee1c8, "HP max."},
    {0x0ee1d0, "SP max."},
    {0x0ee1d8, "Recup. HP"},
    {0x0ee1e4, "Recup. SP"},
    {0x0ee1f0, "Recup. fome"},
    {0x0ee200, "Evasao critica"},
    {0x0ee210, "Recarga"},
    {0x0ee21c, "Absorcao HP"},
    {0x0ee228, "Absorcao SP"},
    {0x0ee234, "Contra-ataque"},
    {0x0ee244, "Derrubar"},
    {0x0ee250, "Vel. movimento"},
    {0x0ee260, "Mais drops"},
    {0x0ee26c, "Mais ouro"},
    {0x0ee3d0, "Ataque"},
    {0x0ee3d8, "Defesa"},
    {0x0ee3e0, "Evasao"},
    {0x0ee3e8, "Critico"},
    {0x0ee3f4, "Evasao critica"},
    {0x0ee404, "Precisao"},
    {0x0ee410, "HP max."},
    {0x0ee418, "SP max."},
    {0x0ee420, "Dano total"},
    {0x0ee430, "Recupera SP"},
    {0x0ee4b0, "Peso"},
    {0x0ee502, "Opco" "es"},
    {0x0ee50c, "Ajuda"},
    {0x0ee520, "Menu"},
    {0x0ee52c, "Min."},
    {0x0ee531, "Me" "d."},
    {0x0ee536, "Max."},
    {0x0ee54c, "POR"},
    {0x0ee558, "Som"},
    {0x0ee562, "Vibracao"},
    {0x0ee56c, "Qualidade"},
    {0x0ee576, "Rapidez"},
    {0x0ee58a, "Salv.Auto"},
    {0x0ee5cc, "Controles"},
    {0x0ee5dd, "Personagem"},
    {0x0ee5ee, "Atributos"},
    {0x0ee5ff, "Status"},
    {0x0ee610, "Habilidade"},
    {0x0ee632, "Sistema"},
    {0x0ee643, "Tempo"},
    {0x0ee654, "Comida"},
    {0x0ee665, "Missao"},
    {0x0ee676, "Efeitos"},
    {0x0ee687, "Comunidade"},
    {0x0ee698, "Contato"},
    {0x0ee760, "!C!cFF2F2F[Dados salvos anormais]!N!L!cFFFF00Contate o site oficial"},
    {0x0ee99c, "Conectando"},
    {0x101990, "Continuar"},
    {0x10199a, "Novo Jogo"},
    {0x1019a4, "Opco" "es"},
    {0x1019ae, "Ajuda"},
    {0x1019b8, "Rede"},
    {0x101ae4, "Aprender"},
    {0x101af1, "Slot rapido"},
    {0x101afe, "Liberar slot"},
};
for (auto& p : kTextPatches)
    uc_mem_write(g_uc, BASE + p.vaddr, p.pt, strlen(p.pt) + 1);
    }
    setupJniTables();
    // Hook only the trampoline ranges: a global code hook fires per guest
    // instruction and makes rendering crawl.
    uc_hook hook;
    uc_hook_add(g_uc, &hook, UC_HOOK_CODE, (void*)hookCode, nullptr,
                TRAMP, TRAMP + 0x10000 - 1);
    uc_hook_add(g_uc, &hook, UC_HOOK_CODE, (void*)hookCode, nullptr,
                JNI_TRAMP, JNI_TRAMP + 240 * 16 - 1);
    uc_hook_add(g_uc, &hook, UC_HOOK_CODE, (void*)hookCode, nullptr,
                VM_TRAMP, VM_TRAMP + 16 * 16 - 1);

    if (!callGuest("JNI_OnLoad", {VM_PTR, 0})) return "JNI_OnLoad failed";
    if (!callGuest("Java_com_gamevil_nexus2_Natives_InitializeJNIGlobalRef",
                   {ENV_PTR, 0x60004000}))
        return "InitializeJNIGlobalRef failed";
    if (!callGuest("Java_com_gamevil_nexus2_Natives_NativeInit",
                   {ENV_PTR, 0x60004000, 800, 480}))
        return "NativeInit failed";
    g_ready = true;
    return "Zenonia 2 guest initialized";
}

void resize(int width, int height) {
    g_width = width; g_height = height;
    if (!g_ready) return;
    callGuest("Java_com_gamevil_nexus2_Natives_NativeResize",
              {ENV_PTR, 0x60004000, (uint32_t)width, (uint32_t)height});
}


// ---------- Original UI controls (docs/controles-originais.md) ----------
// The game itself draws dpad/buttons; Java only had invisible touch areas
// and told the native side what to show via SetShow*/SetDpadPosition.
struct UiArea {
    const char* showFn;   // SetShow* symbol suffix, or nullptr
    int l, t, r, b;       // logical 400x240 rect
    int hal;              // key sent on down/up (0 = none)
    bool visible = false;
    int pointerId = -1;
    int status = 0;
};
enum { A_FULL, A_DPAD, A_SELECT, A_MAP, A_BACK, A_MENU, A_SKIP, A_SAVE, A_QUICK, A_RESET, A_COUNT };
UiArea g_areas[A_COUNT] = {
    {nullptr,                    0,   0, 400, 240,   0},
    {"SetShowDirectionButton",   4, 123, 117, 236,   0},
    {"SetShowSelectButton",    333, 172, 397, 236,  -5},
    {"SetShowMapButton",         0,   0,  40,  40,   0},
    {"SetShowBackButton",      320,   0, 400,  40, -16},
    {"SetShowGameMenuButton",  360,   0, 400,  40, -16},
    {"SetShowSkipButton",      320,   0, 400,  40,  35},
    {"SetShowSaveButton",      180,   0, 220,  40, -10},
    {nullptr,                  274, 204, 304, 234,  35},
    {"SetShowResetButton",       0,   0,  80,  40,  -8},
};
const int kDpadRects[5][4] = {{5,132,108,235},{4,123,117,236},{6,110,131,235},{6,95,145,234},{6,89,153,236}};
const int kBtnRects[5][4]  = {{336,176,397,236},{333,172,397,236},{325,163,397,236},{317,156,397,236},{312,151,397,236}};
int g_uiStatus = -1, g_uiBeforeStatus = -1;
bool g_uiChanging = false, g_dpadTouchMove = false, g_customize = false;
int g_dpadSize = 1, g_btnSize = 1;
int g_dragCount = 0, g_dragLastX = 0, g_dragLastY = 0, g_dragArea = -1;

void sendTouchEvent(int type, int p1, int p2) {
    g_pendingType = type; g_pendingP1 = p1; g_pendingP2 = p2;
    callGuest("Java_com_gamevil_nexus2_Natives_setInputEvent",
              {ENV_PTR, 0x60004000, (uint32_t)type, (uint32_t)p1, (uint32_t)p2});
}
void setAreaVisible(int i, bool vis) {
    UiArea& a = g_areas[i];
    if (a.visible == vis) { if (!vis) a.pointerId = -1; return; }
    a.visible = vis; a.pointerId = -1;
    if (a.showFn) {
        std::string sym = std::string("Java_com_gamevil_nexus2_Natives_") + a.showFn;
        callGuest(sym.c_str(), {ENV_PTR, 0x60004000, vis ? 1u : 0u});
    }
}
void applyDpadRect() {
    const int* r = kDpadRects[g_dpadSize];
    g_areas[A_DPAD].l = r[0]; g_areas[A_DPAD].t = r[1];
    g_areas[A_DPAD].r = r[2]; g_areas[A_DPAD].b = r[3];
    callGuest("Java_com_gamevil_nexus2_Natives_SetDpadPosition",
              {ENV_PTR, 0x60004000, (uint32_t)r[0], (uint32_t)r[1], (uint32_t)g_dpadSize});
}
void applyBtnRect() {
    const int* r = kBtnRects[g_btnSize];
    g_areas[A_SELECT].l = r[0]; g_areas[A_SELECT].t = r[1];
    g_areas[A_SELECT].r = r[2]; g_areas[A_SELECT].b = r[3];
    callGuest("Java_com_gamevil_nexus2_Natives_SetButtonPosition",
              {ENV_PTR, 0x60004000, (uint32_t)r[0], (uint32_t)r[1], (uint32_t)g_btnSize});
}
void hideAllUi() { for (int i = 0; i < A_COUNT; i++) setAreaVisible(i, false); }
void setUiState() {
    g_customize = false; g_dpadTouchMove = false;
    auto show = [&](std::initializer_list<int> ids) {
        for (int i : ids) setAreaVisible(i, true);
    };
    switch (g_uiStatus) {
        case 0: break;  // LOGO
        case 1: case 2: case 4: case 5: case 9: case 14: case 32:
            show({A_FULL}); break;
        case 3:  // GAME
            g_dpadTouchMove = true;
            show({A_QUICK, A_FULL, A_SELECT, A_DPAD, A_MENU});
            if (g_mapIconShow) show({A_MAP});
            if (g_saveIconShow) show({A_SAVE});
            break;
        case 6: case 15:  // SUB_MENU / PVP
            show({A_FULL, A_SELECT, A_DPAD, A_BACK}); break;
        case 7: show({A_FULL, A_SKIP}); break;
        case 8: show({A_FULL, A_SELECT, A_DPAD, A_BACK}); break;
        case 10: case 13: case 18:
            show({A_QUICK, A_FULL, A_SELECT, A_DPAD, A_BACK}); break;
        case 11: case 12:
            show({A_BACK, A_FULL, A_SELECT, A_DPAD}); break;
        case 16:  // DPAD_CUSTOMIZE
            g_customize = true;
            show({A_FULL, A_SELECT, A_DPAD, A_BACK, A_RESET}); break;
        case 30: show({A_FULL, A_SELECT, A_DPAD}); break;
        default: show({A_FULL}); break;
    }
    if (g_areas[A_DPAD].visible) applyDpadRect();
    if (g_areas[A_SELECT].visible) applyBtnRect();
    sendTouchEvent(2, 0, 0);
    sendTouchEvent(3, 0, 0);
    LOGI("UI status %d applied", g_uiStatus);
}
void changeUiStatus(int status) {
    if (status == 104) return;  // EXIT: keep running
    if (status == 31 || status == 17) g_uiStatus = g_uiBeforeStatus;
    else if (status == 30 || status == 14) g_uiStatus = status;
    else { g_uiStatus = status; g_uiBeforeStatus = status; }
    g_uiChanging = true;
    hideAllUi();
}
void processUiQueue() {
    for (int st : g_uiStatusQueue) changeUiStatus(st);
    g_uiStatusQueue.clear();
    if (g_mapIconDirty) {
        g_mapIconDirty = false;
        if (g_uiStatus == 3) setAreaVisible(A_MAP, g_mapIconShow);
    }
    if (g_uiChanging) { g_uiChanging = false; setUiState(); }
}
int dpadDirection(int lx, int ly) {
    UiArea& a = g_areas[A_DPAD];
    int dx = lx - a.l, dy = ly - a.t, w = a.r - a.l, h = a.b - a.t;
    bool above1 = dy * w < h * dx;
    bool above2 = dy * w < -h * dx + h * w;
    int dim = (above1 && above2) ? 1 : above1 ? 4 : above2 ? 3 : 2;
    return dim == 1 ? -1 : dim == 2 ? -2 : dim == 3 ? -3 : -4;
}

void render() {
    if (!g_ready) { glClearColor(0.02f, 0.05f, 0.12f, 1.0f); glClear(GL_COLOR_BUFFER_BIT); return; }
    processUiQueue();
    // Original drawFrame: sendHandleCletEvent() before NativeRender.
    if (g_pendingType != 8) {
        callGuest("Java_com_gamevil_nexus2_Natives_handleCletEvent",
                  {ENV_PTR, 0x60004000, (uint32_t)g_pendingType,
                   (uint32_t)g_pendingP1, (uint32_t)g_pendingP2});
        g_pendingType = 8; g_pendingP1 = 0; g_pendingP2 = 0;
    }
    g_frames++; callGuest("Java_com_gamevil_nexus2_Natives_NativeRender", {ENV_PTR, 0x60004000});
}

void touch(int action, int pointerId, int x, int y) {
    if (!g_ready) return;
    int lx = g_width > 0 ? x * 400 / g_width : x;
    int ly = g_height > 0 ? y * 240 / g_height : y;
    // action: 0 down, 1 up, 2 move, 3 cancel/outside (MotionEvent masked)
    for (int i = 0; i < A_COUNT; i++) {
        UiArea& a = g_areas[i];
        if (!a.visible) continue;
        bool inside = lx >= a.l && lx <= a.r && ly >= a.t && ly <= a.b;
        if (action == 0) {
            if (a.pointerId != -1 || !inside) continue;
            a.pointerId = pointerId;
            if (i == A_FULL) {
                g_lastTouchType = 23; g_lastTouchX = lx; g_lastTouchY = ly;
                sendTouchEvent(23, lx, ly); a.status = 1;
            } else if (g_customize && (i == A_DPAD || i == A_SELECT)) {
                g_dragArea = i; g_dragCount = 0; g_dragLastX = lx; g_dragLastY = ly;
            } else if (i == A_DPAD) {
                a.status = dpadDirection(lx, ly);
                sendTouchEvent(2, a.status, 0);
            } else if (i == A_RESET) {
                g_dpadSize = 1; g_btnSize = 1; applyDpadRect(); applyBtnRect();
                sendTouchEvent(2, a.hal, 0); a.status = 1;
            } else if (a.hal != 0) {
                sendTouchEvent(2, a.hal, 0); a.status = 1;
            }
        } else if (action == 2) {  // move
            if (a.pointerId != pointerId) continue;
            if (g_customize && i == g_dragArea) {
                g_dragCount++;
                if (g_dragCount > 2) {
                    int ddx = lx - g_dragLastX, ddy = ly - g_dragLastY;
                    a.l += ddx; a.r += ddx; a.t += ddy; a.b += ddy;
                    if (i == A_DPAD)
                        callGuest("Java_com_gamevil_nexus2_Natives_SetDpadPosition",
                                  {ENV_PTR, 0x60004000, (uint32_t)a.l, (uint32_t)a.t, (uint32_t)g_dpadSize});
                    else
                        callGuest("Java_com_gamevil_nexus2_Natives_SetButtonPosition",
                                  {ENV_PTR, 0x60004000, (uint32_t)a.l, (uint32_t)a.t, (uint32_t)g_btnSize});
                }
                g_dragLastX = lx; g_dragLastY = ly;
            } else if (i == A_DPAD && g_dpadTouchMove && inside) {
                int dir = dpadDirection(lx, ly);
                if (dir != a.status) {
                    sendTouchEvent(3, a.status, 0);  // press of new dir on next move (original quirk)
                    a.status = dir;
                } else {
                    sendTouchEvent(2, dir, 0);
                }
            }
        } else {  // up / cancel / outside
            if (a.pointerId != pointerId) continue;
            a.pointerId = -1;
            if (i == A_FULL) {
                g_lastTouchType = 24; g_lastTouchX = lx; g_lastTouchY = ly;
                sendTouchEvent(24, lx, ly); a.status = 0;
            } else if (g_customize && i == g_dragArea) {
                if (g_dragCount <= 2) {  // short tap cycles size
                    if (i == A_DPAD) { g_dpadSize = (g_dpadSize + 1) % 5; applyDpadRect(); }
                    else { g_btnSize = (g_btnSize + 1) % 5; applyBtnRect(); }
                }
                g_dragArea = -1;
            } else if (i == A_DPAD) {
                a.status = 0;
                sendTouchEvent(3, 0, 0);  // original releases HAL 0
            } else if (a.hal != 0) {
                sendTouchEvent(3, a.hal, 0); a.status = 0;
            }
        }
    }
}

void key(int type, int halCode) {
    if (!g_ready) return;
    g_pendingType = type; g_pendingP1 = halCode; g_pendingP2 = 0;
    callGuest("Java_com_gamevil_nexus2_Natives_setInputEvent",
              {ENV_PTR, 0x60004000, (uint32_t)type, (uint32_t)halCode, 0});
}
void pauseGame() {
    if (g_ready) callGuest("Java_com_gamevil_nexus2_Natives_NativePauseClet", {ENV_PTR, 0x60004000});
}
void resumeGame() {
    if (g_ready) callGuest("Java_com_gamevil_nexus2_Natives_NativeResumeClet", {ENV_PTR, 0x60004000});
}
bool ready() { return g_ready; }
std::vector<SoundEvent> drainSoundEvents() {
    std::vector<SoundEvent> out;
    out.swap(g_soundEvents);
    return out;
}
std::string status() {
    char buf[256];
    snprintf(buf, sizeof(buf), "ready=%d frames=%ld draws=%ld tex=%ld vp=%dx%d fb=%ldx%ld nz=%ld touch=%d,%d,%d",
             g_ready?1:0, g_frames, g_draws, g_tex, g_vpW, g_vpH, g_texW, g_texH, g_fbNonzero,
             g_lastTouchType, g_lastTouchX, g_lastTouchY);
    return buf;
}

}  // namespace guest
