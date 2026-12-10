# VR graphics settings — reference

Research 2026-12-10 (Unity docs 6000.6 pages where the 6000.3 URL was missing; URP 17.3 API; Meta docs). "Inference"
= not confirmed by a source: test it on the real stack before relying on it.

## 1. What can change at runtime (URP 17.3)

- `XRSettings.eyeTextureResolutionScale` is HDRP-only; in URP use `UniversalRenderPipelineAsset.renderScale`, which
  reallocates the eye texture (expensive, never per frame). [U-XRRES]
- `XRSettings.renderViewportScale` (0..1) works in URP without reallocation — the tool for dynamic resolution. It
  applies only when URP renders straight into the eye texture (no post-processing, or HDR on), applies next frame, not
  with deferred, and is a hint: read `XRSettings.appliedRenderViewportScale`. [U-XRRES][U-VPS] Whether Link honours
  it: test.
- URP 17.3 asset setters: `msaaSampleCount`, `renderScale`, `shadowDistance`, `shadowCascadeCount`,
  `mainLightShadowmapResolution`, `supportsHDR`, `maxAdditionalLightsCount`; getter only: `supportsSoftShadows`,
  `additionalLightsRenderingMode` (use per-level URP assets for those). [U-URP17] In newer URP the shadow distance /
  cascade setters become no-ops (moved to a shadows Volume override) [G-DEPR] — guard tests must check the value takes
  effect.
- MSAA under OpenXR at runtime: undocumented; the older XR doc says an eye-texture MSAA change reallocates next frame
  and is expensive [U-MSAA] → treat as Reallocating (inference).
- `QualitySettings.SetQualityLevel(i, applyExpensiveChanges)`: expensive when anti-aliasing differs; `false` for live
  changes [U-QS].

| Setting | Runtime API | Hitch? | Apply |
|---|---|---|---|
| Render scale | `asset.renderScale` | yes (realloc) | fade |
| Dynamic resolution | `XRSettings.renderViewportScale` | no | any frame boundary |
| MSAA | `asset.msaaSampleCount` | probably (inference) | fade |
| Shadow distance / cascades | asset setters (verify) | low (inference) | live |
| Shadow resolution | `asset.mainLightShadowmapResolution` | atlas realloc (inference) | fade |
| Additional lights | `asset.maxAdditionalLightsCount` | low (inference) | live |
| HDR | `asset.supportsHDR` / camera `allowHDR` | probably (inference) | fade |
| Bloom / SSAO / volumetrics | Volume override `active`, `ScriptableRendererFeature.SetActive` | low (inference); may change whether `renderViewportScale` applies | live |
| LOD bias | `QualitySettings.lodBias` | low (inference) | live |
| Texture mip limit | `QualitySettings.globalTextureMipmapLimit` | streaming churn (inference) | fade |
| Anisotropic filtering | `QualitySettings.anisotropicFiltering` | low (inference) | live |
| Quality level | `SetQualityLevel(i, false/true)` | expensive if AA differs | fade |

## 2. Refresh rate, pacing

- `OVRManager.display.displayFrequenciesAvailable`, `OVRPlugin.systemDisplayFrequency`, event
  `OVRManager.DisplayRefreshRateChanged` are documented for standalone Quest [M-FREQ]; on Link, refresh rate and
  render resolution are set in the Meta Horizon Link PC app (Devices → headset → Graphics preferences): 72/80/90/120 Hz,
  120 Hz on Quest 3 for PC VR, max render resolution 5408×2736 [W-LINK][M-LINKBLOG]. → Show the rate read-only.
- Desktop ASW halves to 45 Hz on missed frames on Rift and is on by default (test modes in the Oculus Debug Tool)
  [M-ASW]; whether it runs for Link on Quest 3 is not confirmed. Application SpaceWarp is Vulkan/standalone — skip on
  DX11/DX12 [M-APPSW].

## 3. Dynamic resolution, foveation

- XR resolution methods in URP: `renderViewportScale`, `renderScale`, and automatic viewport dynamic resolution with
  OpenXR [U-XRRES]. Unity's generic dynamic resolution on Windows needs DX12 (`SystemInfo.supportsDynamicResolution`)
  [U-DYN][U-DYN2]. On DX11: a `renderViewportScale` controller on GPU frame time (inference).
