// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <mir/scene/surface.h>
#include <mir/shell/surface_specification.h>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <dlfcn.h>
#include <memory>
#include <mutex>
#include <poll.h>
#include <thread>
#include <vector>

// Copy only Maliit's X11 ShapeInput region to its Mir surface. Mir 1.8's
// Xwayland path otherwise lets the transparent part consume application input.
// A private XCB connection avoids installing a process-wide Xlib error handler.
namespace light_region {
using Session = std::shared_ptr<mir::scene::Session>;
using Surface = std::shared_ptr<mir::scene::Surface>;
using Modify = void (*)(void*, Session const&, Surface const&, mir::shell::SurfaceSpecification const&);
struct Cookie { unsigned sequence; };
struct Iterator { void* data; int remaining; int index; };
struct Rect { int16_t x, y; uint16_t width, height; };
struct Api {
    void* (*connect)(char const*, int*);
    int (*connection_error)(void*);
    void (*disconnect)(void*);
    void const* (*setup)(void*);
    Iterator (*roots)(void const*);
    Cookie (*tree)(void*, uint32_t);
    void* (*tree_reply)(void*, Cookie, void**);
    int (*children_length)(void const*);
    uint32_t* (*children)(void const*);
    Cookie (*property)(void*, uint8_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
    void* (*property_reply)(void*, Cookie, void**);
    int (*property_length)(void const*);
    void* (*property_value)(void const*);
    int (*fd)(void*);
    int (*flush)(void*);
    void* (*event)(void*);
    Cookie (*attributes)(void*, uint32_t, uint32_t, void const*);
    Cookie (*select_shape)(void*, uint32_t, uint8_t);
    Cookie (*shape)(void*, uint32_t, uint8_t);
    void* (*shape_reply)(void*, Cookie, void**);
    int (*rectangles_length)(void const*);
    Rect* (*rectangles)(void const*);
};
template<class T> bool load(T& target, void* library, char const* name) {
    target = reinterpret_cast<T>(dlsym(library, name));
    return target != nullptr;
}
struct State {
    std::mutex mutex;
    std::weak_ptr<mir::scene::Surface> surface;
    std::weak_ptr<mir::scene::Session> session;
    void* shell = nullptr;
    uint64_t generation = 0;
    bool started = false;
};
inline State& state() {
    // Process lifetime: no detached worker may race a static-object destructor.
    static auto* result = new State;
    return *result;
}
inline bool shape_region(Api const& api, void* connection, uint32_t window,
                   std::vector<mir::geometry::Rectangle>& result) {
    void* error = nullptr;
    auto* shape = api.shape_reply(connection, api.shape(connection, window, 2), &error);
    if (error || !shape) { std::free(error); std::free(shape); return false; }
    auto n = api.rectangles_length(shape);
    bool valid = n >= 0 && n <= 256;
    if (valid) {
        auto* rectangles = api.rectangles(shape);
        for (int j = 0; j < n; ++j) {
            auto const& r = rectangles[j];
            result.push_back({{int(r.x), int(r.y)}, {int(r.width), int(r.height)}});
        }
        // In Mir an empty vector means full input, unlike X ShapeInput.
        if (result.empty()) result.push_back({{0, 0}, {0, 0}});
    }
    std::free(shape);
    return valid;
}
inline bool region(Api const& api, void* connection, uint32_t root, uint32_t& cached,
                   std::vector<mir::geometry::Rectangle>& result) {
    if (cached) {
        if (shape_region(api, connection, cached, result)) return true;
        cached = 0; // The keyboard may have restarted and destroyed its window.
    }
    void* error = nullptr;
    auto* tree = api.tree_reply(connection, api.tree(connection, root), &error);
    if (error || !tree) { std::free(error); std::free(tree); return false; }
    auto count = api.children_length(tree);
    auto* children = api.children(tree);
    bool found = false;
    for (int i = 0; i < count && i < 2048 && !found; ++i) {
        // WM_CLASS=67, AnyPropertyType=0; bounded string property, never text input.
        auto* property = api.property_reply(connection,
            api.property(connection, 0, children[i], 67, 0, 0, 256), &error);
        if (error || !property) {
            std::free(error); error = nullptr; std::free(property); continue;
        }
        auto length = api.property_length(property);
        auto* value = static_cast<char const*>(api.property_value(property));
        bool keyboard = length >= 14 && value &&
                        std::memcmp(value, "maliit-server\0", 14) == 0;
        std::free(property);
        if (!keyboard) continue;
        // Subscribe before the snapshot so a change between these requests is
        // queued, rather than missed until the low-rate fallback refresh.
        api.select_shape(connection, children[i], 1);
        api.flush(connection);
        if (shape_region(api, connection, children[i], result)) {
            cached = children[i];
            found = true;
        }
    }
    std::free(tree);
    return found;
}
inline void worker() {
    auto* common = dlopen("libxcb.so.1", RTLD_NOW | RTLD_LOCAL);
    auto* shape = dlopen("libxcb-shape.so.0", RTLD_NOW | RTLD_LOCAL);
    if (!common || !shape) return;
    auto modify = reinterpret_cast<Modify>(dlsym(RTLD_DEFAULT,
        "_ZN3mir5shell13AbstractShell14modify_surfaceERKSt10shared_ptrINS_5scene7SessionEERKS2_INS3_7SurfaceEERKNS0_20SurfaceSpecificationE"));
    if (!modify) return;
    Api api{};
#define XCB(field, name) load(api.field, common, "xcb_" name)
#define SHAPE(field, name) load(api.field, shape, "xcb_shape_" name)
    if (!(XCB(connect, "connect") && XCB(connection_error, "connection_has_error") &&
          XCB(disconnect, "disconnect") && XCB(setup, "get_setup") &&
          XCB(roots, "setup_roots_iterator") && XCB(tree, "query_tree") &&
          XCB(tree_reply, "query_tree_reply") && XCB(children_length, "query_tree_children_length") &&
          XCB(children, "query_tree_children") && XCB(property, "get_property") &&
          XCB(property_reply, "get_property_reply") && XCB(property_length, "get_property_value_length") &&
          XCB(property_value, "get_property_value") && XCB(fd, "get_file_descriptor") &&
          XCB(flush, "flush") && XCB(event, "poll_for_event") &&
          XCB(attributes, "change_window_attributes") && SHAPE(select_shape, "select_input") &&
          SHAPE(shape, "get_rectangles") &&
          SHAPE(shape_reply, "get_rectangles_reply") &&
          SHAPE(rectangles_length, "get_rectangles_rectangles_length") &&
          SHAPE(rectangles, "get_rectangles_rectangles"))) return;
#undef XCB
#undef SHAPE
    void* connection = nullptr;
    uint32_t cached_window = 0;
    uint32_t watched_root = 0;
    uint64_t previous_generation = 0;
    std::vector<mir::geometry::Rectangle> previous;
    for (;;) {
        // ShapeNotify wakes us at the keyboard's own update rate. A cached
        // window avoids walking every application's WM_CLASS at each frame.
        // Drain XCB's userspace queue before polling its file descriptor.
        if (connection && cached_window) {
            bool pending = false;
            while (auto* event = api.event(connection)) { std::free(event); pending = true; }
            if (!pending) {
                pollfd descriptor{api.fd(connection), POLLIN, 0};
                ::poll(&descriptor, 1, 1000); // Low-rate fallback if an event is lost.
                while (auto* event = api.event(connection)) std::free(event);
            }
        } else {
            std::this_thread::sleep_for(std::chrono::milliseconds(100));
        }
        if (!connection) {
            int screen = 0;
            connection = api.connect(":0", &screen);
        }
        if (!connection || api.connection_error(connection)) {
            if (connection) api.disconnect(connection);
            connection = nullptr;
            cached_window = 0;
            watched_root = 0;
            continue;
        }
        std::shared_ptr<mir::scene::Surface> surface;
        Session session;
        void* shell;
        uint64_t generation;
        {
            std::lock_guard<std::mutex> lock(state().mutex);
            surface = state().surface.lock();
            session = state().session.lock();
            shell = state().shell;
            generation = state().generation;
        }
        if (!surface || !session || !shell) continue;
        // A new Mir surface must rediscover WM_CLASS, even if X11 reused an
        // old window id after a client disconnect.
        if (generation != previous_generation) cached_window = 0;
        auto iterator = api.roots(api.setup(connection));
        if (!iterator.data || iterator.remaining < 1) continue;
        auto root = *static_cast<uint32_t const*>(iterator.data);
        if (watched_root != root) {
            // SubstructureNotify, not exclusive SubstructureRedirect: observe
            // keyboard window creation/destruction, never input/key events.
            uint32_t mask = 1u << 19;
            api.attributes(connection, root, 1u << 11, &mask);
            api.flush(connection);
            watched_root = root;
        }
        std::vector<mir::geometry::Rectangle> current;
        if (region(api, connection, root, cached_window, current) &&
            (generation != previous_generation || current != previous)) {
            // The shell path also updates QtMir's inputBounds property. Calling
            // Surface::set_input_region directly bypasses that notification.
            mir::shell::SurfaceSpecification specification;
            specification.input_shape = current;
            try {
                modify(shell, session, surface, specification);
            } catch (std::exception const&) {
                continue; // The window can disappear between the two connections.
            }
            auto size = surface->window_size();
            std::fprintf(stderr, "light-mir-input-role: synchronized Maliit input bounds (%zu rectangles; surface %dx%d; first %d,%d %dx%d)\n",
                         current.size(), size.width.as_int(), size.height.as_int(),
                         current[0].top_left.x.as_int(), current[0].top_left.y.as_int(),
                         current[0].size.width.as_int(), current[0].size.height.as_int());
            previous = current;
            previous_generation = generation;
        }
    }
}
inline void attach(void* shell, Session const& session, Surface const& surface) {
    auto& data = state();
    std::lock_guard<std::mutex> lock(data.mutex);
    data.surface = surface;
    data.session = session;
    data.shell = shell;
    ++data.generation;
    if (!data.started) {
        data.started = true;
        std::thread(worker).detach();
    }
}
}
