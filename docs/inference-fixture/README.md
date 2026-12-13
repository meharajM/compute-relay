# Local inference fixture

Use this fixture to compare direct model output with the same request sent through Compute Relay. It contains no project or personal data.

## Input

```c
#include <stdio.h>

int main(void) {
    puts("Compute Relay");
    return 0
}
```

The compiler should report a missing semicolon before the closing brace. A correct diagnosis identifies the `return 0` line and proposes `return 0;`. Use the same exact source text, prompt, model revision, quantization, context, and output-token limit for every run. Ask the model to return a concise explanation and corrected line.

## Record

For each run, record the Worker CPU/GPU and driver, inference runtime version, model identifier and quantization, served context, actual placement, input/output token counts, cold or warm state, time to first visible text, total elapsed time, generated tokens per second, peak memory when available, and whether diagnosis and fix are correct. Keep cold model loading separate from generation. For warm comparisons, use at least five runs and report every value plus median and range.

Magnitude recommendations are estimates for screening configurations. Record actual backend and placement from the running model. Do not report predicted speed as measured throughput.
