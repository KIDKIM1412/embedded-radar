/* TinyEdge Studio - device-side MCP tool registry + inference shim.
 * Design rules borrowed from the studied projects:
 *   emlearn      : portable C99, no dynamic allocation, single-header integration
 *   xiaozhi-esp32: device-side MCP exposes physical capabilities as tools
 *   trice/defmt  : tiny binary-friendly telemetry instead of printf
 *   Zephyr       : compile-time configuration instead of runtime discovery
 */
#ifndef TINYEDGE_MCP_H
#define TINYEDGE_MCP_H

#include <stdint.h>
#include <stddef.h>

#ifndef TINYEDGE_MAX_TOOLS
#define TINYEDGE_MAX_TOOLS 8
#endif
#ifndef TINYEDGE_NAME_MAX
#define TINYEDGE_NAME_MAX 32
#endif
#ifndef TINYEDGE_DESC_MAX
#define TINYEDGE_DESC_MAX 96
#endif

typedef int (*tinyedge_infer_fn)(const int8_t *input, size_t len,
                                 int8_t *score, void *ctx);
typedef int (*tinyedge_tool_fn)(const char *args, char *out,
                                size_t outsz, void *ctx);

typedef struct {
    char name[TINYEDGE_NAME_MAX];
    char desc[TINYEDGE_DESC_MAX];
    tinyedge_tool_fn call;
} tinyedge_tool_t;

typedef struct {
    tinyedge_tool_t tools[TINYEDGE_MAX_TOOLS];
    uint8_t count;
    tinyedge_infer_fn infer;
    void *ctx;
    int8_t last_score;
    uint32_t inference_count;
    uint32_t tool_calls;
} tinyedge_runtime_t;

/* All functions return 0 on success, negative errno-like codes on failure. */
int  tinyedge_init(tinyedge_runtime_t *rt, tinyedge_infer_fn infer, void *ctx);
int  tinyedge_register(tinyedge_runtime_t *rt, const char *name,
                       const char *desc, tinyedge_tool_fn fn);
int  tinyedge_run_inference(tinyedge_runtime_t *rt,
                            const int8_t *input, size_t len);
/* Serialize the tool manifest into a caller-provided buffer (no malloc). */
int  tinyedge_tools_json(const tinyedge_runtime_t *rt, char *buf, size_t bufsz);
int  tinyedge_call(tinyedge_runtime_t *rt, const char *name,
                   const char *args, char *out, size_t outsz);
/* Fixed-cost telemetry record: kind(8) | value(16) | seq(8). */
void tinyedge_trace(uint8_t kind, int16_t value, uint8_t seq, uint8_t out[4]);

#endif /* TINYEDGE_MCP_H */
