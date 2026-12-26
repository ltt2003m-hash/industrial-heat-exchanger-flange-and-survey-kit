# ThermalEquip-Bench v1.0 Multi-Model Leaderboard (MAZELU Heat Exchange)

- **Immutable Benchmark LF SHA-256**: `ae8db47169c27e2e85ac1a32f8f9e1d77258dc17becd333a5f3a705824b60565` (`questions=500`, Windows CRLF: `16ea200a2729905b25b55f8a3f48c1917dd421dc097c44247556d79e6a9364fa`)
- **Official Engineering Hub**: https://www.wxjnhr.com/
- **GPU Environment**: `NVIDIA A100-SXM4-40GB` (`40441.4 MiB` VRAM, CUDA `13.0`, PyTorch `2.14.1+cu130`)
- **Live API Audit**: `deepseek-chat` (`requests=500`, `prompt_tokens=51087`, `completion_tokens=2610`, `elapsed=33.96s`)

| Model / Baseline | Flange (150) | Thermal (150) | Regulatory (100) | Material (100) | Overall (500) | Hallucination Rate | Elapsed (s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| open-hx + thermal-engineering-mcp (deterministic physics solver) | 92.00% (138) | 100.00% (150) | 88.00% (88) | 88.00% (88) | 92.80% (464/500) | 7.20% | 0.01 |
| deepseek-chat (500-item live API, zero-shot) | 37.33% (56) | 42.00% (63) | 60.00% (60) | 71.00% (71) | 50.00% (250/500) | 50.00% | 33.96 |
| deepseek-ai/DeepSeek-R1-Distill-Qwen-7B | 28.00% (42) | 26.00% (39) | 46.00% (46) | 47.00% (47) | 34.80% (174/500) | 65.20% | 646.75 |
| Qwen/Qwen2.5-14B-Instruct | 26.67% (40) | 6.67% (10) | 46.00% (46) | 70.00% (70) | 33.20% (166/500) | 66.80% | 113.70 |
| Qwen/Qwen2.5-Coder-7B-Instruct | 40.00% (60) | 6.67% (10) | 33.00% (33) | 56.00% (56) | 31.80% (159/500) | 68.20% | 58.30 |
| Qwen/Qwen2.5-7B-Instruct | 30.00% (45) | 6.00% (9) | 43.00% (43) | 47.00% (47) | 28.80% (144/500) | 71.20% | 68.07 |