- Meta Fixed Foveated Rendering (`OVRManager.foveatedRenderingLevel`) is documented for Android/Vulkan only [M-FFR]
  → treat as unavailable over Link (inference).

## 4. In-VR panel (Meta skill `hz-unity-meta-quest-ui`)

World-space Canvas at scale 0.001, no CanvasScaler; 1.5–3 m away, never closer than 0.5 m; minimum sizes (canvas units
= mm): button 300×120, slider 600×80, toggle 120×120, spacing ≥ 50; text at 2 m ≥ 36, comfortable 48–56 (TextMeshPro,
no auto-size); contrast ≥ 4.5:1, opaque background; ray for menus, poke under 0.8 m
(`QuickActionsAPI.AddRayCanvasInteraction` / `AddPokeCanvasInteraction`, Pointable Canvas Module + interaction rig).

## 5. Presets, auto-detect, storage

- Half-Life: Alyx benchmarks CPU/GPU/memory on first launch to pick a preset; it has an overall Fidelity preset plus
  Texture Quality, foveated rendering under advanced performance; render resolution stays in SteamVR [W-ALYX].
  Kayak VR: Mirage players report a top "Cinematic" preset, advanced graphics, pixel density and MSAA options (player
  posts only) [W-KAYAK].
- `FrameTimingManager` works on Windows DX11/DX12; for XR it is listed only for GLES/Vulkan (partial); results lag 4
  frames and GPU time can read 0 [U-FTM] → fall back to averaged frame time / runtime stats (inference).
- Storage: JSON in `Application.persistentDataPath` per machine (inference: versioned, easy reset).

## Gaps to test on the stack

MSAA change under OpenXR; `renderViewportScale` honoured over Link; `FrameTimingManager` GPU time in PC VR; URP 17.3
shadow setters taking effect; `OVRPlugin.systemDisplayFrequency` over Link.

## Sources

- [U-XRRES] docs.unity.com/en-us/engine/6000.6/manual/xr/graphics/resolution-scaling
- [U-VPS] docs.unity.com/en-us/engine/6000.6/script-reference/unityengine/xr/xrsettings/renderviewportscale
- [U-URP17] docs.unity3d.com/Packages/com.unity.render-pipelines.universal@17.3/api/UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset.html
- [G-DEPR] github.com/unity-technologies/graphics/blob/master/Packages/com.unity.render-pipelines.universal/Runtime/Deprecated.cs
- [U-QS] docs.unity.com/en-us/engine/6000.6/script-reference/unityengine/qualitysettings/setqualitylevel
- [U-MSAA] docs.unity3d.com/ScriptReference/XR.XRDevice.UpdateEyeTextureMSAASetting.html
- [U-DYN] docs.unity.com/en-us/engine/6000.6/manual/cameras/resolution-scale/dynamic-resolution/introduction
- [U-DYN2] docs.unity.com/en-us/engine/6000.6/script-reference/unityengine/systeminfo/supportsdynamicresolution
- [U-FTM] docs.unity.com/en-us/engine/6000.6/manual/analysis/graphics-performance-profiling/profile-rendering/frame-timing-manager/manager
- [M-FREQ] developers.meta.com/vr/documentation/unity/unity-set-disp-freq/
- [M-LINKBLOG] developers.meta.com/vr/blog/meta-quest-link-improvements/
- [M-ASW] developers.meta.com/vr/documentation/native/pc/asynchronous-spacewarp/
- [M-APPSW] developers.meta.com/vr/documentation/unity/unity-asw/
- [M-FFR] developers.meta.com/vr/documentation/unity/unity-fixed-foveated-rendering/
- [W-LINK] meta.com/help/quest/articles/fix-a-problem/troubleshooting-oculus-link/issues-with-usb-3-oculus-link/ ; meta.com/help/quest/2831832940413567/ ; uploadvr.com/how-to-oculus-link-best-quality/
- [W-ALYX] mixed-news.com/en/half-life-alyx-pc-foveated-rendering-steam-frame-update/
- [W-KAYAK] steamcommunity.com/app/1683340/discussions/0/5276582532036422676
