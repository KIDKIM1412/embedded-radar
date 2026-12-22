/* End-to-end reference flow: sensor -> int8 inference -> MCP tool call.
 * Host-buildable demo: cc -std=c99 firmware/tinyedge_mcp.c firmware/example.c -o demo
 * On a real target, replace the mock infer/tool bodies with HAL calls and
 * feed tinyedge_trace() bytes to a trice/defmt-style transport.
 */
#include "tinyedge_mcp.h"
#include <stdio.h>

typedef struct { int8_t sensor[8]; int led_on; int8_t score; } board_t;

static int mock_infer(const int8_t *in, size_t len, int8_t *score, void *ctx) {
    board_t *b = (board_t *)ctx; int32_t sum = 0; size_t i;
    for (i = 0; i < len; i++) sum += in[i];
    /* int8 anomaly score: deviation from a nominal baseline */
    *score = (int8_t)((sum / (int32_t)(len ? len : 1)) - 24);
    b->score = *score;
    return 0;
}

static int tool_read_sensor(const char *args, char *out, size_t outsz, void *ctx) {
    board_t *b = (board_t *)ctx; (void)args; (void)b;
    if (outsz < 16) return -1;
    out[0] = '{'; out[1] = '"'; out[2] = 'v'; out[3] = '"'; out[4] = ':';
    out[5] = (char)('0' + (b->sensor[0] / 10) % 10);
    out[6] = (char)('0' + b->sensor[0] % 10);
    out[7] = '}'; out[8] = 0;
    return 0;
}

static int tool_set_led(const char *args, char *out, size_t outsz, void *ctx) {
    board_t *b = (board_t *)ctx;
    b->led_on = (args && args[0] == '1') ? 1 : 0;
    if (outsz < 20) return -1;
    out[0]='{';out[1]='"';out[2]='o';out[3]='k';out[4]='"';out[5]=':';
    out[6]= b->led_on ? '1' : '0'; out[7]='}'; out[8]=0;
    return 0;
}

static int tool_get_inference(const char *args, char *out, size_t outsz, void *ctx) {
    board_t *b = (board_t *)ctx; (void)args;
    /* board state is the shared context; in a real integration this is the
     * runtime's last_score, exposed to the Agent as a callable tool */
    int8_t s = b->score; size_t pos = 9;
    if (outsz < 20) return -1;
    out[0]='{';out[1]='"';out[2]='s';out[3]='c';out[4]='o';out[5]='r';out[6]='e';out[7]='"';
    out[8]=':';
    if (s < 0) { out[pos++]='-'; s = (int8_t)-s; }
    if (s >= 10) out[pos++] = (char)('0' + s / 10);
    out[pos++] = (char)('0' + s % 10);
    out[pos++] = '}'; out[pos] = 0;
    return 0;
}

int main(void) {
    tinyedge_runtime_t rt;
    board_t board = {{24,25,23,26,24,25,60,58}, 0, 0};
    char manifest[512], out[128]; uint8_t tr[4]; int n;

    tinyedge_init(&rt, mock_infer, &board);
    tinyedge_register(&rt, "read_sensor", "Read the latest int8 sensor sample", tool_read_sensor);
    tinyedge_register(&rt, "set_led", "Turn the status LED on/off (args: 0|1)", tool_set_led);
    tinyedge_register(&rt, "get_inference", "Return the last anomaly score", tool_get_inference);

    tinyedge_run_inference(&rt, board.sensor, 8);
    n = tinyedge_tools_json(&rt, manifest, sizeof(manifest));
    printf("MCP MANIFEST (%d bytes):\n%s\n\n", n, manifest);

    tinyedge_call(&rt, "set_led", "1", out, sizeof(out));
    printf("call set_led -> %s | led=%d\n", out, board.led_on);
    tinyedge_call(&rt, "read_sensor", "", out, sizeof(out));
    printf("call read_sensor -> %s\n", out);
    tinyedge_call(&rt, "get_inference", "", out, sizeof(out));
    printf("call get_inference -> %s\n", out);
    tinyedge_call(&rt, "missing", "", out, sizeof(out));
    printf("call missing -> %s\n", out);

    tinyedge_trace(1, rt.last_score, (uint8_t)rt.inference_count, tr);
    printf("trace bytes: %02x %02x %02x %02x\n", tr[0], tr[1], tr[2], tr[3]);
    printf("tool_calls=%u inferences=%u\n", rt.tool_calls, rt.inference_count);
    return 0;
}
