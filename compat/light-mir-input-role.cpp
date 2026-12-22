// SPDX-License-Identifier: GPL-3.0-only
// Mir 1.8 Xwayland creates every surface as freestyle, including Maliit's
// _NET_WM_WINDOW_TYPE_INPUT window. QtMir only exposes the inputmethod role in
// its InputMethodManager. This compatibility hook changes that one window.
// Build against the exact installed Mir server headers; load in Lomiri only.
#include <mir/scene/surface_creation_parameters.h>
#include <dlfcn.h>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <string>
#include <link.h>
#include <sys/mman.h>
#include <unistd.h>
#include "light-mir-input-region.h"

namespace mir { namespace scene { class Session; class SurfaceObserver; } }
using Params = mir::scene::SurfaceCreationParameters;
using Session = std::shared_ptr<mir::scene::Session>;
using Observer = std::shared_ptr<mir::scene::SurfaceObserver>;
using Surface = std::shared_ptr<mir::scene::Surface>;
using Create = Surface (*)(void*, Session const&, Params const&, Observer const&);

#define CREATE_SYMBOL "_ZN3mir5shell13AbstractShell14create_surfaceERKSt10shared_ptrINS_5scene7SessionEERKNS3_25SurfaceCreationParametersERKS2_INS3_15SurfaceObserverEE"
#define CREATE_THUNK_SYMBOL "_ZTv0_n168_N3mir5shell13AbstractShell14create_surfaceERKSt10shared_ptrINS_5scene7SessionEERKNS3_25SurfaceCreationParametersERKS2_INS3_15SurfaceObserverEE"
static Create real_create = nullptr;
static Create real_thunk = nullptr;
extern "C" Surface light_create_surface(void*, Session const&, Params const&, Observer const&) __asm__(CREATE_SYMBOL);

static Surface dispatch(Create original, void* self, Session const& session,
                        Params const& params, Observer const& observer)
{
    if (!original) {
        std::fprintf(stderr, "light-mir-input-role: missing Mir ABI symbol\n");
        std::abort();
    }
    if (params.type.is_set() && params.type.value() == mir_window_type_freestyle &&
        params.application_id.is_set()) {
        auto const& app = params.application_id.value();
        std::string const keyboard = "maliit-server";
        if (app.compare(0, keyboard.size(), keyboard) == 0 &&
            (app.size() == keyboard.size() || app[keyboard.size()] == '\0')) {
            auto modified = params;
            modified.type = mir_window_type_inputmethod;
            modified.server_side_decorated = false;
            std::fprintf(stderr, "light-mir-input-role: mapped Maliit to inputmethod\n");
            auto surface = original(self, session, modified, observer);
            auto canonical = self;
            if (original == real_thunk) {
                // Match the installed GCC virtual thunk (_ZTv0_n168): adjust
                // the virtual-base pointer before calling AbstractShell directly.
                auto table = *reinterpret_cast<char**>(self);
                auto delta = *reinterpret_cast<ptrdiff_t*>(table - 168);
                if (delta < -4096 || delta > 4096) return surface;
                canonical = static_cast<char*>(self) + delta;
            }
            light_region::attach(canonical, session, surface);
            return surface;
        }
    }
    return original(self, session, params, observer);
}

extern "C" Surface light_create_surface(void* self, Session const& session,
                                        Params const& params, Observer const& observer)
{
    return dispatch(real_create, self, session, params, observer);
}

static Surface thunk_create(void* self, Session const& session,
                            Params const& params, Observer const& observer)
{
    return dispatch(real_thunk, self, session, params, observer);
}

// Ubuntu builds bind the Mir vtable's own function references locally. Route the
// two known AbstractShell entries through the same selective wrapper. The table
// size comes from its ELF symbol, and its RELRO page is restored read-only.
__attribute__((constructor)) static void install_input_role_hook()
{
    auto handle = dlopen("libmir1server.so.53", RTLD_NOW | RTLD_GLOBAL);
    if (!handle) return;
    real_create = reinterpret_cast<Create>(dlsym(handle, CREATE_SYMBOL));
    real_thunk = reinterpret_cast<Create>(dlsym(handle, CREATE_THUNK_SYMBOL));
    auto table = reinterpret_cast<void**>(dlsym(handle, "_ZTVN3mir5shell13AbstractShellE"));
    Dl_info info{};
    ElfW(Sym)* sym = nullptr;
    if (!real_create || !real_thunk || !table ||
        !dladdr1(table, &info, reinterpret_cast<void**>(&sym), RTLD_DL_SYMENT) ||
        !sym || sym->st_size < 16 || sym->st_size > 4096) return;
    auto page = static_cast<uintptr_t>(sysconf(_SC_PAGESIZE));
    auto begin = reinterpret_cast<uintptr_t>(table) & ~(page - 1);
    auto end = (reinterpret_cast<uintptr_t>(table) + sym->st_size + page - 1) & ~(page - 1);
    if (mprotect(reinterpret_cast<void*>(begin), end-begin, PROT_READ | PROT_WRITE) != 0) return;
    unsigned count = 0;
    for (size_t i=0; i<sym->st_size/sizeof(void*); ++i) {
        if (table[i] == reinterpret_cast<void*>(real_create)) {
            table[i] = reinterpret_cast<void*>(&light_create_surface); ++count;
        } else if (table[i] == reinterpret_cast<void*>(real_thunk)) {
            table[i] = reinterpret_cast<void*>(&thunk_create); ++count;
        }
    }
    mprotect(reinterpret_cast<void*>(begin), end-begin, PROT_READ);
    std::fprintf(stderr, "light-mir-input-role: installed %u Mir 53 dispatch entries\n", count);
}
