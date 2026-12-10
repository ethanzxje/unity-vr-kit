# vr-environment — confirmed facts and sources

Read via Context7 from the Unity 6 manual (docs.unity.com, engine manual 6000.6 pages, read 2026-12-10). The project
may run an older Unity 6 minor: check its version (`ProjectSettings/ProjectVersion.txt`) before relying on a
version-specific feature (marked below).

## Render pipeline feature support (page: render-pipelines/choose-a-render-pipeline/feature-comparison)

| Feature | URP | HDRP |
|---|---|---|
| Volumetric clouds | No | Yes |
| Linear / Exponential / Exponential Squared fog | Yes (Lighting / Graphics settings) | Exponential only (Fog override) |
| Local volumetric fog, fog/atmospheric scattering | No | Yes |
| Water system (incl. foam, caustics, underwater) | No | Yes |
| Reflection probes: box projection | Yes | Yes |
| Reflection probes: blending | Yes, set in the URP asset: blends sky + 1 local probe, or 2 probes without sky | Yes, no limit |
| Reflection probes: sphere projection, per-probe resolution | No | Yes |
| Planar reflection probes, reflection proxies | No (migration page: "URP doesn't support Reflection Proxies or Planar Reflection Probes") | Yes |

- Auto Exposure: not available in URP (post-processing effect availability reference; HDRP→URP lighting migration
  page: "URP doesn't support automatic exposure").
- URP tonemapping modes: Neutral and ACES (hdr-in-urp/hdr-output).
- Screen-space reflections in URP: not listed as a URP feature on the pages read — **confirm with xr-docs-research**
  before planning on it.

## Sky

- Procedural Skybox shader: the sun disk uses the rotation of the light set as **Sun Source** in Lighting window →
  Environment; rotating that directional light gives a simple day-night cycle (creating-environments/sky/skybox-shaders).
- Custom shaders sample reflection probes or the skybox with `GlossyEnvironmentReflection(...)` from
  `Packages/com.unity.render-pipelines.universal/ShaderLibrary/GlobalIllumination.hlsl`; outside every probe volume
  URP samples the skybox; in URP probe contribution is evaluated per pixel when blending is on.

## Untethered XR (Quest) URP settings (page: xr/graphics/untethered-device-optimization)

Unity's list: Vulkan; OpenXR plugin; render graph; Forward rendering; on-tile post-processing; avoid geometry
shaders; MSAA ("2X MSAA … good balance", MSAA only with Forward/Forward+); disable depth priming; disable Opaque
Texture and Depth Texture (extra copies → extra GMEM loads); depth input attachment instead of the Depth Texture
when an effect needs depth (DirectX 12 and Vulkan only); disable SSAO; disable HDR ("most untethered XR devices don't
support HDR rendering"); resolution scaling; Meta Quest build profile shader optimization; Adaptive Performance;
avoid GPU Resident Drawer.
- On-tile post-processing: added in Unity 6.3 (whats-new/unity63); before 6.3 Unity recommends disabling
  post-processing on untethered XR.
- Depth Texture Mode "After Transparents" can cut memory bandwidth on mobile (urp-universal-renderer).

## Upscaling

- STP (Spatial-Temporal Post-processing): URP asset → Quality → Upscaling Filter; needs compute (Shader Model 5.0),
  not on OpenGL ES; forces TAA; stays active at Render Scale 1.0; not compatible with URP Dynamic Resolution (only
  Render Scale). Behaviour and cost in XR stereo: **confirm with xr-docs-research** before using it in VR.

## Lighting modes (lighting-mode page)

| Mixed light mode | Direct | Indirect | Static shadows beyond Shadow Distance |
|---|---|---|---|
| Baked Indirect | realtime | baked | none |
| Shadowmask | realtime | baked | baked (≤ 4 overlapping mixed lights per object) |
| Distance Shadowmask | realtime | baked | baked; realtime inside Shadow Distance (most expensive) |
| Subtractive | realtime for dynamic, baked for static | baked | baked (cheapest; one directional light's realtime shadows) |

Unity: Shadowmask + Light Probes is the suggested balance of fidelity and performance (shadows-in-urp/shadows-optimization).

## Not confirmed here (look up before stating as fact)

- GPU cost of any element on Quest 3/3S or on a given PC GPU — measure (skill `performance`).
- Whether a given third-party sky/cloud/water package renders correctly in single-pass instanced XR — prove it with
  XR captures of both eyes before adding its prefix to `XR_SHADER_EXTRA`.
