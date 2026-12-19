#!/usr/bin/env python3
"""Patch ggml-backend-reg.cpp to add a GGML_DISABLE_SYCL escape hatch.

ggml-backend-reg.cpp statically calls ggml_backend_sycl_reg() under
GGML_USE_SYCL, which triggers Level Zero / SYCL device enumeration at
startup. On a machine with no Intel GPU driver this hard-crashes (AV,
not a catchable sycl::exception), so even --version is unusable.

Vulkan already ships a GGML_DISABLE_VULKAN env-var escape hatch in this
exact file; add the symmetric GGML_DISABLE_SYCL so CPU-only tools work
and CI can verify the non-GPU paths. Default behavior is unchanged.
"""
from pathlib import Path
import sys

path = Path(sys.argv[1] if len(sys.argv) > 1 else "ggml/src/ggml-backend-reg.cpp")
src = path.read_text(encoding="utf-8")

old = """#ifdef GGML_USE_SYCL
        register_backend(ggml_backend_sycl_reg());
#endif"""

new = """#ifdef GGML_USE_SYCL
    // Runtime disable check (mirrors GGML_DISABLE_VULKAN below)
    if (getenv("GGML_DISABLE_SYCL") == nullptr) {
        register_backend(ggml_backend_sycl_reg());
    } else {
        GGML_LOG_DEBUG("SYCL backend disabled by GGML_DISABLE_SYCL environment variable\\n");
    }
#endif"""

if old not in src:
    raise SystemExit("patch anchor not found - source layout changed")

path.write_text(src.replace(old, new, 1), encoding="utf-8")
print(f"patched {path} with GGML_DISABLE_SYCL")
