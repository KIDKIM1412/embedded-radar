#include "tinyedge_mcp.h"

/* Local, libc-free helpers so this file drops into bare-metal / no-libc builds. */
static size_t te_strlen(const char *s) { size_t n = 0; while (s && s[n]) n++; return n; }

static int te_copy(char *dst, size_t cap, const char *src) {
    size_t i = 0;
    if (!dst || cap == 0) return -1;
    while (src && src[i] && i + 1 < cap) { dst[i] = src[i]; i++; }
    dst[i] = 0;
    return 0;
}

static int te_eq(const char *a, const char *b) {
    size_t i = 0;
    if (!a || !b) return 0;
    while (a[i] && b[i]) { if (a[i] != b[i]) return 0; i++; }
    return a[i] == b[i];
}

static size_t te_append(char *buf, size_t bufsz, size_t pos, const char *s) {
    size_t i = 0;
    if (pos >= bufsz) return pos;
    while (s && s[i] && pos + 1 < bufsz) { buf[pos++] = s[i++]; }
    if (pos < bufsz) buf[pos] = 0;
    return pos;
}

static size_t te_i32(char *buf, size_t bufsz, size_t pos, int32_t v) {
    char tmp[12]; size_t n = 0, i; uint32_t u;
    if (v < 0) { pos = te_append(buf, bufsz, pos, "-"); u = (uint32_t)(-(int64_t)v); }
    else u = (uint32_t)v;
    if (u == 0) tmp[n++] = '0';
    while (u) { tmp[n++] = (char)('0' + u % 10); u /= 10; }
    for (i = n; i > 0; i--) {
        if (pos + 1 < bufsz) buf[pos++] = tmp[i - 1];
    }
    if (pos < bufsz) buf[pos] = 0;
    return pos;
}

int tinyedge_init(tinyedge_runtime_t *rt, tinyedge_infer_fn infer, void *ctx) {
    size_t i;
    if (!rt) return -1;
    for (i = 0; i < TINYEDGE_MAX_TOOLS; i++) {
        rt->tools[i].name[0] = 0; rt->tools[i].desc[0] = 0; rt->tools[i].call = 0;
    }
    rt->count = 0; rt->infer = infer; rt->ctx = ctx;
    rt->last_score = 0; rt->inference_count = 0; rt->tool_calls = 0;
    return 0;
}

int tinyedge_register(tinyedge_runtime_t *rt, const char *name,
                      const char *desc, tinyedge_tool_fn fn) {
    tinyedge_tool_t *t;
    if (!rt || !name || !fn) return -1;
    if (rt->count >= TINYEDGE_MAX_TOOLS) return -2;
    if (te_strlen(name) >= TINYEDGE_NAME_MAX) return -3;
    t = &rt->tools[rt->count];
    te_copy(t->name, TINYEDGE_NAME_MAX, name);
    te_copy(t->desc, TINYEDGE_DESC_MAX, desc ? desc : "");
    t->call = fn;
    rt->count++;
    return 0;
}

int tinyedge_run_inference(tinyedge_runtime_t *rt, const int8_t *input, size_t len) {
    int8_t score = 0;
    if (!rt || !rt->infer || !input) return -1;
    if (rt->infer(input, len, &score, rt->ctx) != 0) return -2;
    rt->last_score = score;
    rt->inference_count++;
    return 0;
}

int tinyedge_tools_json(const tinyedge_runtime_t *rt, char *buf, size_t bufsz) {
    size_t pos = 0, i;
    if (!rt || !buf || bufsz < 8) return -1;
    pos = te_append(buf, bufsz, pos, "{\"tools\":[");
    for (i = 0; i < rt->count; i++) {
        const tinyedge_tool_t *t = &rt->tools[i];
        if (i) pos = te_append(buf, bufsz, pos, ",");
        pos = te_append(buf, bufsz, pos, "{\"name\":\"");
        pos = te_append(buf, bufsz, pos, t->name);
        pos = te_append(buf, bufsz, pos, "\",\"description\":\"");
        pos = te_append(buf, bufsz, pos, t->desc);
        pos = te_append(buf, bufsz, pos, "\"}");
        if (pos + 4 >= bufsz) return -2;
    }
    pos = te_append(buf, bufsz, pos, "],\"inferences\":");
    pos = te_i32(buf, bufsz, pos, (int32_t)rt->inference_count);
    pos = te_append(buf, bufsz, pos, ",\"last_score\":");
    pos = te_i32(buf, bufsz, pos, (int32_t)rt->last_score);
    pos = te_append(buf, bufsz, pos, "}");
    return (int)pos;
}

int tinyedge_call(tinyedge_runtime_t *rt, const char *name,
                  const char *args, char *out, size_t outsz) {
    size_t i;
    if (!rt || !name || !out || outsz == 0) return -1;
    for (i = 0; i < rt->count; i++) {
        if (te_eq(rt->tools[i].name, name)) {
            int r;
            out[0] = 0;
            r = rt->tools[i].call(args ? args : "", out, outsz, rt->ctx);
            if (r == 0) rt->tool_calls++;
            return r;
        }
    }
    te_copy(out, outsz, "{\"error\":\"unknown tool\"}");
    return -3;
}

void tinyedge_trace(uint8_t kind, int16_t value, uint8_t seq, uint8_t out[4]) {
    uint16_t u = (uint16_t)value;
    if (!out) return;
    out[0] = kind; out[1] = (uint8_t)(u >> 8); out[2] = (uint8_t)(u & 0xff); out[3] = seq;
}
