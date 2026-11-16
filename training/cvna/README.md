# CodeMaster Virtual Neural Accelerator (CVNA)

CVNA is a CPU-first fallback for real model training when CUDA is unavailable. It is not a software GPU and does not promise GPU-equivalent throughput.

## Engines

- Resource profiler: physical/logical cores, available RAM, AVX2 and BF16 capability.
- Virtual tensor core: benchmarks candidate CPU thread counts, selects the fastest measured configuration, exposes a GPU-core-like matrix multiplication/autocast interface, and reports CPU ISA, oneDNN availability and measured throughput.
- Logical accelerator facade: a stable CPU device API with command submission, matrix multiplication, scaled-dot-product attention dispatch, synchronous CPU semantics and runtime telemetry. PyTorch/oneDNN still execute the actual kernels on CPU.
- Virtual Tensor Core: GPU-core-like execution interface backed by CPU PyTorch/oneDNN matrix kernels; automatically benchmarks safe thread-count candidates and selects the fastest measured configuration.
- CPU tensor benchmark: measures actual local FP32 matrix multiplication and reports the selected virtual-core profile.
- CPU LoRA trainer: Transformers + PEFT, FP32 master weights, optional BF16 autocast only when the CPU advertises BF16, gradient checkpointing, small micro-batches and standard AdamW.
- Checkpoint resume: resumes only from a checkpoint containing both trainer_state.json and optimizer.pt.
- Safety gate: refuses Qwen2.5-1.5B CPU training below 24 GiB available RAM or four physical cores by default.

## Run

From the repository root:

    python -m training.cvna.profile
    python -m training.cvna.core
    python -m training.cvna.benchmark --size 1024 --iterations 10
    python -m training.cvna.cpu_train --data-dir training/data/pilot --output-dir training/outputs/cvna-cpu --max-length 512 --epochs 1 --max-seconds 3600

Install the CPU-compatible training stack in a dedicated environment:

    pip install torch transformers datasets peft accelerate safetensors

Do not install bitsandbytes or torchao for this CPU path.

## Performance strategy

- Use optimized PyTorch CPU kernels and oneDNN/MKL where the installed PyTorch build supports them.
- Autotune a small set of CPU thread counts using measured matrix throughput before training; the result is a proxy, not a guarantee of best end-to-end Transformer throughput.
- Configure OpenMP/MKL affinity before importing PyTorch and centralize CPU core setup through the virtual tensor core.
- Load Qwen with SDPA attention when supported by the installed Transformers/PyTorch stack.
- Configure OpenMP/MKL affinity before importing PyTorch and centralize thread/device setup through CVNAAccelerator.
- Load Qwen with SDPA attention when supported by the installed Transformers/PyTorch stack.
- Configure OpenMP/MKL before importing PyTorch, disable dynamic thread resizing, use core binding where supported, and leave one physical core for system work.
- Enable PyTorch MKL-DNN/oneDNN backend when present; record measured throughput rather than assuming an optimization helped.
- Run a small warm-up autotune across a few thread counts, select the best measured result, and expose it through a VirtualTensorCore matmul API.
- Use CPU vector instruction sets (AVX2/AVX-512/AMX/NEON) when the PyTorch build and hardware expose them; never assume unsupported instructions.
- Use CPU BF16 autocast only when the host advertises AVX512_BF16 or AMX_BF16.
- Use BF16 only when the CPU reports AVX512_BF16 or AMX_BF16.
- Use gradient checkpointing to trade extra compute for lower activation memory.
- Use LoRA rank 8 and sequence length 512 as the conservative fallback profile.
- Keep tokenization and corpus validation separate from the training process.
- Benchmark before changing thread counts; too many threads can reduce throughput.
- Keep CPU training local to a high-memory host. Multi-node CPU DDP is an optional later extension; it is not automatically faster over ordinary Internet links.

## Important limits

A Qwen2.5-1.5B CPU LoRA run can be extremely slow. This path is for continuity and controlled experiments, not a promise of GPU-like speed. A typical 4-core/4-GiB machine is intentionally rejected. The CPU adapter is marked promotion_eligible: false; it must be evaluated on the same fixed evaluation split and checked for base-model/adapter compatibility before it can replace the GPU champion.

No cloud machine is created and no paid provider is activated by these scripts. A cloud CPU host must be provisioned separately.
