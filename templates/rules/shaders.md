---
paths:
  - "Assets/**/*.shader"
  - "Assets/**/*.hlsl"
  - "Assets/**/*.shadergraph"
  - "Assets/**/*.mat"
---

# Shader rules (VR, single-pass instanced)

`<KEY>` = value in `.claude/project.env` (the project profile).

Checked by the kit lint (SH/XR rules) after each edit. The render pipeline is recorded in `<ARCH_DOC>` and the
decision log. Budgets come from frame timing on the target hardware (skills `pcvr-link`, `quest-standalone`,
`performance`), not from instruction counts.

- `TARGET` includes `quest` (mobile tile-based GPU): avoid the opaque/depth texture and full-screen post passes
  unless measured, avoid alpha test and heavy overdraw, keep fragment work small; prefer MSAA over post AA. These are
  standing guidelines; frame timing on the headset decides (skill `performance`).

- Shaders live in `<CODE_ROOT>/Art/Shaders/`, named `<NAMESPACE>/<Name>`; HLSLPROGRAM + SRP ShaderLibrary includes,
  never `CGPROGRAM`/`UnityCG.cginc`/`GrabPass` [SH001/SH003].
- Stereo (both eyes): `UNITY_VERTEX_INPUT_INSTANCE_ID` (Attributes), `UNITY_VERTEX_OUTPUT_STEREO` (Varyings),
  `UNITY_SETUP_INSTANCE_ID` + `UNITY_INITIALIZE_VERTEX_OUTPUT_STEREO` (vertex),
  `UNITY_SETUP_STEREO_EYE_INDEX_POST_VERTEX` (fragment), `#pragma multi_compile_instancing` [SH010/SH011].
  Missing = the object renders in one eye only; a mono camera capture will not show it.
- Non-texture properties in `CBUFFER_START(UnityPerMaterial)` (SRP Batcher) [SH004]; prefer `shader_feature_local`
  over `multi_compile` [SH007].
- Screen-space effects must be per-eye correct (use the pipeline's stereo-aware samplers/macros) and checked in XR
  captures of both eyes.
- Stencil bits the project reserves: `<STENCIL_RESERVED>`; any other stencil use takes a free bit.
- Materials are created by code/CLI (`unity command material ...` or a builder), never hand-written YAML.

## XR shader allowlist [XR001]

Every material a game scene/prefab uses must have a shader whose name starts with a prefix in the allowlist of the kit lint
(`XR_SHADER_ALLOW` in `tools/lint/lint.py`; extra prefixes: `XR_SHADER_EXTRA` in the profile). Why: built-in-pipeline CG shaders drew **nothing** under XR single-pass instanced while a mono
camera still showed them (the settings menu was invisible in XR for a whole phase). Add a prefix only with an XR
capture showing that shader rendering.
