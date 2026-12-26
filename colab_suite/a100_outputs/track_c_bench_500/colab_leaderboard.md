# ThermalEquip-Bench v1.0 Multi-Model Leaderboard (MAZELU Heat Exchange)

- **Immutable Benchmark SHA-256**: `ae8db47169c27e2e85ac1a32f8f9e1d77258dc17becd333a5f3a705824b60565` (`questions=500`)
- **GPU Environment**: `NVIDIA A100-SXM4-40GB` (`40441 MiB` VRAM, CUDA `13.0`, PyTorch `2.14.1+cu130`)

| Model / Baseline | Items | Correct | Accuracy (%) | Hallucination Rate (%) | Elapsed (s) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| open-hx + thermal-engineering-mcp (deterministic physics solver) | 500 | 464 | 92.80% | 7.20% | 0.01 |
| deepseek-ai/DeepSeek-R1-Distill-Qwen-7B | 500 | 174 | 34.80% | 65.20% | 646.75 |
| Qwen/Qwen2.5-14B-Instruct | 500 | 166 | 33.20% | 66.80% | 113.70 |
| Qwen/Qwen2.5-Coder-7B-Instruct | 500 | 159 | 31.80% | 68.20% | 58.30 |
| Qwen/Qwen2.5-7B-Instruct | 500 | 144 | 28.80% | 71.20% | 68.07 |
