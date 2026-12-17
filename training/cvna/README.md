# CodeMaster Virtual Neural Accelerator (CVNA)

CVNA is a CPU-first training runtime for periods without CUDA. It exposes a GPU-core-like software interface, but the actual tensor operations execute on real CPU cores through PyTorch and oneDNN. It is not a GPU emulator and cannot guarantee GPU-equivalent speed.

## Components

- Resource profiler: physical/logical cores, available RAM, CPU instruction flags and BF16 capability.
- Virtual tensor core: benchmarks a small set of CPU thread counts, selects the fastest measured matrix-kernel configuration, and exposes matrix multiplication/autocast interfaces.
- Logical accelerator facade: device selection, command submission, matrix multiplication, SDPA dispatch and runtime telemetry.
- CPU LoRA trainer: Qwen2.5-1.5B + PEFT, conservative batch size, gradient checkpointing, optional CPU BF16 only when supported, and SDPA attention.
- Checkpoint recovery: resumes only from checkpoints containing both trainer state and optimizer state.
- Promotion guard: CPU pilot adapters are never automatically promoted.

## Run

From the repository root:

    python -m training.cvna.profile
    python -m training.cvna.core
    python -m training.cvna.benchmark --size 1024 --iterations 10
    python -m training.cvna.cpu_train --data-dir training/data --output-dir training/outputs/cvna-cpu --max-length 512 --epochs 1 --max-seconds 3600

Install in a dedicated Python environment:

    pip install torch transformers datasets peft accelerate safetensors

Do not install bitsandbytes or torchao for this CPU path.

## Performance measures

- Configure OpenMP/MKL before importing PyTorch; disable dynamic resizing and bind threads to CPU cores where supported.
- Enable oneDNN/MKLDNN when available.
- Benchmark candidate thread counts rather than assuming more threads are always faster.
- Use SDPA attention when supported by the installed Qwen/Transformers/PyTorch stack.
- Use AVX2, AVX-512, AMX or NEON only through kernels supported by the installed PyTorch build and actual CPU.
- Use BF16 only when the CPU advertises AVX512_BF16 or AMX_BF16.
- Use gradient checkpointing and LoRA rank 8 to reduce memory use.
- Keep tokenization and corpus validation outside the training hot path.

The thread-count benchmark is a matrix-multiplication proxy, not a guarantee of optimal end-to-end Transformer throughput. Real model tokens/second must be measured on each host.

## Safety limits

By default, Qwen2.5-1.5B CPU training is refused unless at least 24 GiB of available memory and four physical CPU cores are detected. This intentionally excludes the user's known 4 GiB laptop: it should not be used to load and train this 1.5B model.

A CPU LoRA run can be dramatically slower than a GPU run. It is a continuity/fallback path, not a replacement for a modern GPU. No cloud machine is provisioned and no paid service is activated by these scripts.

## Automatic backend selection

Run `python -m training.cvna.dispatch` from the repository root. It uses the existing `training/data/train.jsonl` and `training/data/eval.jsonl` splits, selects the existing CUDA QLoRA trainer when CUDA is present, and otherwise starts the guarded CPU LoRA path only if the host passes the memory/core checks. If the CPU host is too small, it exits safely instead of swapping or corrupting a checkpoint.
