# ComfyUI_Seedance

**Language: [Simplified Chinese (Default)](README.md) | English**

ComfyUI nodes for video, image, audio, speech, music, and 3D generation through [api.seedance.nz](https://api.seedance.nz). The plugin supports local ComfyUI media inputs, asynchronous task polling, resilient result downloads, standard seed controls, error skipping, and optional concurrent execution.

## Nano Banana 3

**Transparent PNG**: [standard](examples/zhenzhen-image-nb-3透明背景.json) · [lowprice](examples/zhenzhen-image-nb-3-lowprice透明背景.json). Set `background` after the seed controls for generation or editing. The default `opaque` keeps legacy RGB output. With `transparent`, connect the RGBA image directly to Save Image. The original PNG is also preserved under `output/seedance/`. The regular node exposes `mask` (inverse alpha, 1 for transparent) and `local_path` (transparent mode only). The concurrent image collector retains RGBA. Split the alpha channel before any RGB-only node. [ZZAI API reference](https://www.zzai.app/docs/nano-banana-3.html).

The standalone `Zhenzhen Image Nano Banana 3` node supports [text-to-image](examples/zhenzhen-image-nb-3文生图.json) and [reference editing](examples/zhenzhen-image-nb-3图像编辑.json). Connect up to 14 references in socket order; each connection reveals the next socket. The API returns one image at 1K, 2K, 4K or 8K. The node also has a concurrent submit variant. The ComfyUI seed only controls local caching and is not sent to the API.

### H3 fast character replacement and Nano Banana 3 layers

- [MiniMax H3 fast character replacement](examples/minimax-h3-comfyui-charswap-fast-token.json) takes one single-person reference image and one single-person MP4; select 5–15 seconds within the source duration. No prompt is needed. Concurrent video submit is supported.
- [Nano Banana 3 layer decomposition](examples/zhenzhen-image-nb-3-layer-decomposition.json) splits one image into 3–6 aligned PNG layers, with optional per-layer descriptions. The node saves the original files and outputs ordered images and masks, background first and transparent foregrounds above it.

### Nano Banana 3 Lowprice

The standalone node supports [text-to-image](examples/zhenzhen-image-nb-3-lowprice文生图.json) and [reference editing](examples/zhenzhen-image-nb-3-lowprice图像编辑.json), with 1K, 2K, 4K and 8K, automatic aspect ratio, and up to 14 ordered references (10 MB each when uploaded). The ComfyUI seed only controls caching and is not sent to the API. Standard Nano Banana 3 and layer decomposition are unchanged.

### LTX overlay cleanup and FLUX 3.1 Video

- [LTX cleanup](examples/ltx-subtitle-watermark-remove.json) accepts one authorized 5–20 second MP4/MOV clip and does not need a prompt or requested output duration.
- FLUX 3.1 Video: [text](examples/flux-3.1-video-text.json), [first frame](examples/flux-3.1-video-frame.json), and [mixed references](examples/flux-3.1-video-reference.json). It supports 5–20 seconds, 720p through 4K, and always generates audio. Mixed references support up to eight media inputs in total. Auto treats one image as the first frame; select reference when that image is only a reference.

### Seedance 2.0 / 2.5 Discount and Nano Banana 3 Lowprice Layers

- **Seedance 2.0 Discount**: [text](examples/seedance-2.0-discount-t2v.json), [first/last frame](examples/seedance-2.0-discount-i2v.json), and [multimodal (single-image example)](examples/seedance-2.0-discount-multi.json). 480p/720p, 4–15 seconds. Multi supports nine images, three videos and three audio clips at most, with 12 references in total and up to 15 seconds of combined reference video.
- **Seedance 2.5 Discount**: [text](examples/seedance-2.5-discount-t2v.json), [first/last frame](examples/seedance-2.5-discount-i2v.json), and [mixed references](examples/seedance-2.5-discount-multi.json). 480p/720p, 4–30 seconds or up to 20 seconds with a reference video. Multi supports up to 30 images, 10 videos and 10 audio clips, with a combined 30-second reference video and audio limit. Both nodes offer concurrent submission, without draft mode, automatic duration or upstream seed.
- **[Nano Banana 3 Lowprice Layers](examples/zhenzhen-image-nb-3-layer-decomposition-lowprice.json)**: split one image into 3–6 ordered PNG layers at 1K, 2K or 4K, with optional descriptions. The workflow joins alpha and saves all layers. ComfyUI seed only controls caching; the original decomposition node is unchanged.

## v0.28.39 - 2027-01-01

Enter your own key in **Seedance API Config** and select local media in the loader nodes. Connect a reference to reveal the next slot. The image and video generators also have concurrent submit variants.

| Workflow | Usage |
| --- | --- |
| Qwen Audio 4: [Speech](examples/qwen-audio-4-tts.json) · [Transcription](examples/qwen-audio-4-asr.json) | Synchronous audio or text. Speech supports WAV, MP3 and speed. Transcription takes an AUDIO input. |
| Qwen Image 3.5: [Text to image](examples/qwen-image-3.5-t2i.json) · [Image editing](examples/qwen-image-3.5-i2i.json) | Edit with 1–10 references. Generate 1–6 images using automatic, ratio or custom sizing. Consistent editing and transparent output are mutually exclusive. |
| [MJ 2.5D](examples/comfyui-mj-25d.json) | Text to image with megapixel and scale controls. Separate from Midjourney V9. |
| [Drama Script](examples/drama-script.json) | Connect 1–100 subtitled episodes of equal dimensions. Inline text is saved as Markdown; see local_paths for files. |
| [Smart Erase](examples/smart-erase.json) · [Astra FI](examples/comfyui-astra-fi.json) | Manual erasing takes time or rectangle rules. Interpolation requires a target above the source rate, up to 120 fps. |
| H3 avatars: [Dasiwa Avatar](examples/comfyui-h3-dasiwa-avatar.json) · [Singularity V3](examples/comfyui-h3-singularity-v3.json) | 1–3 images and an audio clip long enough for the selected duration. |
| Reference video: [EverWorld Omni 1](examples/comfyui-everworld-omni-1.json) · [Dasiwa V6](examples/comfyui-h3-dasiwa-v6.json) | 1–2 and 1–9 images, respectively. |
| [H3 Video Edit](examples/comfyui-h3-video-edit.json) | MP4 + 1–4 images. Separate primary and optional comparison outputs. |
| [MAGI 2.5](examples/magi-2-5.json) | Text or up to 50 images, 10 videos and 10 audio clips. Images are references, not keyframes. Use @Image1, @Video1 and @Audio1. |
| Seedance 2.6 Discount: [Text to video](examples/seedance-2.6-discount-t2v.json) · [Image to video](examples/seedance-2.6-discount-i2v.json) | 4–30 s, 720p, 1080p, 2k or 4k. Image mode follows the first frame; optional last frame must match its ratio. Separate from LowPrice. |

## v0.28.38 - 2026-12-30

- Fixed [#4](https://github.com/T8mars/ComfyUI_Seedance/issues/4): the Windows adapter could skip the default Requests CA bundle, breaking uploads when the OS lacked an issuer. By default the plugin now uses the Requests bundle alongside Windows trust, keeps verification enabled and respects custom CA settings.
- Midjourney Imagine now offers V9 with Fast, HD and thinking on the regular and concurrent image nodes. Includes five examples. The default remains 8.2, and existing workflows need no changes.
- **V9 verification**: local parameter, wiring and workflow reload tests passed. Live requests, including the provider's example, were accepted but ended in failure. Image generation and downstream 4K upscaling remain unverified.

### Midjourney V9

Select **Imagine → Model version 9** in the regular Midjourney node or the concurrent image submit node. The speed selector switches to Fast. The default remains 8.2; existing workflows retain their settings.

- [Imagine](examples/midjourney-v9-imagine.json) · [Reference](examples/midjourney-v9-reference.json) · [HD](examples/midjourney-v9-hd.json) · [Thinking](examples/midjourney-v9-thinking.json) · [HD + thinking](examples/midjourney-v9-hd-thinking.json). Each example saves all four image outputs.
- HD accepts ratios from 1:4 to 4:1 and can run with thinking. V9 omits quality. Remove draft, Niji, character/depth references, stop and conflicting prompt flags. For `--v 9`, select `unset`. Use `fast` for a linked speed input.
- Imagine and Edits accept style URLs, numeric codes or `random` in `sref`, and space-separated moodboard codes in `personalize`.
- Variation, reroll and upscale use the source `task_id`, not a new version. U1–U4 select an image; for 4K use the matching `customId` only if returned in `buttons_json`. V9 does not support pan, zoom, inpaint or remix. Connect the resulting image to Edits with version 8.2 for editing.
- Provider docs: [Versions and follow-ups](https://www.zzai.app/docs/mj-overview.txt) · [Imagine parameters](https://www.zzai.app/docs/mj-imagine.txt)

## v0.28.37 - 2026-12-28

- Restored the API key button on generation nodes installed through Comfy Registry. The extension now detects the installed folder instead of requiring the name `ComfyUI_Seedance`.
- Restored legacy seed-control handling for non-default folder names. Restart ComfyUI and hard-refresh the browser after updating. No folder renaming or workflow edits are needed.

## v0.28.36 - 2026-12-28

- Nano Banana 3 Standard and Lowprice now support `background=transparent`. Save RGBA PNGs directly, including from the concurrent collector. Regular nodes also return a mask and the original file path. Existing workflows default to `opaque`.
- Added 8K to Standard, updated four generation and editing workflows, and added transparent examples for [Standard](examples/zhenzhen-image-nb-3透明背景.json) and [Lowprice](examples/zhenzhen-image-nb-3-lowprice透明背景.json).
- Fixed misaligned seed controls and aspect ratios in examples, and restored widget values on loading older Midjourney workflows.

## v0.28.35 - 2026-12-26

Kling 4.5 multi-image references, Seedance 2.6 Global Flash, LLM and 19 standalone nodes

### Kling 4.5 Preview · multi-image references

- [Reference example](examples/kling-v4.5-preview-i2v-reference.json): select I2V → `generation_type = reference`. Connect 1–9 images in order. Each connection reveals the next socket. Refer to them as `Image 1`, `Image 2`, etc. Two images are still references in this mode. Choose the output aspect ratio separately.
- Existing workflows default to `frame`: first frame required, last frame optional, aspect ratio follows the first frame. Both modes require a prompt. The new duration range is 4–45 seconds; old 3-second examples load at 4 seconds. Watermark is no longer sent.
- [References → 480p draft → 1080p](examples/kling-v4.5-preview-draft-to-video-reference.json): conversion uses only the task ID from a successful 480p preview created on the same account within 14 days. To change references, generate another draft.

Select the new models in the existing **Seedance 2.6** and **LLM API** nodes. Import any of the 28 examples, fill in the API configuration and replace the example media as needed. The 17 new image and video nodes also have concurrent submit variants.

| Feature | Workflows |
| --- | --- |
| Seedance 2.6 Global Flash | [Text](examples/seedance-2.6-global-flash-t2v.json) · [Image](examples/seedance-2.6-global-flash-i2v.json) · [Multimodal](examples/seedance-2.6-global-flash-multi.json) |
| Seedance 2.5 LowPrice | [Text](examples/seedance-2.5-lowprice-text.json) · [Image](examples/seedance-2.5-lowprice-image.json) · [Multimodal](examples/seedance-2.5-lowprice-reference.json) |
| LLM API | [Kimi K3.2 Flash text](examples/llm-moonshotai-kimi-k3.2-flash-text.json) · [HY4.1 Flash text](examples/llm-tencent-hy4.1-flash-text.json) · [HY4.1 streaming vision](examples/llm-tencent-hy4.1-flash-vision.json) |
| Image generation and editing | [MOSS Guanlan](examples/comfyui-moss-guanlan.json) · [Qwen 2511 try-on](examples/comfyui-qwen-2511-tryon.json) · [FLUX.2 Klein inpaint](examples/comfyui-flux-2-klein-inpaint.json) |
| Multiple outputs | [Character card](examples/comfyui-character-card.json) · [Anime to photo](examples/comfyui-anime-to-photo.json) |
| Speech | [IndexTTS2](examples/comfyui-indextts2.json) · [VoxCPM2](examples/comfyui-voxcpm2.json) |
| H3 SelfLift | [Avatar](examples/comfyui-h3-selflift-avatar.json) · [Scene](examples/comfyui-h3-selflift-scene.json) · [Dual](examples/comfyui-h3-selflift-dual.json) · [MV](examples/comfyui-h3-selflift-mv.json) |
| H3 video | [Audio](examples/comfyui-h3-audio.json) · [Character swap](examples/comfyui-h3-character-swap.json) · [Person swap](examples/comfyui-h3-person-swap.json) · [Standalone](examples/comfyui-h3-continue-standalone.json) · [Continue](examples/comfyui-h3-continue.json) |
| Motion and depth | [Wan Dance](examples/comfyui-wan-animate-dance.json) · [Wan Motion](examples/comfyui-wan-animate-motion.json) · [DepthCrafter](examples/comfyui-depthcrafter.json) |

- **Video:** Global Flash supports 480p, 720p and native1080p. Multimodal inputs appear progressively, up to 10 images, 5 videos and 5 audio clips. Seedance 2.5 LowPrice supports 720p for 4–30 seconds with text, up to 30 images and 10 audio clips. It does not accept video or first/last frames.
- **Motion:** Enable `context_enabled` to connect the previous H3 clip to `previous_video`. Person Swap always takes its source in `video1` (640×360, audio track, 24 fps, matching duration). For H3 Character Swap or Wan Motion, use an unobstructed portrait and a single performer. Drawings may not be detected. Wan Dance requires 49 frames at 512×512 and 24 fps.
- **Images:** Connect a 3:4 portrait before the garment for try-on. Inpaint uses a 1024×1024 image and mask; white is repainted, black is retained. Character Card saves the card, close-up and three-view sheet separately. Anime to Photo saves six results and a separate comparison.
- **Chat and speech:** Kimi accepts text only; HY also supports images. Provide authorized voice and emotion samples in that order for IndexTTS2, or just a voice sample for VoxCPM2. Use 3–8 seconds per clip at 16–48 kHz and 1–48 characters of text.
- **Timeouts:** New video nodes wait up to 180 seconds by default for the submission response. If no task ID arrives, check the dashboard before submitting again.

## v0.28.34 - 2026-12-24

### Tudou Drama, image and video, embeddings, speech and decisions

Drop a JSON example into ComfyUI and enter your key in Seedance API Config. Select a local image, video or audio clip wherever a loader appears.

| Node | Examples | Usage |
| --- | --- | --- |
| MiniMax H3 Turbo · Tudou Drama | [Text](examples/minimax-h3-turbo-se-tudou-drama-text.json) · [Image + audio](examples/minimax-h3-turbo-se-tudou-drama-reference.json) | 3–15 s. Reference up to 9 images and 3 clips (15 s of audio total) in connection order with `<Picture 1>` and `<Audio 1>`. |
| MOSS + Krea 2 | [Text to image](examples/comfyui-moss-krea2.json) | Choose 1K, 2K or 4K for a single PNG. |
| Aliyun | [Video super-resolution](examples/aliyun-video-superres.json) | Double the width and height of an MP4/MOV. Set output bitrate to 1–20 Mbps. |
| Seedance LLM · `zhenzhen-sn-5.6` | [Text](examples/llm-zhenzhen-sn-5.6-text.json) · [Vision](examples/llm-zhenzhen-sn-5.6-vision.json) | Supports streaming. Leave `reasoning_effort` at the API default or choose low, medium or high. |
| Seedance LLM · `zhenzhen-op-5.6` | [Text](examples/llm-zhenzhen-op-5.6-text.json) · [Vision](examples/llm-zhenzhen-op-5.6-vision.json) | Supports streaming. Leave `reasoning_effort` at the API default or choose low, medium or high. |
| SubQ Snap 1.3 | [Text](examples/zhenzhen-subq-snap-1.3-text.json) · [Vision](examples/zhenzhen-subq-snap-1.3-vision.json) | Supply a state, a JSON question map and up to 16 images. Read choice, yes/no and score results from `answers_json`. |
| Inworld TTS 2 | [Standard](examples/inworld-tts-2.json) · [Flash](examples/inworld-tts-2-flash.json) | 499 voices with speed control. Flash preserves but does not send the standard model’s instructions. |
| Voxtral Mini TTS 3.1 | [Speech](examples/voxtral-mini-tts-3.1.json) | 66 voices. Use inline controls such as `[pause]`. |
| Inworld STT 1.5 | [Transcription](examples/inworld-stt-1.5.json) | Select `verbose_json` for word timestamps in `response.words`. |
| Voxtral Transcribe 3.1 | [Mini](examples/voxtral-mini-transcribe-3.1.json) · [Small](examples/voxtral-small-transcribe-3.1.json) | Select `verbose_json` for sentence timestamps in `response.segments`. |

### Seedance Embeddings

Use this node for retrieval and similarity, not chat. Choose `text` for one passage, `lines` for one item per nonblank line, or `json` for a string array such as `["red bicycle","blue bicycle"]`. The examples preview `summary`. Connect `vectors_json` for a matrix in input order, with one row even for a single input. Use the same model for indexing and querying.

- [baai/bge-m3](examples/embedding-baai-bge-m3.json) · Batch
- [qwen/qwen3-embedding-4b](examples/embedding-qwen-qwen3-embedding-4b.json) · Batch
- [qwen/qwen3-embedding-8b](examples/embedding-qwen-qwen3-embedding-8b.json) · Batch
- [zhenzhen/gm-embedding-001](examples/embedding-zhenzhen-gm-embedding-001.json) · Batch
- [zhenzhen/gm-embedding-2](examples/embedding-zhenzhen-gm-embedding-2.json) · Batch
- [zhenzhen/pplx-embed-v1-0.6b](examples/embedding-zhenzhen-pplx-embed-v1-0.6b.json) · Single
- [zhenzhen/text-embedding-3-large](examples/embedding-zhenzhen-text-embedding-3-large.json) · Batch
- [zhenzhen/text-embedding-3-small](examples/embedding-zhenzhen-text-embedding-3-small.json) · Batch
- [zhenzhen/text-embedding-ada-002](examples/embedding-zhenzhen-text-embedding-ada-002.json) · Batch
- [zhenzhen/voyage-4-lite](examples/embedding-zhenzhen-voyage-4-lite.json) · Single

## v0.28.33 - 2026-12-22

### Seedance 2.6 LowPrice examples

Both variants now have three examples. The original LowPrice model gains an image reference workflow, and the Flash workflow now uses the same multimodal reference label. Existing filenames and connections are unchanged.

| Model | Prompt only | Image (not a start frame) | Image, video and audio |
| --- | --- | --- | --- |
| LowPrice | [Text to video](examples/seedance-2.6-lowprice-text.json) | [Image reference](examples/seedance-2.6-lowprice-image.json) | [Multimodal reference](examples/seedance-2.6-lowprice-reference.json) |
| Flash LowPrice | [Text to video](examples/seedance-2.6-flash-lowprice-text.json) | [Image reference](examples/seedance-2.6-flash-lowprice-image.json) | [Multimodal reference](examples/seedance-2.6-flash-lowprice-reference.json) |

## v0.28.32 - 2026-12-21

### Muse Glimmer 1.5, Seedance 2.6 Flash LowPrice and Lyria 4

- **Seedance LLM**: select `zhenzhen/muse-glimmer-1.5` in the existing node for [text chat](examples/llm-zhenzhen-muse-glimmer-1.5-text.json) or [streamed image analysis](examples/llm-zhenzhen-muse-glimmer-1.5-vision.json). This model supports up to 943718 output tokens.
- **Seedance 2.6 LowPrice**: select `seedance-2.6-flash-lowprice` in either the regular or concurrent submit node. The original model remains the default. Flash supports 4–30 seconds at 720p or 1080p with up to 10 images, 5 videos and 5 audio clips. Connect each input to reveal the next. Images are references, not start or end frames. Examples: [text](examples/seedance-2.6-flash-lowprice-text.json) · [image reference](examples/seedance-2.6-flash-lowprice-image.json) · [multimodal reference](examples/seedance-2.6-flash-lowprice-reference.json).
- **Lyria 4**: use the standalone `zhenzhen/lyria-4` node for [text to music](examples/zhenzhen-lyria-4-text.json) or [instrumental guidance](examples/zhenzhen-lyria-4-reference.json). Optionally supply one local `AUDIO` input or a public HTTPS URL, not both. Use a 3–300 second instrumental MP3/WAV with no singing or speech (10 MiB upload limit). The node saves the original 48 kHz stereo MP3. Connect `audio` to Preview Audio or read the local file path from `audio_path`.

Examples leave the key blank. After importing, configure your API key and choose your own files in the media loaders.

## v0.28.31 - 2026-12-20

### MOSS Portrait, Wonder 3.5, Seedance 2.6 LowPrice and GM Helium

- [MOSS Portrait](examples/comfyui-moss-portrait.json) takes a 1–4,000 character prompt and returns one PNG. The default aspect ratio is 3:4.
- [Wonder 3.5](examples/comfyui-wonder-3.5.json) takes one RGB image without alpha and no prompt. Each edge must be 64–8192 pixels, with at most 32 MP, a 10:1 maximum aspect ratio and an uploaded PNG up to 20 MB. Select 2k or 4k for a 2048 or 4096 pixel output long edge.
- The standalone Seedance 2.6 LowPrice node supports [text](examples/seedance-2.6-lowprice-text.json), [image reference](examples/seedance-2.6-lowprice-image.json) and [multimodal reference](examples/seedance-2.6-lowprice-reference.json), 4–30 seconds, 720p or 1080p (default 5 seconds at 720p). Images are references, not keyframes. Connect each source to reveal the next slot, up to 30 images, 10 videos and 10 audio clips. Clips must be at least 2 seconds each. Video and audio have separate 30-second totals.
- Select `zhenzhen/gm-helium` in Seedance LLM API for [text chat](examples/llm-zhenzhen-gm-helium-text.json) or [streaming vision](examples/llm-zhenzhen-gm-helium-vision.json). Its 65,536 output tokens include reasoning.
- All three new generation nodes also have concurrent submit variants. Set your key in Seedance API Config and select your local files in any loader nodes before running an example.

## v0.28.30 - 2026-12-19

### Seedance 2.6, MAGI-2 per task, StepAudio 3 and Gemini Decision

- **Seedance 2.6**: one selector for Flash, Standard and Global Standard, each with [text](examples/seedance-2.6-flash-t2v.json), [first/last frames](examples/seedance-2.6-standard-i2v.json) and [multimodal](examples/seedance-2.6-standard-multi.json) modes. Choose 4–30 seconds. I2V follows the first frame. Connect each reference to reveal the next. Flash supports up to 10 images / 5 videos / 5 audio clips, Standard and Global support 30 / 10 / 10.
- [Extend](examples/seedance-2.6-standard-multi-extend.json) and [Global edit](examples/seedance-2.6-global-standard-multi-edit.json) require video input and follow its aspect ratio. Only Global supports automatic duration, a model seed and last-frame data in the response. Other seeds control local caching. Global is unavailable in mainland China.
- **MAGI-2 per task**: [text](examples/magi-2-per-task-text.json) or [references](examples/magi-2-per-task-reference.json) at 1080p. Use @Image1, @Video1 and @Audio1, up to 10 images / 5 videos / 3 audio clips. Images are not keyframes. Both video nodes have concurrent submit variants.
- **StepAudio 3**: [TTS](examples/stepfun-stepaudio-3-tts.json) offers seven voices. Connect its AUDIO to [ASR Max](examples/stepfun-stepaudio-3-asr-max.json) to transcribe. [Gemini Decision](examples/zhenzhen-gm-decision-latest.json) takes state and questions JSON and returns all answers, the first choice and the raw response without using chat.
- Choose the matching [example](examples/), enter your own API key and select local media in the loader nodes.

## v0.28.29 - 2026-12-18

### Suno V6.1 Wild, Muse 2 and subtitle removal

- **Suno**: Select `suno-generation` → `v6.1-wild` to [generate music](examples/suno-v6.1-wild-generation.json). Use `suno-download` with a [completed track](examples/suno-download-existing.json) or [connect both nodes](examples/suno-download-linked.json). Set the source task ID from the same account and a one-based track index. Select any combination of MP3, M4A and WAV in `formats`. Original files are saved in the output directory; `result_paths` lists them in order. The first two formats also have audio outputs. Legacy `suno-wav` remains available.
- **Muse Image 2**: [text](examples/zhenzhen-image-muse2-text.json) or [edit](examples/zhenzhen-image-muse2-edit.json), with 1K, 2K and 4MP options. **Muse Video 2**: [text](examples/zhenzhen-video-muse2-text.json), [first frame](examples/zhenzhen-video-muse2-frame.json) or [references](examples/zhenzhen-video-muse2-reference.json), 4–30 seconds at 720p with audio. Both nodes progressively reveal up to ten image inputs (11 MiB total as PNG). In video mode, `auto` anchors the first image; `reference` does not.
- **Volc subtitle erase**: [standard](examples/volc-subtitle-erase-standard.json) or [high precision](examples/volc-subtitle-erase-high-precision.json). Connect one MP4, MOV, M4V or WEBM up to 500 MB. Only high precision offers subtitle versus all-text removal and size versus quality preferences. All three new nodes support concurrent submission.

## v0.28.28 - 2026-12-16

- Added DeepSeek V4.1 Flash 1214 to `Seedance LLM API`, preserving the order and default of all 46 existing models.
- Added [text chat](examples/llm-deepseek-v4.1-flash-1214.json) and [streaming image analysis](examples/llm-deepseek-v4.1-flash-1214-vision-stream.json) workflows. The previous example generator no longer drops earlier models when the catalog grows.

## v0.28.27 - 2026-12-16

- **[Miaoshou shot splitting](examples/comfyui-miaoshou-segment-video.json)**: connect one MP4/MOV up to 120 seconds. Connect `clips` to Save Video to save all silent MP4 clips in source order. The node also returns URLs, local paths and a clip count. Each concurrent video slot carries all clips from its own job.
- **PixVerse V7**: [text](examples/pixverse-v7-text.json), [first frame](examples/pixverse-v7-frame.json), and [mixed references](examples/pixverse-v7-reference.json). Supports 3–60 seconds, 480p through 2k, and up to 30 images, five videos and five audio references.
- **Zhenzhen Ideogram 4.6**: [text](examples/zhenzhen-ideogram-4.6-text.json) and [image editing](examples/zhenzhen-ideogram-4.6-edit.json), with up to six image references and 1k/2k/4k. Separate from the existing Ideogram 4.6 nodes.
- **Kling 4.5 Preview**: [text](examples/kling-v4.5-preview-t2v.json), [first and last frame](examples/kling-v4.5-preview-i2v.json), and [480p draft to HD](examples/kling-v4.5-preview-draft-to-video.json). The conversion takes the draft task ID, not a media URL. The first frame is required, the last frame optional. Select reference for multiple images.
- **Suno**: `v6.1` is selectable without changing the existing `v6` default. The [example](examples/suno-v6.1-generation.json) saves both audio outputs. Twelve IDs were added to the LLM node. [Jev 1.14](examples/llm-typesafe-jev-1.14.json) uses synchronous structured decisions: use the prompt as the state and enter named questions in `decision_questions`.

## v0.28.26 - 2026-12-11

- Added two standalone Seedance 2.0 / 2.5 Discount nodes with concurrent video submission, covering six models for text, first/last frame, and multimodal input.
- Added [Nano Banana 3 Lowprice Layers](examples/zhenzhen-image-nb-3-layer-decomposition-lowprice.json) to split one input into 3–6 ordered PNG layers. Includes seven blank-key examples.
- The 2.0 multimodal example uses a verified single image; the image/video/audio trial returned a provider error. The 2.5 mixed-media trial succeeded.

## v0.28.25 - 2026-12-10

- Added standalone and concurrent [LTX overlay cleanup](examples/ltx-subtitle-watermark-remove.json) for one authorized 5–20 second video, without a prompt.
- Added standalone and concurrent FLUX 3.1 Video with [text](examples/flux-3.1-video-text.json), [first-frame](examples/flux-3.1-video-frame.json), and [mixed-reference](examples/flux-3.1-video-reference.json) modes, up to eight references in total, and audio output.

## v0.28.24 - 2026-12-10

- Added Nano Banana 3 Lowprice as a standalone and concurrent image node, with 1K, 2K, 4K and 8K, automatic aspect ratio, and up to 14 ordered reference images. Includes [text-to-image](examples/zhenzhen-image-nb-3-lowprice文生图.json) and [two-reference editing](examples/zhenzhen-image-nb-3-lowprice图像编辑.json) workflows. The existing NB3 and layer decomposition workflows remain compatible.

## v0.28.23 - 2026-12-09

- Added [MiniMax H3 fast character replacement](examples/minimax-h3-comfyui-charswap-fast-token.json) for one single-person image and one single-person MP4. No prompt is needed, and concurrent video submission is supported.
- Added [Nano Banana 3 layer decomposition](examples/zhenzhen-image-nb-3-layer-decomposition.json) for 3–6 ordered PNG layers with preserved transparency. The original Nano Banana 3 generation/editing node is unchanged.

## v0.28.22 - 2026-12-09

- Imagine and Edits now let you select Niji 7 and Niji 6 directly from the model-version menu, alongside v8.2, v7 and Niji 8, on both the regular and concurrent image nodes. Saved legacy version and toggle values, Describe, follow-up tasks, and video requests remain compatible.

## v0.28.21 - 2026-12-09

- Added the standalone Nano Banana 3 node (`zhenzhen-image-nb-3`) with 1K / 2K / 4K, up to 14 ordered references, and concurrent submission. Includes [text-to-image](examples/zhenzhen-image-nb-3文生图.json) and [two-reference editing](examples/zhenzhen-image-nb-3图像编辑.json) workflows.

## v0.28.20 - 2026-12-09

- A standalone Tripo H3.5 node for [text](examples/tripo-h-v3.5-text-to-3d.json), [single-image](examples/tripo-h-v3.5-image-to-3d.json) and [multiview](examples/tripo-h-v3.5-multiview-to-3d.json) generation, with GLB preview and saving. Multiview exposes all four ports and accepts 2–4 consecutive views in front, left, back, right order.
- Includes fast textures, delighting and separated white-model parts. Face limits follow geometry quality. Existing Tripo workflows and the 15-model node are unchanged.

## v0.28.19 - 2026-12-09

- A standalone HappyWan node and a concurrent submit node expose all 12 Standard and Prime models: domestic/global text, first/last-frame, and reference video.
- Reference mode supports up to 50 images, 10 videos and 10 audio clips. Edit follows the source duration and aspect ratio; Prime extend returns only the new segment. Prime also offers automatic duration.
- Examples: [text](examples/happywan-standard-t2v.json), [first/last frames](examples/happywan-global-prime-i2v.json), [mixed references](examples/happywan-prime-r2v.json), [edit](examples/happywan-global-standard-r2v-edit.json) and [extend](examples/happywan-global-prime-r2v-extend.json).

## v0.28.18 - 2026-12-07

- [RelayVSR ×2](examples/comfyui-relayvsr-x2.json) doubles both dimensions of one MP4/MOV. It returns 10-bit HEVC MP4; `detail` changes detail strength. The workflow preserves the codec. If the browser cannot preview HEVC, play the saved file locally.
- [BEN3 background removal](examples/comfyui-ben3-background-removal.json) processes one image without a prompt. The workflow combines the result with its alpha mask and saves a transparent PNG. Existing RMBG 3.0 workflows are unchanged.

## v0.28.17 - 2026-12-06

- The Seedance LLM selector adds Qwen4 35B A3B and MiniMax M4 and retains Muse Spark Open.
- RMBG 3.0 removes backgrounds and provides [a transparent PNG workflow](examples/comfyui-rmbg3-background-removal.json). FlashVSR+ upscales video to 2K, and Kandinsky ImageSR 2 upscales images to 2K or 4K.
- Vivix W1.2 groups four global tiers with text, first/last frame and multimodal references. PixVerse V6 Max groups domestic/global text-to-video and single-image input.
- New standalone nodes: [FLUX 3.1 generation](examples/flux-3.1-image.json) and [editing](examples/flux-3.1-image-edit.json), [Recraft V2](examples/recraft-v2.json), and [MAI Transcribe 2.5](examples/mai-transcribe-2.5.json) with language, timestamps and speaker options. Existing Whisper workflows are unchanged.

## v0.28.16 - 2026-12-03

### Midjourney model versions

In **Imagine** or **Edits**, use **Model version** to switch directly between v8.2, v8.1, v7, Niji 8, Niji 7, Niji 6, and other supported versions. This works on the ordinary node and the concurrent image submit node. Describe extracts text and does not accept an MJ version; neither does Blend. Follow-up actions such as upscale and variation work on the source task, and video uses a separate video type.

Existing workflows keep their saved version and legacy Niji toggle. The toggle still selects Niji 8 when the version is unset. Picking an explicit version in the menu turns off the legacy toggle unless it is connected. Remove any old version flags from the prompt before using the menu to switch versions.

- [Imagine](examples/midjourney-niji8-imagine.json) · [instruction editing (1–4 images)](examples/midjourney-niji8-edits.json) · [native HD](examples/midjourney-niji8-hd.json) · [24-image draft](examples/midjourney-niji8-draft.json)
- Niji 8 omits the quality widget from requests and rejects character/depth references and early stop. Draft is Imagine-only and cannot be combined with HD. The draft example saves the grid; URL and path lists remain available.

## v0.28.15 - 2026-12-02

### Hunyuan 3D 3.6, Seed Audio 1.5, Anima Base and LLM models

- Hunyuan 3D 3.6 exports GLB from [text](examples/hunyuan3d-v3.6-text-to-3d.json) or [1–8 views](examples/hunyuan3d-v3.6-image-to-3d.json), with face count, geometry and texture controls and optional extra asset URLs.
- Seed Audio 1.5 has separate [generation](examples/dola-seed-audio-1.5.json), [separation](examples/dola-seed-audio-1.5-separation.json), [dubbing](examples/dola-seed-audio-1.5-video-dubbing.json) and video voice-over nodes ([global](examples/dola-seed-audio-1.5-video-voice-over.json), [domestic](examples/doubao-seed-audio-1.5-video-voice-over.json)). Separation returns all stems and their metadata; dubbing returns video and standalone audio.
- [Anima Base](examples/Anima-base-t2i.json) is standalone text-to-image. The LLM selector adds [Muse Spark Open](examples/zhenzhen-muse-spark-open.json), [MiniMax M3](examples/minimax-minimax-m3.json) and [MiniMax M3.1 Flash](examples/minimax-minimax-m3.1-flash.json).

## v0.28.14 - 2026-11-29

### Moss Image JC

Select `moss-image-jc` from the `model` menu of the existing `Moss_Image` node. JC generates images from text at 1K, 2K or 4K and does not accept reference images. The [JC workflow](examples/moss-image-jc.json) uses 3:4 at 1K. Existing workflows still default to `moss-image` and retain their aspect ratios, reference links and cache seeds.

## v0.28.13 - 2026-11-29

Adds standalone MiniMax H3 Turbo 1MP, Ref 768p, and Wuxia 1440p nodes with five example workflows.

Three standalone nodes support 3–15 second clips, up to three audio references, and concurrent submission. Connected references are sent in ascending port order and addressed with `<Picture n>` and `<Audio n>`. Video references are not accepted. The `seed` is used only for ComfyUI caching.

- [Turbo 1MP](examples/minimax-h3-comfyui-turbo-1mp.json): 0–6 images at 672p / 736p / 768p, also with a [text-only example](examples/minimax-h3-comfyui-turbo-1mp-text.json).
- [Ref 768p](examples/minimax-h3-comfyui-ref-768p.json): 0–9 images at 480p / 672p / 736p / 768p, also with a [mixed reference example](examples/minimax-h3-comfyui-ref-768p-mixed.json).
- [Wuxia 1440p](examples/minimax-h3-comfyui-wuxia-1440p.json): 1–9 images at 480p / 768p / 1088p / 1440p, with an optional `wuxia` action mode.

## v0.28.12 - 2026-11-28

Adds separate Ideogram 4.6 text-to-image and image-editing nodes, both with concurrent submission support.

- [Text to image](examples/ideogram-v4.6.json): the transparent-background example joins `image` and `mask` with `JoinImageWithAlpha` before saving the PNG.
- [Image editing](examples/ideogram-v4.6-edit.json): connect the base image to `image1` and up to four additional references. A public `mask_url` matching the base image dimensions lowers that limit to three additional references. Masked or high-precision edits keep the source aspect ratio.
- The `seed` only controls ComfyUI caching and is not sent to the API. The `very_low` quality does not support `4k`. The concurrent receiver returns RGB only; use the regular node and the alpha connections in the example to save transparency.

## v0.28.11 - 2026-11-28

- `Seed_TTS_3_0` (`bytedance-seed/seed-tts-3-0`) adds 502 searchable official voices and a short-name or full-ID override. Supports delivery instructions and 0.5–2× speed. Returns 24 kHz mono WAV and native ComfyUI `AUDIO`, with a [blank-key example](examples/seed-tts-3-0.json).

## v0.28.10 - 2026-11-27

- `Anima_V1_T2I` (`Anima-v1-t2i`) takes a prompt and aspect ratio and returns one image. It accepts no reference images and its seed only controls the ComfyUI cache. Includes concurrent submission and a [blank-key workflow](examples/Anima-v1-t2i%E6%96%87%E7%94%9F%E5%9B%BE.json).

## v0.28.9 - 2026-11-26

- `Minimax_H3_ComfyUI_Digital_Human` accepts 1–3 views of the same person and one driving audio track, with duration in seconds or frames. The existing Digital Human Token node also exposes up to three image inputs and keeps its original audio socket and single-image workflows.
- `zhenzhen-image-gk-v15-edit` sends 1–5 references in socket order. The text-to-image mode of the shared node is unchanged.
- Blank-key examples: [Digital Human](examples/minimax-h3-comfyui-digital-human-3refs.json), [Digital Human Token](examples/minimax-h3-comfyui-digital-human-token-3refs.json), and [GK v1.5 Edit](examples/zhenzhen-image-gk-v15-edit-5refs.json). The expanded Token and GK limits follow the model update notice; full-capacity live generation has not been verified.

## v0.28.8 - 2026-11-25

- `Magi_2_Video` groups `magi-2` and `magi-2-global`: 1080p text, first/last frame, and mixed-reference video, with a native seed, audio toggle, and concurrent submission. Reference mode accepts up to 10 images, 5 video clips, and 5 audio clips.
- `Seedance_LLM_API` adds `moonshotai/kimi-k3.1-pro` and `zhenzhen/gk-4.7` to the existing text, image, and streaming paths. Includes 8 credential-free [example workflows](examples).

Live checks: domestic text-to-video and global mixed image/video/audio references both produced downloadable, decodable 1920×1080 MP4s with 120 frames. Kimi text and GK 4.7 streaming image Q&A succeeded. First/last-frame mode passed payload and ComfyUI queue validation without an additional live generation.

- `Kling_V4_Long_Image` generates a single full-length PNG at 1024 or 2048 pixels wide. Ecommerce requires one to three product images and offers three page lengths. Webpage mode accepts optional style and subject references.
- `Gemini_2_5_TTS` combines Pro and Flash with 30 voices and delivery instructions, producing WAV and native ComfyUI AUDIO.
- Four independent fixed-768p H3 nodes: WF, JY, Character Swap and Digital Human. WF/JY require 1-6 images and accept up to three audio tracks; JY also accepts one MP4. Character Swap requires 1-5 images and one MP4 and selects duration by seconds or frames. Digital Human requires one image and one driving audio track.
- `HeyGen_Avatar_6` combines Avatar 6 and Turbo and accepts spoken text plus a voice, or local/HTTPS speech audio for lip sync. It supports 1080p/2k and documented official avatar names.
- `Miora_3D` automatically chooses text-to-3D or image-to-3D with up to eight ordered views: front, left, right, back, top, bottom, front-left and front-right. Outputs native FILE_3D and a list of downloaded files.
- The existing LLM node adds `zhenzhen/gm-4-hydrogen`, `zhenzhen/gm-4-carbon`, `zhenzhen/gm-4-neon` and `zhenzhen/hy-4-flash`, keeping its current text, vision and streaming path. Added 21 credential-free [example workflows](examples). Restart ComfyUI and refresh the browser.

Live verification as of 2026-11-21 16:32 China time: all 14 model IDs were available to the test key; 12 paths across 10 IDs completed. Kling produced 1024x4663 ecommerce and 1024x5376 webpage images. Both Gemini TTS models decoded at 24 kHz mono. All four LLMs returned valid answers. H3 WF/JY each decoded to 1376x768, 124 frames, with audio. Miora succeeded with image-to-geometry and default textured text-to-3D and rendered a native GLB preview. The initial geometry text-to-3D task explicitly failed with a service-unavailable result. Both HeyGen jobs were accepted and remained in progress; H3 Character Swap and Digital Human were accepted but still queued. No video result was verified for those four endpoints. No pending upstream task was replayed or canceled.

All 851 offline tests and 14 bundled-Python tests passed, alongside real canvas checks of all 21 new examples, concurrent queue validation, 31 progressive connections, resize/reload checks, and native orbit interaction for the live Miora model.

## v0.28.7 - 2026-11-19

- Independent `Kling_V4_Image`: text or up to ten references, 2k/4k, 1-9 independent images or a related group of 2-4. Returns ordered IMAGE and URL lists; connect Save Image to save every result.
- Independent `MAI_Image_2_7`: Standard and Flash, 1k/2k, preset/custom aspect ratios, exact pixel dimensions, and up to five references. Editing dimensions are server-controlled. Comes with a concurrent-submit node and leaves MAI 2.6 unchanged.
- Independent `Qwen_Audio_3_1_TTS`: Flash has 69 system voices and Plus has four. Next supports description-based generation and up to three local or public audio references cited as `@voice1` through `@voice3`. The earlier Qwen3 TTS node is unchanged.
- Added `zhenzhen/g6.2-astra` and `zhenzhen/g6.2-sol` to the existing Seedance-only LLM node, without changing its default.
- Added 13 credential-free [example workflows](examples) covering the image modes, speech synthesis, Next references, and GPT-6.2 text/streamed vision. Restart ComfyUI and refresh the browser.

Nine live checks across all eight new IDs succeeded. Kling returned one reference image and a separate two-image group at 2048x2048; MAI standard text and Flash editing returned 1024x1024. Flash/Plus decoded at 22.05 kHz mono and Next with an audio reference at 24 kHz stereo. Astra returned text and Sol correctly identified a reference color through streaming. Maximum input counts, 4k and other output formats were not individually submitted.

## v0.28.6 - 2026-11-17

- Existing `Seedance_2_5_Video` now includes six domestic/global Flash T2V, I2V and Multi models, preserving Standard defaults and workflow ports. Flash supports 4-30 seconds or automatic duration and 480p/720p. I2V accepts first/optional last frames with adaptive ratio. Multi accepts ten images, five videos and five audios: each audio/video is 2-30 seconds and their combined duration is at most 30 seconds. Reference/edit/extend are supported; Flash has no draft mode.
- Added four independent H3 ComfyUI video nodes and their concurrent-submit wrappers, using `/v1/video/generations`, reliable downloads, `skip_error`, standard seed controls and the existing ten-slot video collector.
- Added `zhenzhen-fb-5.2` and `zhenzhen/g6.1-sol` to the channel-specific LLM node, bringing its documented chat list to 21 models, and an independent `Doubao_Seed_TTS_2_0`, leaving voice cloning/ICL unchanged. `Voice Library` searches 473 published voices by name/ID and filters gender, language and use. Selection writes the actual speaker ID; custom IDs remain editable. Instructions, rate, loudness, pitch and advanced controls are supported, with native AUDIO and Save Audio output.
- Added 21 credential-free workflows in [examples](examples): eight Flash, nine H3, two Fable and two TTS. Their filenames begin with the corresponding model IDs. Restart ComfyUI and hard-refresh the browser.
- Passed 823 offline regressions, 62 bundled-Python focused tests, fourteen frontend suites and 31 runtime syntax checks. Actual canvas coverage includes all 21 new examples and eight legacy Standard examples, sixteen serial/concurrent reference profiles with 180 continuous connections, and voice search/filter/reload plus desktop/mobile layout. Audits confirmed 102 other legacy class implementations unchanged and 370 credential-free workflows with intact links.

| Independent H3 Node | Contract |
| --- | --- |
| `Minimax_H3_ComfyUI_CharSwap` | 1-9 images and exactly one MP4, retaining source audio. 5-15 seconds OR frames 22-362 in steps of 17. Resolution 480p/768p/1088p/auto, with resolution-specific ratios. |
| `Minimax_H3_ComfyUI_Wuxi` | Nine images, three audios, three MP4s; video references require an image. 5-15 seconds, seven resolution tiers from 480p to 2160p, six ratios, native seed. Describe audio in words. |
| `Minimax_H3_ComfyUI_Max_10020` | Six images, three audios, no videos. 3-15 seconds; 480p/608p/672p/768p; portrait/landscape; Picture/Audio tags. Cache-only seed. |
| `Minimax_H3_ComfyUI_Max_10021` | Nine images, three audios, no videos; audio requires an image. Same duration/resolution/ratio/tag controls as 10020; cache-only seed. |

Actual tests: all three domestic Flash modes, global Flash Multi, Wuxi, 10020 and 10021 completed generation, download and video decoding. Fable returned text; TTS downloaded and decoded valid 24 kHz audio. Global Flash T2V/I2V failed terminal output-audio copyright review; CharSwap submission returned HTTP 503 without an ID and was not replayed. These three paths are not verified successful. Higher resolutions, reference-count boundaries and the entire voice catalog were checked offline, not individually invoked.

## v0.28.5 - 2026-11-16

- Tripo multiview generation now shows all four fixed front/left/back/right sockets immediately when `input_mode=views` is selected, rather than initially showing two. Existing 2-4 references, upstream task-ID reuse, socket order and connections remain compatible. Other nodes retain their existing progressive expansion.
- All five multiview models passed actual four-port mouse connections, legacy two-reference reloads, resizing, mode switching and four-reference prompt serialization, without generation API calls. All 786 offline tests, 32 bundled-Python focused tests and thirteen frontend regressions passed.

## v0.28.4 - 2026-11-16

- Fixed shared reference-slot restoration: temporary off-canvas positions and placeholder widgets in older workflows no longer keep the third slot invisible after the second image is connected. Progressive expansion is preserved, including restored progressive behavior for Seedream / Dola 5.5. Model limits, socket order, connections and API payloads are unchanged.
- Tripo keeps progressive expansion with front/left/back/right labels. All five multiview examples connect four images. Existing socket order and 2-4 contiguous references or upstream multiview-ID workflows remain compatible.
- Added independent `Seedance_LLM_API` for text/vision chat. It only calls `https://api.seedance.nz`, reuses this package's API Config and requires neither another node package nor an extra SDK.
- Refresh intersects the channel's `/v1/models` catalog with nineteen documented chat IDs. Media models carrying an `openai` tag are excluded. The test key returned eighteen available chat models on 2026-11-16; account availability may differ from the local documented list.
- Supports system prompts, connected text, four local image sockets, conversation history, synchronous/streaming reception, optional temperature, output limits and timeouts. `glm-5.3` is text-only; other models' vision support is determined by their API. Undocumented video inputs were not copied.
- Added four credential-free native text-preview workflows. Exactly two short real requests verified text, vision, streaming and history; other chat models were not individually invoked, and no Tripo tasks were created again.
- All 786 offline tests, 57 bundled-Python focused tests, thirteen frontend regressions and 29 frontend syntax checks passed. Actual canvas checks covered 22 reference-node families and 122 serial/concurrent model profiles, including progressive expansion to capacity, legacy hidden-state recovery, resizing and save/reload. Physical mouse connections verified the first three images for NB and Tripo. Five four-view and four LLM examples also passed queue/preview/caching/error checks; no generation task was created for this reference-slot fix.

### Seedance LLM API

Select `deepseek/deepseek-v4.1-flash-1214` in the existing LLM node. Examples: [text chat](examples/llm-deepseek-v4.1-flash-1214.json) and [streaming image analysis](examples/llm-deepseek-v4.1-flash-1214-vision-stream.json). For image analysis, select a picture in Load Image.

Connect this package's `Seedance API Config`, then use `Refresh LLM Models` to refresh chat models for the current key. Refresh never switches channels or silently replaces the selected model. Set `prompt` or connect a text node; vision-capable models accept one image per local socket, subject to their API limits.

Outputs are final `text`, returned `reasoning`, reusable `history_json` and result `response`. Connect history to the next node's `history`; a non-empty system prompt replaces prior system messages, while an empty one preserves them. Temperature is omitted unless explicitly enabled. `max_tokens` includes reasoning; streamed answers are emitted after reception completes, without replaying interrupted requests.

The standard seed is cache-only: Fixed inputs reuse the result. With `skip_error=true`, the node returns empty text, retains input history and reports the error in `response`. Examples are `examples/SeedanceLLM*.json`. Restart ComfyUI and refresh the browser for the new node.

## v0.28.3 - 2026-11-13

- Seedream / Dola 5.5 editing now exposes all ten reference sockets immediately in both serial and concurrent-submit nodes, without progressive expansion. Text mode still hides unused image sockets while preserving connected ones for validation.
- API reference limits, registrations, socket order and existing connections are unchanged. Ten connected references, model switching, resizing, reloading and serialized prompt inputs passed actual ComfyUI canvas checks. Existing workflows do not need recreation; hard-refresh the browser after updating the frontend.

## v0.28.2 - 2026-11-11

- Added three independent nodes: MiniMax H3 ComfyUI Max video, MiniMax H3 Image generation/editing, and Qwen Image 2.1 Turbo generation/editing, with individual concurrent-submit wrappers.
- ComfyUI Max uses `/v1/video/generations`, not MiniMax V2 or `/v1/videos`. It supports 3-15 seconds, seven resolution tiers, nine images and three audio references. Every local reference is encoded and checked before any upload.
- MiniMax Image supports sixteen ordered references, 1k/2k/4k and JPEG/PNG/WebP. Qwen Turbo supports four references, 1k/2k and edit-only 720p; its prompt limit is 8192 UTF-8 bytes. Image seeds are native (0 is valid, -1 omits); the video seed is cache-only.
- Saved eight credential-free workflows with native saving for image generation/editing and video text/image/audio/mixed references. Existing nodes, layouts, Fixed caching, error skipping and concurrent failure isolation remain compatible.
- All six actual paths succeeded: text and two-reference editing for both image models, plus three-second 480p text video and image-plus-audio video. Both videos decoded to 864x480, 73 frames; Qwen 720p editing returned 736x736. The initial text-video submit returned HTTP 502 without an ID; its uncertain record was preserved, and one user-authorized manual retry succeeded. Nodes do not automatically replay such submissions.
- All 760 offline tests, sixteen bundled-Python focused tests, eleven frontend regressions, 28 frontend syntax checks and 345 workflow link/blank-key audits passed. Eight examples passed actual canvas resizing/reloading, backend queue validation and native saving; connected text inputs, Fixed caching and concurrent failure isolation were verified. Maximum reference counts and higher-resolution boundaries were tested offline, not individually submitted.

### MiniMax H3 / Qwen Turbo Contracts

| Node | Submit and Poll Base Path | Controls and References |
| --- | --- | --- |
| `Minimax_H3_ComfyUI_Max` | `/v1/video/generations` | Integer-string seconds 3-15, default 5; resolution 480p/608p/768p/896p/1088p/1280p/1440p; ratios 16:9/9:16. Up to nine images, encoded PNG at most 10 MiB each and 50 MiB combined; three audio references encoded as WAV, at most 10 MiB combined, sent in `metadata.audio_urls`. |
| `Minimax_H3_Image` | `/v1/image/generations` | No references for text generation; up to sixteen ordered references for editing. Resolution 1k/2k/4k (default 2k); JPEG/PNG/WebP (default JPEG), ten preset ratios. |
| `Qwen_Image_2_1_Turbo` | `/v1/image/generations` | No references for text generation; up to four ordered references for editing. Text uses 1k/2k; editing also supports 720p. Eight preset ratios; no undocumented output format field. |

Poll the corresponding path plus `/{task_id}` until `data.status=SUCCESS`, then use the shared reliable downloader for `data.result_url`. Native image seeds are 0-2147483647; -1 omits the field. Progressive reference visibility preserves socket indices and connections. Example filenames start with `minimax-h3-comfyui-max`, `minimax-h3-image` or `qwen-image-2.1-turbo`.

## v0.28.1 - 2026-11-11

- Appended an off-by-default draft switch to the existing Seedance 2.5 node. A separate domestic/global Draft To Video node consumes the completed draft task_id, not an uploaded low-resolution video.
- Added independent four-model Seedream / Dola 5.5 generation/editing with transparent PNG, custom canvas dimensions and 1-10 references.
- Added independent two-model Seedream / Dola 5.5 decomposition with complete ordered IMAGE/MASK lists, original files, varying layer dimensions and optional metadata; max_images=2-100 includes the base image.
- Saved eleven credential-free examples. All six 5.5 IDs and both regional draft-enhancement IDs now have actual successful paths, including transparent PNG and multi-image native saving. The earlier source-specific failures and subsequent successful domestic verification are distinguished below.
- All 744 offline regressions, 52 bundled-Python focused tests, ten frontend regressions, 27 frontend syntax checks and 337 workflow audits passed. New examples and six legacy Seedance 2.5 examples passed actual canvas/backend queue validation. Fixed caching and concurrent skipped-error isolation also passed native execution.

- Added six independent Tripo groups for generation, retexturing, retopology, mesh tools, conversion and Splat, covering 25 models with model-dependent controls and reference sockets.
- Added 29 credential-free examples covering every model plus image/four-view retexturing, model-based smart segmentation and a connected generation/segmentation/completion chain.
- Three representative actual paths passed submission, polling, download and GLB mesh checks: P1 text generation, segmentation v1 and selected-part quick_cap completion. Other model IDs were not individually submitted.
- All 29 Tripo examples passed actual canvas/backend queue validation; the three real GLBs passed native preview/save, orbit and narrow-viewport checks. Existing node registrations, sockets and workflow parameter ordering remain compatible.

## v0.28.0 - 2026-11-08

- Updated G 2.6 LowPrice for 1k/2k/4k, up to 16 ordered references, quality controls and optional Flare/Sunburst versions. GIF now uses an explicit format and auto size with text-only input; original animation saving remains compatible.
- Appended `zhenzhen-video-kling-v4-flash` to the existing Kling 4 Omni selector, keeping the original default, workflow layout and element/voice nodes. Flash uses its own protocol and limits.
- Added independent Zhenzhen Video G Omni 1.2 Flash Lowprice with concurrent submission and ten credential-free examples for both video models and LowPrice high-resolution images.
- Nine actual node paths passed submission, polling, download and decoding: LowPrice 2k/4k/GIF and text/single-image/local-video generation for each Flash video model. All 692 offline regressions, 297 workflow audits and actual canvas compatibility checks passed.

## v0.27.1 - 2026-11-07

- Updated the G 2.6 LowPrice ordered-reference limit from 2 to 10 using the latest documentation. Serial and concurrent-submit validation, uploads and dynamic sockets use the new limit; existing workflow sockets and GIF saving remain unchanged.
- All 680 offline regressions and actual serial/concurrent canvas checks passed, covering 10/11-reference boundaries, upload order, model switching, resizing, reloading and legacy examples. No new generation tasks were submitted for this update.

## v0.27.0 - 2026-11-06

- Added independent `Save GIF`: copy an original local GIF or encode IMAGE frames, with FPS, loop count, optional per-frame timing, filename prefix and animated previews. It makes no generation API calls.
- Three G 2.6 GIF examples now include byte-preserving save nodes. The concurrent example adds three frame-encoding saves, and a new local two-image example needs no API key. Existing generation-node automatic saving remains unchanged.
- Original copying and frame encoding passed actual ComfyUI execution, animated playback, downloads and a narrow viewport. Also normalized Windows path namespaces during concurrent output-directory creation without weakening directory-boundary checks.
- All 676 regression tests, 287 workflow audits and 25 frontend syntax checks passed. Saving was verified locally without submitting new generation tasks.

## v0.26.1 - 2026-11-06

- Restored `meshy-6-global-text-to-3d` in the existing Meshy node using the updated documentation. Image-to-3D remains the default. Text accepts a 1-600-character prompt, realistic/sculpture style and optional prompt expansion; image mode omits these fields, while text mode omits images and should_texture.
- New controls follow the complete legacy seed-control prefix, preserving old image workflows, socket order, Fixed caching and native 3D outputs. Added one credential-free text-to-3D preview/save workflow.
- On 2026-11-06, actual text submission, polling, download and GLB mesh checks passed in approximately 168 seconds: 2,210,916 bytes with non-empty geometry. The previously verified image path was not generated again.
- All 653 regression tests, 286 workflow audits and 25 frontend syntax checks passed. Six 3D examples, legacy image-workflow compatibility, and native preview/save of the actual generated model were verified.

## v0.26.0 - 2026-11-05

- Added independent Image G 2.6 image/GIF, Z-image T2I and Krea V3 image nodes without changing G 2.5. All three G 2.6 models support GIF mode, original-file saving, complete frame output and animated previews. Thirteen credential-free examples include three-model GIF concurrency.
- On 2026-11-05, nine actual paths across six image model IDs passed: three G 2.6 GIFs, three two-reference static edits, Krea text/edit and Z-image. GIF checks verify actual format, frames, motion and original timing; a static result is never presented as animation.
- Final verification passed 649 offline tests, 285 workflow audits and 25 frontend syntax checks. All thirteen new examples and three submit-wrapper types passed actual-canvas acceptance, including serial/concurrent GIF playback and byte-preserving original downloads.
- Added three independent 3D nodes: Hitem3D v2, Hitem3D Portrait v2.1 and Meshy 6 Global. They reuse existing 3D submission, polling and reliable downloading without changing Hunyuan nodes.
- Each Hitem3D node combines single-image and multi-image models. Multi-image requires 2-4 contiguous views in front, back, left, right order, unlike Hunyuan's ordering.
- Outputs include native `FILE_3D`, model URL, local path, task ID and response, with `skip_error` and standard cache seeds. Five credential-free preview/save workflows are included.
- At the initial release, Meshy text-to-3D was temporarily withdrawn and only image-to-3D was exposed. Restoration is documented in the release above.
- On 2026-11-05, all five available models completed actual upload, submission, polling, download and non-empty GLB mesh checks. All 627 offline tests, 272 workflow audits and 23 frontend syntax checks passed, alongside native preview/save, orbit and narrow-viewport checks.

## v0.25.0 - 2026-11-01

- Added independent HY Image 3.5 Preview, Muse Image, Muse Video and four-model FLUX 3 Image / Klein nodes. Existing FLUX registrations, sockets and workflows remain unchanged.
- HY supports up to five references, 1K/2K/4K, common ratios, custom pixel dimensions, negative prompts and native seeds. Muse accepts up to nine references totaling at most 11 MiB; video is fixed at approximately 10 seconds, 720p, with audio.
- FLUX uses distinct standard/Klein and T2I/I2I contracts. The four new models omit legacy `n`; Klein supports native seeds, optional steps and JPEG/PNG.
- All new nodes retain `skip_error`, standard Fixed/Randomize controls, resilient downloads and existing 30-image/10-video concurrency. Eleven credential-free examples are included below.
- Rechecked Motion Video against the latest documentation. Its request protocol and sockets are unchanged; Standard completed a fresh 15-second/720p generation, download and full decode. Server-side backing model names are not new client parameters.
- On 2026-11-01, all eleven actual paths across seven new model IDs and Motion Standard passed. All 607 offline tests, 267 workflow audits and 22 frontend syntax checks passed. The eleven new examples, four existing Motion examples and four new concurrent node types passed actual-canvas acceptance.

## v0.24.0 - 2026-10-27

- Added five independent Kling 4 nodes: T2V, first/last-frame I2V, Omni, custom element and custom voice. Existing Kling nodes and workflows are unchanged.
- Video models support 3-30 seconds, 720p/1080p, documented ratios and optional watermark. Omni validates combined image/video/element limits and accepts voice IDs.
- Element and voice IDs connect directly to Omni STRING controls. All nodes include `skip_error`, cache-only seeds and reliable downloading; video nodes use existing 10-slot concurrency.
- All five models completed actual requests. Omni simultaneously accepted an image, video, element ID and voice ID; video-reference element creation also passed. All three videos downloaded and fully decoded as H.264/AAC; voice preview WAV downloaded and decoded as well.
- Eleven credential-free workflows cover every model and the connected-ID pipeline. The optional video-ID voice source requires your own valid provider video ID; the actual voice test used local audio.
- All 568 offline tests, 256 workflow JSON/sensitive-data checks and 21 frontend syntax checks passed, alongside serial/concurrent real-canvas acceptance and bundled Python loading.

## v0.23.0 - 2026-10-25

- Added independent `Zhenzhen_Motion_Video` with Standard/Pro selection, creation and completed-task revision, without changing existing video nodes.
- Supports 15/30/45/60 seconds, three ratios, 720p/1080p, ten templates, text assets, and up to four persistent public image URLs. Temporary upload URLs are not used.
- Includes video, optional cover/preview/HTML/subtitle URLs and storyboard/fallback outputs, cache-only seeds, `skip_error`, resilient downloads and existing 10-slot video concurrency.
- Four credential-free workflows cover Standard/Pro generation and connected revision.
- Both models completed actual 15-second, 720p generation and revision, downloading and full decoding. Pro revision confirmed all four persistent image URLs reached the API, but actual reference-image rendering remains unresolved as noted below. All 548 offline tests, 245 workflow audits, 20 frontend scripts and real-canvas checks passed. Upstream scene-layout checks can still reject generated scenes; previews are never treated as completed videos.

## v0.22.0 - 2026-10-23

- Added independent `Moss_Image` for `moss-image` text generation and single-reference editing, with eight ratios (default 9:16), resilient downloads, cache-only seeds, `skip_error`, and existing 30-slot image concurrency. Resolution, batch-count, output-format, and API seed fields are not submitted. Includes two credential-free examples.
- Actual Moss text generation and local-reference editing completed submission, polling, download, and decoding, returning two 1456x1456 images. Both downloads recovered TLS failures through the existing official Tencent COS hostname fallback. All 531 offline tests, 241 workflows, and 19 frontend scripts passed checks; real serial/concurrent canvas resizing and save/reload passed as well.
- Added independent `Zhenzhen_Image_NB_Lowprice` for the Pro/2.1 Lowprice models: text generation, editing, up to 14 ordered references, 1k/2k/4k, and model-specific ratios. Existing NB nodes are unchanged.
- Added independent `Doubao_Voice_Clone_ICL` for local/URL voice training, preview downloads, returned speaker IDs, and downstream ICL synthesis, with mode-specific controls and expandable advanced settings.
- Both nodes include cache seeds and `skip_error`; NB uses existing 30-slot image concurrency. Nine credential-free workflows cover all image modes, training, synthesis, and the connected training-to-synthesis pipeline.
- Both NB models completed actual 1k text, one-reference, and full-14-reference checks, returning six decoded 1024x1024 images. Doubao completed English-parameter training and connected ICL synthesis; preview WAV and synthesized MP3 downloaded and decoded at 24 kHz. All 519 offline tests, 239 workflows, and 19 frontend scripts passed, alongside actual canvas switching, resizing, and save/reload checks.

## v0.21.0 - 2026-10-11

- Added independent `MAI_Image_2_6`, combining `mai-image-2-6` and `mai-image-2-6-flash` for text generation, single-image editing, and up-to-five-image composition. Each task returns one PNG.
- Text generation supports 1k/2k, common/custom aspect ratios, exact pixel dimensions, automatic aspect ratio, and Bing web grounding. Reference mode hides and omits inactive sizing fields. Includes cache seeds, `skip_error`, and 30-slot image concurrency.
- Added six credential-free examples. Both models' text, single-reference, and two-reference paths completed actual upload (where applicable), submission, polling, download, and decoding, returning 1024x1024 images.
- All 497 offline tests, 230 workflows, and 18 frontend scripts passed checks. Actual ComfyUI canvas verification covered serial/concurrent sizing changes, reference links, resizing, and save/reload.

## v0.20.0 - 2026-10-11

- Added independent `Topaz_Video_Upscale` restoration with `Topaz-Upscale-LowPirce`, one local MP4 or public URL, four output resolutions, and five restoration models. Defaults are `1080p / Max`; no prompt or duration is needed.
- Reuses resilient video downloads, `skip_error`, standard cache seeds, and 10-way video submission. Includes credential-free local-input and URL-input workflows.
- Real node verification uploaded a one-second local MP4 with `720p / Low`, completed submission, polling, download, and full decoding, and returned a 1112x832 H.264 video with 24 frames. All 484 offline tests, 224 workflows, and 17 frontend scripts passed validation.

## v0.19.0 - 2026-10-10

- Added an independent `Zhenzhen_Image_NB_2_1` node for text generation and up-to-14-image editing, 5-5000 prompt characters, 1k/2k/4k, and standard ratios plus `auto`. It generates one image and never submits output-format fields.
- Added an independent `Flux_3_Image` node for text generation and up-to-ten-image editing, five resolutions, and 15 fixed aspect ratios plus `auto`.
- Added an independent four-model `Vidu_Q4_Preview_Video` node for domestic/global I2V and R2V: 3-16 seconds, 540p through 4k, and up to 15 images plus three MP3 audio references in R2V. Local AUDIO inputs are encoded and uploaded automatically.
- All three nodes reuse standard cache seeds, `skip_error`, resilient downloads, and existing image/video concurrent submission. Fixed hidden input loss during temporary layout calculations on current ComfyUI without changing socket or link order.
- Added eight credential-free workflows. NB 2.1 and FLUX text/edit plus all four Vidu model paths completed real submission, polling, download, and decoding checks. Both NB 2.1 paths returned 1024x1024 images; video checks requested 3 seconds at 540p.
- The complete offline suite passed 470 tests; all 222 workflows and 17 frontend scripts passed validation.

## v0.18.0 - 2026-10-02

- Extended the existing Seedream/Dola Seedream image node with domestic and overseas V5 Flash text-to-image and image-to-image models while retaining Pro as the default. Flash accepts 5-5000 prompt characters, 1k/1.5k/2k or custom dimensions, and up to ten references of at most 30 MB each.
- Extended the layer-decomposition node with domestic `seedream-v5-flash-layer-decomposition` and overseas `dola-seedream-5.0-flash-layer-decomposition`, preserving the complete ordered IMAGE/MASK list output.
- Added six credential-free workflows covering domestic and overseas Flash text generation, single-image editing, and layer decomposition.
- All six model paths completed real node verification. The complete offline suite passed 448 tests; all 214 workflows and 16 frontend scripts passed validation.

## v0.17.0 - 2026-09-21

- Added independent `Qwen_Image_Global_2_1` generation/editing node: text or up to 10 ordered reference images, 1k/2k/4k, eight ratios, and optional native seed. It does not send the obsolete `megapixels` or multi-image count fields.
- Added independent `Animate_Motion_Transfer` node: exactly one character image and one motion video, each from a local ComfyUI input or public URL. It exposes the documented frame, pose, camera, and expression controls without a prompt or API seed.
- Both nodes reuse `skip_error`, resilient downloads, and the shared image/video concurrent submit collectors. Four credential-free examples cover Qwen text/edit and Animate local/URL inputs.

## v0.16.0 - 2026-09-12

- Extended the Suno node to 34 operations with `suno-create-model`, `suno-upload-cover`, and `suno-upload-extend`, plus three credential-free workflows.
- All three new paths completed real node checks; the offline suite passed 433 tests and all 204 example workflows parsed successfully.

## v0.15.0 - 2026-09-09

- Added an independent `Zhenzhen Image G v2.5 LowPrice` generation/editing node with text-to-image, up to 15 reference images, 1K/2K/4K, and the documented fixed aspect ratios.
- Added a two-model `Zhenzhen Image G v2.5 Official` generation/editing node for Flare and Sunburst with up to 16 references, 1-4 result images, quality, format, background, and exact-pixel controls.
- Both nodes include resilient image downloads, `skip_error`, standard ComfyUI cache seeds, optional 30-way image submission, and separate generation/editing workflows for every model.
- All three models completed real node-path checks: LowPrice and Flare generated images, while Sunburst uploaded and edited one reference image. Every result downloaded as a valid ComfyUI IMAGE. The complete offline suite passed 425 tests, and all 201 workflows passed JSON and sensitive-data audits.

## API Access

| Service | Audience | Open |
| --- | --- | --- |
| Seedance NZ | Domestic model workflows | <a href="https://api.seedance.nz/sign-up?aff=5f4w"><kbd>Open Seedance NZ</kbd></a> |
| T8star AI | Overseas model workflows | <a href="https://ai.t8star.org/register?aff=dP7j"><kbd>Open T8star AI</kbd></a> |
| RunningHub China | Domestic RunningHub API access | <a href="https://www.runninghub.cn/user-center/1819214514410942465/webapp?inviteCode=rh-v1121"><kbd>Open RunningHub China</kbd></a> |
| RunningHub Global | Overseas RunningHub API access | <a href="https://www.runninghub.ai/user-center/1907375370302308353/webapp?inviteCode=rh-v1121"><kbd>Open RunningHub Global</kbd></a> |

## Earlier Releases

### v0.14.0 - 2026-09-09

- Added independent `VOSR2 4K Image Upscale` and `VOSR2 2K Video Upscale` nodes using the exact `vosr2-image-upscale` and `vosr2-video-upscale` endpoint contracts.
- Supports local images, local videos, and public video URLs with resilient media downloads, `skip_error`, standard seed caching, optional 30-way image submission, and optional 10-way video submission.
- Added two credential-free example workflows. Both nodes completed real upload, submit, poll, download, and media-validity checks.
- The complete offline suite passed 413 tests, and all 195 example workflows passed JSON and sensitive-data audits.

### v0.13.0 - 2026-09-06

- Added an independent `MiniMax-H3 V2 Multimodal Video` node using the exact `MiniMax-H3` model and V2 submit, query, and result contracts without changing existing MiniMax H3 OW nodes or workflows.
- Supports text-to-video, first/last-frame, multimodal-reference, and drive-audio modes with up to nine reference images, three reference videos, three reference audio clips, and optional 10-way video submission.
- Added 480P/768P controls, standard seed caching, `skip_error`, dynamic media widgets, resilient downloads, and four credential-free example workflows.
- Completed a real 4-second, 480P text-to-video upload, submit, poll, download, and MP4 validation. The complete offline suite passed 402 tests.

### v0.12.0 - 2026-09-04

- Expanded the Hailuo H3 Max node to four models with `hailuo-h3-max-turbo-t2v` and `hailuo-h3-max-turbo-i2v`, while preserving its registration name and existing workflows.
- Enforced model-specific resolution casing: original H3 Max uses `480P/768P`, while Max Turbo uses `480p/768p`; the frontend automatically selects a valid value when switching models.
- Added two credential-free Turbo workflows for text-to-video and required-first/optional-last-frame image-to-video.
- Completed real 5-second, 480p upload, submit, poll, download, and MP4 validation for both Turbo models. The complete offline suite passed 391 tests.

### v0.11.0 - 2026-09-01

- Added an independent `Hailuo H3 Max Video (2-in-1)` node for `hailuo-h3-max-t2v` and `hailuo-h3-max-i2v` without changing the existing Hailuo H3 node or saved workflows.
- Kept model contracts separate: T2V sends a fixed aspect ratio, while I2V accepts a required first frame and optional last frame without sending a ratio; both support 5 to 15 seconds and 480P/768P.
- Added standard seed caching, `skip_error`, dynamic media controls, optional 10-way video submission, and two credential-free example workflows.
- Completed real 5-second, 480P upload, submit, poll, download, and MP4 validation for both models. The complete offline suite passed 390 tests.

### v0.10.0 - 2026-08-30

- Added an independent `Zhenzhen Video G Omni 1.1 Flash Lowprice (4 modes)` node with its exact model ID while preserving the original Omni Flash Lowprice node and saved workflows.
- Supports text, first-frame, one/three-image reference, and reference-video generation with 4/6/8/10 seconds, 720p/1080p/4k, 16:9/9:16, dynamic media inputs, `skip_error`, standard seed controls, and 10-way video submission.
- Added four credential-free example workflows covering every generation mode.
- Completed a real 4-second, 720p text-to-video node-path check. Passed 382 offline tests, audited 185 workflows, and validated all 15 frontend scripts.

### v0.9.0 - 2026-08-25

- Expanded the Wan 3.0 node from four to eight models with domestic/global Prime I2V and R2V variants while preserving existing workflows.
- Restricted `enable_thinking` to the documented standard global models; Prime global requests omit it.
- Added four Prime example workflows and resilient Tencent COS result-domain recovery shared by image, video, audio, and generic file downloads.
- Completed real 2-second, 480P node-path checks for all four Prime models. Passed 381 offline tests, audited 181 workflows, and validated all 15 frontend scripts.

### v0.8.1 - 2026-08-25

- Added this complete English README.
- Added language links to both README files while keeping `README.md` as the default GitHub and Comfy Registry document.
- Passed 376 offline tests, audited 177 example workflows, and validated all 15 frontend scripts.

### v0.8.0 - 2026-08-24

- Added one four-model Wan 3.0 node for domestic and global I2V/R2V workflows.
- I2V supports a required first frame and optional last frame. R2V supports up to 10 images, 5 videos, and 5 audio inputs.
- Added model-aware controls, native seed handling, `skip_error`, video concurrency, and four example workflows.
- All four Wan 3.0 model paths completed real 2-second, 480P end-to-end checks with valid H.264 MP4 outputs.

The full historical changelog remains in the [Chinese README](README.md).

## Highlights

- Text-to-video, image-to-video, start/end-frame video, multimodal reference video, and video editing.
- Text-to-image, multi-image editing, segmentation, region editing, and layer decomposition.
- Speech synthesis, voice cloning, audio generation, transcription, music generation, music editing, stems, and media export.
- Text-to-3D and ordered multi-view image-to-3D with native ComfyUI GLB outputs.
- Automatic upload of connected ComfyUI `IMAGE`, `VIDEO`, and `AUDIO` inputs.
- Automatic task submission, progress polling, result download, and ComfyUI media decoding.
- Up to 30 image workers and 10 video workers through optional submit/await nodes.
- Standard ComfyUI seed controls: `fixed`, `randomize`, `increment`, and `decrement`.
- `skip_error` support for continuing batch workflows with valid placeholders.
- Dynamic widgets that show only the controls and media sockets used by the selected model or operation.
- API configuration through a node, environment variables, or a local ignored `.env` file.
- Python 3.9+ with no required `truststore` dependency.

## Supported Families

### Video

- Seedance 2.0 and Seedance 2.5 Standard
- Wan 2.7 and Wan 3.0
- FLUX 3 Video
- HappyHorse 1.1
- Kling 3.0 and Kling O3
- Hailuo 2.3, Hailuo H3, and Hailuo H3 Max
- MiniMax-H3 V2 multimodal video generation
- MiniMax H3 OW and H3 OW Fast
- Vidu Q3
- Animate Motion Transfer
- Zhenzhen Video G, GK, and V3.1
- Midjourney video
- FlashVSR, VOSR2 image/video upscaling, and Zhenzhen Upscaler

### Image and 3D

- Seedream V5 Pro/Flash and Dola Seedream 5.0 Pro/Flash
- Seedream Pro/Flash layer decomposition
- Qwen Image 3.0/Pro and Qwen Image Global 2.1
- Zhenzhen Image G v2.5, G, GK v1.5, GK v2, and Nano Banana
- Wan 2.7 global image generation/editing
- Midjourney image generation and editing
- Hunyuan 3D v3.1

### Audio, Speech, and Music

- Doubao Seed Audio 1.0
- Qwen3 TTS
- MiniMax music, speech, and voice clone
- Mureka BGM
- Whisper 1 transcription
- Suno 35-action music workflows, including V6 custom models and direct audio cover/extend
- Flow Music multi-action workflows

## Node Catalog

All nodes appear under the `Seedance` category. The table uses stable node registration names so workflows remain easy to identify across UI languages.

| Node | Purpose |
| --- | --- |
| `Seedance_Config` | Shared API endpoint and API key configuration |
| `Seedance_TextToVideo` | Seedance text-to-video |
| `Seedance_ImageToVideo` | Seedance first-frame and optional last-frame video |
| `Seedance_MultimodalVideo` | Seedance image/video/audio reference generation |
| `Seedance_2_5_Video` | Twelve Seedance 2.5 Standard/Flash domestic/global T2V, I2V, and Multi models |
| `Wan_3_0_Video` | Eight Wan 3.0 standard/Prime domestic/global I2V and R2V models |
| `Wan_2_7_Spicy_I2V` | Wan 2.7 Spicy image-to-video |
| `HappyHorse_1_1_Video` | HappyHorse T2V, I2V, and reference video |
| `Kling_Video` | Kling T2V, I2V, start/end, and O3 reference video |
| `Kling_V4_T2V` | Kling 4 text-to-video |
| `Kling_V4_I2V` | Kling 4 first-frame and optional last-frame video |
| `Kling_V4_Omni` | Kling 4 images, videos, custom elements and voices |
| `Kling_V4_Custom_Element` | Create reusable image/video element IDs |
| `Kling_V4_Custom_Voice` | Create voice IDs and download preview audio |
| `Kling_Edit_Video` | Kling O3 video editing |
| `Hailuo_2_3_Video` | Hailuo 2.3 T2V and I2V |
| `Hailuo_H3_Video` | Hailuo H3 domestic/global T2V, I2V, and Multi |
| `Hailuo_H3_Max_Video` | Four Hailuo H3 Max/Max Turbo T2V and first/optional-last-frame I2V models |
| `Minimax_H3_V2_Video` | MiniMax-H3 V2 text, keyframe, multimodal-reference, and drive-audio video generation |
| `Flux_3_Video` | FLUX 3 domestic/global T2V, I2V, V2V, and draft enhancement |
| `Minimax_H3_OW_Video` | MiniMax H3 OW T2V, I2V, and R2V |
| `Minimax_H3_OW_Fast_Video` | MiniMax H3 OW Fast video and audio-driven modes |
| `Minimax_H3_Context_IR` | Text, frame, or multimodal video prompt enhancement |
| `Vidu_Q3_Video` | Vidu Q3 T2V, I2V, start/end, and reference video |
| `Vidu_Q3_ShortPlay` | Vidu Q3 short-play generation |
| `Vidu_Q4_Preview_Video` | Four domestic/global I2V/R2V models; up to 15 images and three MP3 audio references |
| `Flux_3_Image` | FLUX 3 text generation and up-to-ten-image editing |
| `Zhenzhen_Video_G_Omni_Flash` | Zhenzhen Video G Omni Flash |
| `Zhenzhen_Video_G_Omni_Flash_Lowprice` | Omni Flash Lowprice text, first-frame, reference-image, and reference-video generation |
| `Zhenzhen_Video_G_Omni_1_1_Flash_Lowprice` | Omni 1.1 Flash Lowprice text, first-frame, reference-image, and reference-video generation |
| `Zhenzhen_Video_GK_V15` | Zhenzhen Video GK v1.5 |
| `Zhenzhen_Video_V31` | Zhenzhen Video V3.1 Fast, Quality, and Lite |
| `Zhenzhen_Motion_Video` | Standard/Pro Canvas 2D motion graphics and completed-task revision |
| `FashVSR_Video_Upscale` | FlashVSR 480P video upscaling |
| `VOSR2_Image_Upscale` | VOSR2 single-image 4K upscaling |
| `VOSR2_Video_Upscale` | VOSR2 single-video 2K upscaling |
| `Topaz_Video_Upscale` | Single-MP4 restoration with four resolutions and five restoration models |
| `Animate_Motion_Transfer` | Single-image, single-video motion transfer with local or URL inputs |
| `Zhenzhen_Upscaler_Video` | Zhenzhen video upscaling |
| `Seedream_V5_Pro_Image` | Seedream/Dola Seedream V5 Pro/Flash generation and editing |
| `Seedream_V5_Pro_Layer_Decomposition` | Seedream/Dola V5 Pro/Flash layer decomposition |
| `Qwen_Image_3_0` | Qwen Image 3.0/Pro generation and editing |
| `Qwen_Image_Global_2_1` | Qwen Global 2.1 text-to-image or up to ten-image editing |
| `Zhenzhen_Image_G2` | Zhenzhen Image G generation and editing |
| `Zhenzhen_Image_G25_Lowprice` | Zhenzhen Image G v2.5 LowPrice generation and up-to-15-image editing |
| `Zhenzhen_Image_G25_Official` | Flare/Sunburst Image G v2.5 generation and up-to-16-image editing |
| `Zhenzhen_Image_GK_V15` | Zhenzhen Image GK v1.5 generation and editing (1–5 edit references) |
| `Zhenzhen_Image_GK_V2` | Zhenzhen Image GK v2 text-to-image |
| `Zhenzhen_Image_GK_V2_Edit` | Zhenzhen Image GK v2 one-to-three-image editing |
| `Zhenzhen_Image_GK_V2_Segment` | Zhenzhen Image GK v2 segmentation |
| `Zhenzhen_Image_GK_V2_Region_Edit` | Zhenzhen Image GK v2 region editing |
| `Zhenzhen_Image_NB` | Zhenzhen Nano Banana generation and editing |
| `Zhenzhen_Image_NB_2_1` | Independent NB 2.1 text generation and up-to-14-image editing |
| `Zhenzhen_Image_NB_Lowprice` | Pro/2.1 Lowprice text generation and up-to-14-image editing |
| `MAI_Image_2_6` | MAI 2.6/Flash text generation, editing, and up-to-five-image composition |
| `Moss_Image` | Moss generation or single-reference editing; Moss Image JC text-to-image at 1K, 2K or 4K |
| `Wan_2_7_Global_Image` | Wan 2.7 global image generation and editing |
| `Hunyuan3D_V3_1` | Hunyuan 3D text or ordered multi-view image generation |
| `Hitem3D_V2` | Hitem3D v2 single-image or 2-4-view generation |
| `Zhenzhen_Image_G26` | LowPrice/Flare/Sunburst static images, editing and GIF animation with original-file saving |
| `Seedance_Save_GIF` | Save an original GIF or encode IMAGE frames locally, with timing, loops and animated previews |
| `Z_Image_T2I` | Z-image text generation, eight ratios and native seeds |
| `Krea_V3_Image` | Krea text generation or editing with up to eight references, preset/custom dimensions and native seeds |
| `Hitem3D_Portrait_V2_1` | Hitem3D Portrait v2.1 single-image or 2-4-view generation |
| `Meshy_6_Global` | Meshy 6 Global text-to-3D or single-image-to-3D |
| `Doubao_Seed_Audio` | Doubao Seed Audio generation |
| `Doubao_Voice_Clone_ICL` | Voice training, preview downloads, and ICL synthesis with trained speaker IDs |
| `Qwen3_TTS` | Qwen3 text-to-speech |
| `Minimax_Audio` | MiniMax music, speech, and voice clone |
| `Mureka_BGM` | Mureka background music generation |
| `Whisper_Transcription` | Whisper transcription |
| `Suno_Music` | 35 Suno actions, including custom-model creation and V6 upload cover/extend |
| `Flow_Music` | Flow Music multi-action node |
| `Midjourney_Multi_Action` | Midjourney image and video operations |

Pure image and pure video generation nodes also receive matching `Concurrent Submit | ...` wrappers. Shared await nodes collect up to 30 image futures or 10 video futures while preserving input-slot order.

## Installation

### ComfyUI-Manager

Search for `ComfyUI Seedance` or `seedance` in ComfyUI-Manager, install it, and restart ComfyUI.

You can also use the official Comfy CLI:

```bash
comfy node install seedance
```

### Manual Installation

Clone the repository inside the ComfyUI `custom_nodes` directory:

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/T8mars/ComfyUI_Seedance.git
```

Install dependencies with the Python interpreter used by ComfyUI:

```bash
cd ComfyUI
python -m pip install -r custom_nodes/ComfyUI_Seedance/requirements.txt
```

Portable ComfyUI installations should use their bundled Python interpreter. Restart ComfyUI after installation.

## VOSR2 Upscaling

`VOSR2_Image_Upscale` accepts exactly one connected ComfyUI image, uploads it, and sends only `model=vosr2-image-upscale` with a one-item `images` array to `POST /v1/image/generations`. It downloads the 4K result as a standard ComfyUI `IMAGE`.

`VOSR2_Video_Upscale` accepts either one connected ComfyUI video or one public URL, then sends only `model=vosr2-video-upscale` with `metadata.video_url` to `POST /v1/video/generations`. It downloads the 2K result as a standard ComfyUI `VIDEO`. Both nodes include `skip_error`, cache-only seed controls, resilient result downloads, concurrent submit wrappers, and credential-free example workflows.

## Kling 4

**New Flash option:** select `zhenzhen-video-kling-v4-flash` in the existing `Kling 4 Omni` node. The original model remains the default. Flash submits/polls through `/v1/videos`, with top-level resolution/aspect_ratio, 3-20 seconds, 720p only and 16:9/9:16/1:1/21:9. Supply up to ten images OR five videos, not both. Element/voice IDs and watermark are unsupported; the original Omni's 30-second combined reference-video cap does not apply.

Independent `Zhenzhen Video G Omni 1.2 Flash Lowprice` uses the same endpoints, with 3-15 seconds, 360p/720p/1080p/4k, 16:9/9:16 and up to ten images OR one video. Both require a prompt, upload local references automatically and accept public video_urls. Reference-video requests retain seconds, unlike the older Omni 1.1 protocol. The live parser requires a string seconds value despite numeric documentation examples; the nodes serialize it accordingly.

Both preserve VIDEO/URL/task/response outputs, skip_error, fixed/random cache seeds and ten-slot video concurrency. No undocumented seed, audio or multi-shot fields are sent.

Actual tests requested the minimum three seconds. Kling Flash returned 1280x720 for text, 960x960 for one image and 1280x720 for local video; all Omni 1.2 paths returned 640x360. Every downloaded MP4 fully decoded. Upstream may choose reference-dependent dimensions/frame counts; requested values are not presented as measured output. Maximum reference counts were checked offline, not through full-capacity generation requests.

| Model | Text | Images | Local video | URL video |
| --- | --- | --- | --- | --- |
| Kling 4 Flash | [Open](examples/zhenzhen-video-kling-v4-flash文生视频.json) | [Open](examples/zhenzhen-video-kling-v4-flash多图参考.json) | [Open](examples/zhenzhen-video-kling-v4-flash本地视频参考.json) | [Open](examples/zhenzhen-video-kling-v4-flash网址视频参考.json) |
| Omni 1.2 Flash | [Open](examples/zhenzhen-video-g-omni-1.2-flash-lowprice文生视频.json) | [Open](examples/zhenzhen-video-g-omni-1.2-flash-lowprice多图参考.json) | [Open](examples/zhenzhen-video-g-omni-1.2-flash-lowprice本地视频参考.json) | [Open](examples/zhenzhen-video-g-omni-1.2-flash-lowprice网址视频参考.json) |

The following describes the original five models, not Flash:

Five independent nodes use fixed model IDs and the `/v1/video/generations` submission/query route. Video nodes retain the standard VIDEO, URL, task ID and response outputs. Supported duration is 3-30 integer seconds; resolution is 720p/1080p. T2V ratios are 21:9/16:9/1:1/9:16; Omni also supports adaptive. I2V sends no ratio. Mixed prompt length must satisfy English/26000 + non-English/11000 <=1. No native seed, sound or multi-shot toggle is submitted.

I2V requires `image1` and optionally accepts `image2` as the last frame. Omni accepts up to ten images and five videos, each video up to 300 MB, with at most 30 seconds of reference video. Local VIDEO inputs precede public `video_urls`. IDs and URLs accept one item per line or JSON string arrays. `image_element_ids` precede `video_element_ids` in `metadata.elementIds`. At most seven elements (three video elements), three voices, fifteen images/videos/elements combined and five videos/video elements combined are allowed.

Image elements require one front image plus one to three distinct references: JPG/PNG, at most 10 MB each, shortest edge >=300px and ratio between 1:2.5 and 2.5:1. Video elements require MP4/MOV, 3-8 seconds, 1080p, 16:9 or 9:16, up to 200 MB by public URL. Optional voice association and o_101-o_108 tags are supported. Local images upload as PNG; batches are rejected.

Voice creation accepts one clear, authorized local AUDIO or public audio URL up to 10 MB, or your valid provider `videoId`, not the generic API task ID. Modes are mutually exclusive. Returned `voice_id` connects to Omni. Preview audio downloads automatically when supplied; absent preview means an empty URL and one-second silent AUDIO. Successful responses missing an ID fail explicitly.

The shared upload endpoint allows 50 MB, so larger videos require public URLs. Local videos are probed for decodability/duration and element dimensions; the API validates remote media limits. Seeds are cache-only. Keep element/voice controls fixed to reuse completed IDs; examples default to fixed. `skip_error` preserves typed placeholders with empty IDs. The three video submit wrappers share the existing ten-slot collector.

Examples: [T2V](examples/kling-v4-t2v文生视频.json), [first frame](examples/kling-v4-i2v首帧.json), [first/last frames](examples/kling-v4-i2v首尾帧.json), [image/video reference](examples/kling-v4-omni图片视频参考.json), [connected elements and voices](examples/kling-v4-omni主体音色连线.json), [image element](examples/kling-v4-custom-element图片主体.json), [local video element](examples/kling-v4-custom-element本地视频主体.json), [URL video element](examples/kling-v4-custom-element网址视频主体.json), [local voice audio](examples/kling-v4-custom-voice本地音频.json), [URL voice audio](examples/kling-v4-custom-voice网址音频.json), [provider video ID](examples/kling-v4-custom-voice视频ID来源.json). Fill your key and choose your own media; replace example URLs and supply a real provider ID for the video-ID voice example.

## Motion Video

`Zhenzhen_Motion_Video` combines `zhenzhen/motion-video` and `zhenzhen/motion-video-pro` for Canvas 2D motion graphics, typography, intros and data stories, not live-action footage. Choose `generate` or `revise`.

Duration is 15/30/45/60 seconds, ratio is 16:9/9:16/1:1, and resolution is 720p/1080p. Select an API-default or one of ten documented templates; optional title, subtitle, keywords, signature, language and automatic music are omitted when blank/API-default. Keywords accept one item per line or a JSON string array.

`assets` accepts up to four persistent public HTTP(S) image URLs, one per line or a JSON string array. Local files and temporary upload links are not supported. Revision requires your own completed `revise_from` task ID and `revision_instruction`; connect the original node's `task_id` directly when chaining revisions. Inactive revision values are never submitted.

Only final success triggers downloading `content.video_url`; `preview_ready` is intermediate. Connect `video` to core Save Video. Optional cover, preview, HTML preview and subtitle URLs remain blank when absent; storyboard and fallback-scene values are JSON text. The seed is cache-only, never sent upstream. The generated submit wrapper uses the existing 10-slot video collector and `skip_error` policy.

When the upstream reports fallback scenes, the node preserves the completed video and logs a warning. Task success does not guarantee that every supplied image is used in the render.

Examples: [Standard](examples/MotionVideoStandard动效生成.json), [Pro](examples/MotionVideoPro动效生成.json), [Standard revision chain](examples/MotionVideoStandard成片修订.json), [Pro revision chain](examples/MotionVideoPro成片修订.json). Keys and runtime results are blank; revision task IDs are connected, not hardcoded.

Observed limitation: explicitly targeted scene-text revision took effect, but the reference image appeared as a geometric placeholder. Server-side `request_data.motion.assets` retained all four URLs and the storyboard included image instructions. Parameter delivery and video generation are verified; reference-image rendering is not. API-side asset loading/rendering still needs investigation. Default end-card edits also did not fully follow the instruction; target an explicit main-content scene when revising.

## Moss Image

`Moss_Image` defaults to `moss-image`. A non-empty prompt is required. Leave `image1` disconnected for text generation or connect one local IMAGE for editing; the reference is uploaded as PNG. Image batches are rejected instead of silently selecting their first item. The optional `moss-image-jc` model is text-to-image only and requires `image1` to be disconnected.

`ratio` accepts 1:1, 2:3, 3:2, 3:4, 4:3, 9:16, 16:9, and 21:9, maps to `metadata.ratio` and is kept when changing models. Only JC exposes the resolution menu and sends `metadata.resolution`. Neither model receives an API seed, batch count, or output format.

Four outputs retain the standard image/image_url/task_id/response contract. Resilient downloading, `skip_error`, and the existing 30-slot concurrent image collector remain available. Examples: [Moss text to image](examples/moss-image文生图.json), [Moss single-reference editing](examples/moss-image图像编辑.json), and [Moss Image JC text to image](examples/moss-image-jc.json). All API keys are blank.

## MAI Image 2.6 / Flash

Select either model in `MAI_Image_2_6`. Supply a non-empty prompt and optionally connect one image to each of `image1..image5`. References are uploaded as PNG in slot order; no references means text generation. Each task produces one PNG, with no mask or output-format parameters.

Text controls provide `resolution=1k|2k`, common `size` ratios, `auto`, `custom_ratio`, and `custom_pixels`. Custom ratios are positive integer W:H values between 1:4 and 4:1. Exact width/height require each side >=768 and total pixels <=2359296, rounded down to multiples of 32; pixel dimensions replace size/resolution. `auto_aspect_ratio=true` lets the model choose the ratio. Optional `web_grounding` uses Bing. Both booleans default to false.

Connected references determine output sizing upstream, so text-sizing controls are hidden and omitted from the request. The seed is cache-only. Standard error skipping and the shared 30-slot image concurrent collector remain available.

Examples: [standard text](examples/mai-image-2-6文生图.json), [standard edit](examples/mai-image-2-6图像编辑.json), [standard composition](examples/mai-image-2-6多图合成.json), [Flash text](examples/mai-image-2-6-flash文生图.json), [Flash edit](examples/mai-image-2-6-flash图像编辑.json), [Flash composition](examples/mai-image-2-6-flash多图合成.json).

## NB Pro / 2.1 Lowprice

`Zhenzhen_Image_NB_Lowprice` combines both Lowprice models. A 1-5000-character prompt is required; each task produces one image. Zero references means text generation, while up to 14 one-image sockets enable editing in slot order. Resolution supports 1k/2k/4k. Both models offer standard ratios plus `auto`; only 2.1 adds 1:4, 4:1, 1:8, and 8:1. Output-format and cache-seed fields are never submitted.

Progressive reference sockets preserve serialization indexes. Existing cache controls, error skipping, and the 30-slot image collector remain available. Examples: [Pro text](examples/zhenzhen-image-nb-pro-lowprice文生图.json), [Pro edit](examples/zhenzhen-image-nb-pro-lowprice图像编辑.json), [Pro composition](examples/zhenzhen-image-nb-pro-lowprice多图合成.json), [2.1 text](examples/zhenzhen-image-nb-2.1-lowprice文生图.json), [2.1 edit](examples/zhenzhen-image-nb-2.1-lowprice图像编辑.json), [2.1 composition](examples/zhenzhen-image-nb-2.1-lowprice多图合成.json).

## Doubao Voice Training / ICL 2.0

Select `doubao-voice-clone`, supply either one local AUDIO or public `audio_url`, and enter 4-300 preview characters. Encoded local WAV must not exceed 10 MB; remote samples are validated upstream, and raw PCM requires 24 kHz mono. Optional `custom_speaker_id` is 8-256 characters starting with an English letter; blank lets the service assign it. `reference_text` is at most 2000 characters, and language must match the sample. Advanced `training_speaker_id` maps to the provider's `metadata.speaker_id`, not the custom ID.

Training language codes include 0 for Chinese and 1 for English. `api_default` omits the language field; it does not promise automatic language detection. The node downloads the preview and returns `data.result_text` through `speaker`. Connect it to a second node's `speaker` input and select `doubao-seed-icl-2.0`, sharing the same account's API config. The standalone synthesis example needs an existing trained voice ID.

Synthesis supports 1-10000 characters, standard/expressive or API-default voice models, mp3/wav/pcm/ogg_opus, seven sample rates, and rate/loudness/pitch. Specified voice models omit `context_texts`; API-default mode allows up to 500 instruction characters. `advanced_mode` only expands controls: bitrate, timestamps, filters, silence, LaTeX, tone fidelity, and AIGC metadata. Optional booleans use `api_default` to omit or `enabled`/`disabled` to send true/false. LaTeX v2 requires Markdown filtering; bitrate 0 omits the field, and explicit values require 16000-160000.

Examples: [training](examples/doubao-voice-clone音色训练.json), [existing-voice synthesis](examples/doubao-seed-icl-2.0语音合成.json), [connected training and synthesis](examples/doubao音色训练到ICL语音合成.json). Core Save Audio saves and previews results. Seeds are cache-only; skipped failures return one second of silence and empty runtime fields.

## Topaz Video Restoration

`Topaz_Video_Upscale` accepts exactly one source: a connected `input_video` MP4 (up to 50 MB for upload), or an HTTP(S) `video_url`. Resolution is `720p / 1080p / 2K / 4K`, defaulting to `1080p`. The `model` control selects `Ultra / Max / High / Medium / Low`, defaults to `Max`, and maps to `metadata.quality`; the API model remains exactly `Topaz-Upscale-LowPirce`.

Submission and polling use `/v1/video/generations`. The payload contains a one-item `metadata.video_url` array, resolution, and quality only. No prompt, duration, aspect ratio, or cache seed is submitted. Output pixel budgets preserve the source aspect ratio.

The node includes `skip_error`, standard cache seeds, resilient downloads, and the existing 10-slot video concurrent collector. Examples: [local MP4](examples/Topaz视频高清修复本地素材.json), [public URL](examples/Topaz视频高清修复网址素材.json).

## Zhenzhen Image G v2.5

`Zhenzhen_Image_G25_Lowprice` exposes only its documented contract: required prompt, `1k|2k|4k`, a fixed aspect-ratio selector, optional `nsfw_check`, `n=1`, and up to 15 connected reference images.

`Zhenzhen_Image_G25_Official` combines Flare and Sunburst. It supports up to 16 connected references, `n=1..4`, `1k|2k|4k`, quality, PNG/JPEG/WebP, background and moderation controls, plus exact `WIDTHxHEIGHT` sizing. Exact sizes use multiples of 16, each edge at most 3840 pixels, a maximum 3:1 aspect ratio, and 655360-8294400 total pixels. Selecting `preserve_reference` omits `size`; PNG omits compression; transparent backgrounds require PNG or WebP.

Both nodes submit and poll `/v1/image/generations`, return all downloaded results as a ComfyUI IMAGE batch, preserve the existing shared download recovery, and provide serial plus 30-way concurrent submit paths.

## MiniMax-H3 V2

The independent `Minimax_H3_V2_Video` node uses `POST /v2/video_generation`, polls `GET /v2/query/video_generation/{task_id}`, and downloads the successful `task.content.url`. The case-sensitive model name is fixed to `MiniMax-H3`.

It accepts required text, 480P/768P output, fixed or keyframe-adaptive ratios, optional first/last frames, up to nine reference images, three reference videos with per-video start offsets, three reference audios, and one separate drive audio. Normal requests support 4-15 seconds; drive-audio requests support 4-60 seconds. The node also provides `skip_error`, a cache-only ComfyUI seed, a 10-way video submit wrapper, and four credential-free example workflows.

## API Key Setup

Create an API key from [api.seedance.nz/console](https://api.seedance.nz/console), then use one of the following methods.

### Option 1: Configuration Node

Add `Seedance API Config` and set:

- `base_url`: `https://api.seedance.nz`
- `api_key`: your API key

Connect its `api_config` output to generation nodes.

### Option 2: Environment Variable

Windows CMD:

```cmd
set SEEDANCE_API_KEY=your_api_key_here
```

PowerShell:

```powershell
$env:SEEDANCE_API_KEY = "your_api_key_here"
```

macOS or Linux:

```bash
export SEEDANCE_API_KEY=your_api_key_here
```

Start ComfyUI from the same environment.

### Option 3: Local `.env`

Create `config/.env` inside the plugin directory:

```env
SEEDANCE_API_KEY=your_api_key_here
SEEDANCE_BASE_URL=https://api.seedance.nz
```

This file is ignored by Git.

## Quick Start

1. Add `Seedance API Config` and enter your API key.
2. Add a generation node such as `Seedance_TextToVideo`, `Seedance_ImageToVideo`, `Seedance_MultimodalVideo`, or a model-family node.
3. Select the model and configure the visible duration, resolution, ratio, and media inputs.
4. Queue the workflow.
5. Connect the downloaded `VIDEO`, `IMAGE`, `AUDIO`, or GLB output to the appropriate preview/save node.

### Wan 3.0

- I2V models require `image1` as the first frame and accept `image2` as an optional last frame.
- R2V models require a prompt and accept up to 10 images, 5 videos, and 5 audio inputs.
- R2V may also use either `file_url` or `link_url`, but not both.
- Only standard global models expose `enable_thinking`; standard Global R2V enables it automatically for file or web references. Prime global models omit it.
- Supported duration values are `auto` or 2-30 seconds. Resolutions are `480P`, `720P`, and `1080P`.

### Concurrent Image and Video Generation

1. Add multiple nodes whose names begin with `Concurrent Submit |`.
2. Connect image futures to the 30-slot image await node or video futures to the 10-slot video await node.
3. Connect each future to `future_1`, `future_2`, and so on.
4. The await node runs tasks concurrently and restores result order by input slot.
5. Use `failure_mode=raise` for strict behavior or `placeholder` to preserve successful siblings.

Different submit node families can share the same media-type await node. For example, Seedream, Qwen Image, and Zhenzhen Image futures may be mixed in one image await node. The original serial nodes remain available, and existing workflows require no migration.

Worker limits can be reduced with `SEEDANCE_IMAGE_CONCURRENCY` and `SEEDANCE_VIDEO_CONCURRENCY`. These settings do not change the fixed 30-image and 10-video socket contracts.

## Seeds and ComfyUI Caching

Generation and processing nodes expose a standard `seed` widget with ComfyUI's control-after-generate selector:

- `fixed`: unchanged inputs reuse a completed cached result.
- `randomize`: choose a new seed after generation.
- `increment`: increase the seed after generation.
- `decrement`: decrease the seed after generation.

Native model seeds are sent only when supported by the selected API model. Other nodes use a cache-only seed that changes ComfyUI execution caching without modifying the request payload.

## Dynamic Inputs

Model and operation selectors update the node UI automatically:

- T2V modes hide media inputs.
- I2V modes show required and optional frame inputs.
- Multimodal modes progressively reveal image, video, and audio sockets as they are connected.
- Suno, Flow Music, and Midjourney show only fields accepted by the selected operation.
- Connected hidden inputs are preserved when loading existing workflows.

### Suno V6 Actions

- `suno-create-model` accepts 6-24 local audio inputs or public audio URLs and exposes the completed `model_id` as a connectable output.
- `suno-upload-cover` and `suno-upload-extend` accept one local audio input or public URL and support `v6`, `v6.1`, `v6.1-wild`, `v6-wild`, and `v6-mini`.
- The node omits `version` when `custom_model_id` is connected and rejects the documented `custom_model_id`/`persona_id` conflict before submission.
- V6 controls include mode-specific prompt fields, style weights, target duration, variety, Max mode, and MP3/M4A/WAV output selection.
- Three matching example workflows keep the API key and all runtime values empty.
- All three paths completed real node-level verification. The full offline suite passes 433 tests, and all 204 workflows pass JSON and credential/runtime-value checks.

## Outputs

Common video outputs:

| Output | Description |
| --- | --- |
| `video` | Downloaded ComfyUI `VIDEO` output |
| `video_url` | Temporary result URL returned by the API |
| `task_id` | Asynchronous task identifier |
| `response` | Formatted task response |

Common image outputs:

| Output | Description |
| --- | --- |
| `image` | Downloaded ComfyUI `IMAGE` output |
| `image_url` | Temporary result URL returned by the API |
| `task_id` | Asynchronous task identifier |
| `response` | Formatted task response |

Common audio outputs:

| Output | Description |
| --- | --- |
| `audio` | Downloaded and decoded ComfyUI `AUDIO` output |
| `audio_url` | Temporary result URL returned by the API |
| `audio_path` | Local output path |
| `task_id` | Asynchronous task identifier |
| `response` | Formatted task response |

Specialized nodes may expose multiple images, videos, audio tracks, masks, text, local paths, operation buttons, or native `FILE_3D_GLB` outputs.

## Nano Banana 2.1

The independent NB 2.1 node uses `zhenzhen-image-nb-2.1` and the shared `/v1/image/generations` submit/poll/download path. Prompt length is 5-5000 characters. Choose `1k` (default), `2k`, or `4k`, and `auto` or one of ten standard aspect ratios (default `1:1`). No reference images means text generation; connect up to 14 ordered single-image references for editing. Each request generates exactly one image and omits all output-format fields.

The existing four-model NB node remains unchanged. NB 2.1 supports standard cache-only seeds, default-off `skip_error`, resilient downloads, and the optional 30-way image concurrent submit wrapper.

## Standalone Save GIF

Search **Save GIF** in `Seedance` (registration `Seedance_Save_GIF`). This local output utility needs no API key and submits no generation requests. It returns `gif_path` and actual saved `durations_json`.

- **Original copy:** connect G 2.6 `local_path` to `source_path`, selecting `auto` or `original`. IMAGE may also be connected; auto prefers the original file. Bytes, timing and loop metadata remain unchanged. FPS and loop encoding controls do not apply.
- **Frame encoding:** connect an IMAGE batch to `images`, select `frames`, and set FPS and loop count (0 means infinite). Optional millisecond `durations_json` overrides FPS and accepts flat arrays or G 2.6 nested arrays. GIF timing is quantized to 10ms.
- `filename_prefix` is relative to ComfyUI's output directory, default `seedance/saved_gif`. Each actual save uses a unique `.gif` without overwriting previous files. The node provides animated playback and a download link.

G 2.6 still automatically saves originals; this separate node creates another copy or encodes processed frames. The image collector exposes frames only, so concurrent-example save nodes re-encode using the selected FPS rather than claiming original timing is retained. Adjust LowPrice FPS to the actual result as needed; use an original file path for fully faithful saving.

Local example: [combine two images into frames and save GIF](examples/保存GIF_本地图像帧.json). No API configuration is needed.

## Image G 2.6, Krea V3 and Z-image

All three independent nodes use asynchronous image endpoints and retain `skip_error`, Fixed/Randomize controls and existing 30-slot image concurrency. G 2.6 seeds control local caching only. Krea and Z-image forward nonnegative native seeds; `-1` omits the upstream seed.

| Models | Supported controls and limits |
| --- | --- |
| `zhenzhen-image-g-v2.6-lowprice` | Static: 0-16 ordered references, 1k/2k/4k, PNG/JPEG/WebP, all quality tiers, one result; optional version flare/sunburst (api_default omits it). GIF is text-only, sends output_format=gif and size=auto, omits frame controls, and uses upstream-selected dimensions/timing. |
| `zhenzhen-image-g-v2.6-flare` / `sunburst` | Static: 0-16 references, 1k/2k/4k, PNG/JPEG/WebP, 1-4 results, quality and optional complexity. Mask/markup URLs are mutually exclusive and must align with the first reference. GIF is text-only, 2-16 frames, auto/preset/custom pixel dimensions, at least 20ms per frame in 10ms increments. The node validates the documented complete contact-sheet limits. |
| `krea-v3-t2i` / `i2i` | Text generation or 1-8 references, each at most 30MB. Preset/custom dimensions, each side 256-4096, maximum 4,220,000 pixels. Uses `metadata.model_variant=berry/jam` and `reasoning_level=low/medium`; PNG/JPEG, negative prompts and native seeds. |
| `z-image-t2i` | Text only, eight ratios and native seeds. No references, resolution, output-format or batch-count fields are sent. |

G 2.6 automatically saves original downloaded files under the ComfyUI output subdirectory selected by `filename_prefix`. GIF bytes, frames and timing are preserved, not converted to PNG. `image` contains all frames; `local_path`, `urls_json`, `paths_json` and `durations_json` expose files and timing for each result. Three GIF examples also connect a standalone Save GIF node to the original local path for lossless copying. Do not replace it with `SaveImage`, which would split frames. The concurrent image collector also retains GIF previews. GIF mode rejects a static upstream result. This node exposes static images and GIF, not SVG.

Examples:

| Model | Text | Edit | GIF |
| --- | --- | --- | --- |
| G 2.6 LowPrice | [Open](examples/zhenzhen-image-g-v2.6-lowprice文生图.json) | [Open](examples/zhenzhen-image-g-v2.6-lowprice图像编辑.json) | [Open](examples/zhenzhen-image-g-v2.6-lowpriceGIF动画.json) |
| G 2.6 Flare | [Open](examples/zhenzhen-image-g-v2.6-flare文生图.json) | [Open](examples/zhenzhen-image-g-v2.6-flare图像编辑.json) | [Open](examples/zhenzhen-image-g-v2.6-flareGIF动画.json) |
| G 2.6 Sunburst | [Open](examples/zhenzhen-image-g-v2.6-sunburst文生图.json) | [Open](examples/zhenzhen-image-g-v2.6-sunburst图像编辑.json) | [Open](examples/zhenzhen-image-g-v2.6-sunburstGIF动画.json) |
| Krea V3 | [Open](examples/krea-v3-t2i文生图.json) | [Open](examples/krea-v3-i2i图像编辑.json) | Unsupported |
| Z-image | [Open](examples/z-image-t2i文生图.json) | Unsupported | Unsupported |

Concurrent example: [three G 2.6 GIF models with original saving and previews](examples/G26GIF三模型并发.json).

LowPrice examples: [2k / Flare](examples/zhenzhen-image-g-v2.6-lowprice2K文生图.json), [4k / Sunburst](examples/zhenzhen-image-g-v2.6-lowprice4K文生图.json). Actual updated requests returned 2048x2048 and 2880x2880 PNGs; the auto-size GIF returned nine frames at 439x388. Resolution tiers do not guarantee exact edge lengths.

Actual verification: LowPrice returned a nine-frame 412x411 GIF at 140ms per frame. Flare/Sunburst returned two-frame 512x512 GIFs at 200ms per frame. All original GIFs downloaded and passed frame checks. Three two-reference static edits, both 256x256 Krea paths and 1024x1024 Z-image also downloaded and decoded. These are actual tested configurations, not a claim that every optional parameter combination was called.

## Seedance 2.5 Draft To Video

Enable draft in the original Seedance_2_5_Video node, then connect its third output, task_id, to the new Seedance_2_5_Draft_To_Video input draft_task_id. The separate node selects domestic or global draft-to-video, producing the API's native1080p output. It does not upload a video or expose unrelated prompt, duration or resolution controls. See the [API documentation](https://api.seedance.nz/docs/llms.txt).

The source must be your own completed draft, in the same region, within seven days. An ordinary 480p task, URL or local file is not a draft ID. All six original generation modes support the appended draft switch, which forces 480p. Default false and legacy workflows retain their original requests, widget prefixes and sockets.

Enhancement inherits the draft's prompt, media, duration and ratio. It sends only model plus metadata.draft_task_id/output_format/return_last_frame, never prompt/seconds/images/content/cache seed. MP4/MOV download extensions, Fixed/Randomize caching, default-off skip_error and concurrent submission are supported. Existing video downloads still default to MP4.

Examples: [domestic existing draft](examples/seedance-2.5-standard-draft-to-video样片转高清.json), [global existing draft](examples/seedance-2.5-global-standard-draft-to-video样片转高清.json), [domestic connected chain](examples/seedance-2.5-standard-draft-to-video样片成片连线.json), [global connected chain](examples/seedance-2.5-global-standard-draft-to-video样片成片连线.json). Standalone examples need your real draft ID; no runtime IDs are stored in them. Use the source alone for review before requesting enhancement; connected examples perform both steps in one execution.

Actual verification on 2026-11-11: global enhancement produced a 1,833,024-byte QuickTime MOV at 1920x1080, 97 frames. A fresh four-second domestic draft using default audio generation and no explicit native seed produced a 1,421,320-byte MP4 at 854x480, 97 frames. The unchanged node, using default output_format=mp4 and return_last_frame=false, successfully enhanced it to a 1,696,104-byte MP4 at 1920x1080, 97 frames, fully decoded. Native ComfyUI SaveVideo output also decoded all 97 frames at 1920x1080 with one audio track. No endpoint, ID type or extra request parameter was changed to obtain this result; the domestic model is available.

The earlier muted domestic draft with seed=17 still failed with 1010 / Service unavailable, including a direct minimal model+metadata.draft_task_id request. Its wire ID, owner, region, completed status and draft flag were checked. Audio, seed and task identity differ between sources, so this does not prove that muted drafts are unsupported or establish a service outage. The failed case is retained without inventing client-side audio restrictions or bypassing region checks. Uncertain creation requests are never automatically replayed.

## Seedream / Dola 5.5

New Seedream_5_5_Image and Seedream_5_5_Layer_Decomposition nodes are independent of existing Pro/Flash nodes. They use POST/GET /v1/image/generations with their exact domestic/global model IDs.

| Models | Examples |
| --- | --- |
| seedream-v5.5-t2i / seedream-v5.5-i2i | [Text](examples/seedream-v5.5-t2i文生图.json), [edit](examples/seedream-v5.5-i2i图像编辑.json), [transparent PNG](examples/Seedream55透明PNG.json) |
| dola-seedream-5.5-t2i / dola-seedream-5.5-i2i | [Text](examples/dola-seedream-5.5-t2i文生图.json), [edit](examples/dola-seedream-5.5-i2i图像编辑.json) |
| seedream-v5.5-layer-decomposition / dola-seedream-5.5-layer-decomposition | [Domestic layers](examples/seedream-v5.5-layer-decomposition图像分层.json), [global layers](examples/dola-seedream-5.5-layer-decomposition图像分层.json) |

Generation/editing prompts accept 5-5000 characters. T2I excludes images; I2I accepts 1-10 single-image sockets, each encoded PNG at most 30 MiB. Alpha survives both reference encoding and result saving. Resolution is 1k/1.5k/2k or custom: 240-11520 per dimension, 921600-8294400 total pixels, aspect 1:16-16:1. Custom omits resolution; presets omit stale hidden dimensions.

Background auto/transparent/opaque applies only to generation/editing; transparent requires PNG. Watermark and optional safety_identifier up to 64 characters are exposed. The independent seed controls ComfyUI caching only and is not submitted.

Decomposition requires one image, an optional 0-2000-character prompt, auto/1k/1.5k/2k, max_images=2-100 including the base, and text_recognition. The requested maximum is not a fixed output count. Outputs retain complete ordered IMAGE/MASK lists, URLs, actual count, task/response, local paths and layers_json. Files retain their own dimensions; example JoinImageWithAlpha/SaveImage nodes save every layer. Missing metadata does not create fabricated text or bounding boxes.

Generation has a concurrent-submit wrapper preserving RGBA through the image collector. Multi-list decomposition is not forced into a single-image collector. Both nodes retain standard skip_error output types.

All six IDs passed actual testing: domestic/global transparent PNGs were 1248x832 and 1184x880; editing returned decodable JPEG. Both decomposition tasks returned a base and transparent layer with differing dimensions, all downloaded with aligned masks/files/metadata. The 2-100 limits and 100-item completeness were tested offline, not by requesting 100 live images.

## Tripo 3D

Six groups under `Seedance/3D/Tripo` use POST/GET `/v1/3d/generations`, following the [LLMS documentation](https://api.seedance.nz/docs/llms.txt).

| Node | Models and inputs | Examples |
| --- | --- | --- |
| `Tripo_Generate` | H v3.1/v3.0/v2.5 and P2/P1, each with text/single-image/multiview generation: 15 models | [Text](examples/tripo-p-p1-text-to-3d示例.json), [image](examples/tripo-h-v3.1-image-to-3d示例.json), [multiview](examples/tripo-h-v3.1-multiview-to-3d示例.json) |
| `Tripo_Texture` | v3.0/v2.5 retexturing from a public model URL plus text, one image or four views | [Text](examples/tripo-texture-v3.0示例.json), [image](examples/Tripo贴图单图.json), [four views](examples/Tripo贴图四视图.json) |
| `Tripo_Retopology` | v2/v1; v1 requires a positive face limit, v2 permits omission | [v2](examples/tripo-retopology-v2示例.json), [v1](examples/tripo-retopology-v1示例.json) |
| `Tripo_Mesh` | segment-v1/v2, smartsegment and complete | [Segmentation](examples/tripo-mesh-segment-v1示例.json), [image smart segmentation](examples/tripo-mesh-smartsegment示例.json), [model smart segmentation](examples/Tripo智能分割模型输入.json), [completion](examples/tripo-mesh-complete示例.json) |
| `Tripo_Convert` | GLTF/FBX/USDZ/OBJ/STL/3MF conversion | [Convert](examples/tripo-convert示例.json) |
| `Tripo_Splat` | One image to `.splat`; returns the saved local file path | [Splat](examples/tripo-image-to-splat示例.json) |

- Multiview requires 2-4 contiguous references in **front, left, back, right** order, unlike Hitem's front/back/left/right. Each socket accepts one image, not a batch, at most 20 MiB after encoding. Reusing a multiview task requires multiview_task_id and no image connections.
- Tool model_url accepts a public model file URL, including a previous node's model_url output, not a task ID. Source formats are GLB/GLTF/FBX/OBJ/STL up to 150 MB; model-based smart segmentation requires GLB. Replace example.com placeholders before using standalone tool examples. Completion examples include a connected segmentation node. Result URLs may expire after roughly 24 hours: saved files remain local, but subsequent tools still require a valid public URL.
- task_id identifies the platform task; tripo_task_id identifies the upstream Tripo task. Completion must receive segmentation's tripo_task_id, never its platform ID. See the [connected chain](examples/Tripo生成分割补全连线.json).
- part_names_json is extracted from GLB nodes[].name and may feed tool part_names. JSON string arrays and comma-separated names are accepted: case-sensitive, unique, no embedded commas, at most 1024 joined characters. Blank selects all parts; any unknown name fails the whole task.
- api_default omits optional fields. face_limit=0, texture_size=0 and native seed=-1 also omit their fields. model_seed/texture_seed/image_seed are native API seeds; the separate seed is ComfyUI cache-only with Fixed/Randomize controls.
- Files are selected by name/type, not URL suffix. Actual result_url can use a different public mirror; typed modelUrl is authoritative. Models and optional previews are downloaded with original formats and a file manifest. ZIP remains an archive. Native GLB output supports recent ComfyUI preview/save nodes; other conversion formats and Splat require a compatible tool rather than GLB saving.
- compress=geometry is shown only for supported models and defaults off. Its GLB requires a Meshopt-capable viewer; compressed generation and universal viewer support were not tested. skip_error remains off by default and follows existing error-skipping behavior when enabled.

[All example workflows](examples). Only three actual tasks were created: generated GLB 1,762,028 bytes/1 mesh, segmented GLB 2,790,512 bytes/8 meshes, and selected-part completion 2,258,572 bytes/8 meshes. Remaining IDs received offline contract/workflow validation, not individual live generation tests.

## Hitem3D and Meshy 6

These independent nodes live under `Seedance/3D` and use POST/GET `/v1/3d/generations`. Image paths upload local references without a prompt; Meshy text mode requires a prompt and no image. They do not reuse Hunyuan's face_count, generate_type or view ordering.

| Node | Models and parameters |
| --- | --- |
| `Hitem3D_V2` | `hitem3d-v2-image-to-3d`, `hitem3d-v2-multi-image-to-3d`; request_type mesh/both; resolution 1536/1536pro; face 100000-2000000, default 1000000. |
| `Hitem3D_Portrait_V2_1` | `hitem3d-portrait-v2.1-image-to-3d`, `hitem3d-portrait-v2.1-multi-image-to-3d`; resolution 1536pro only; other controls as above. |
| `Meshy_6_Global` | Default image-to-3D requires one image. Text-to-3D requires a 1-600-character prompt, art_style realistic/sculpture and optional enable_prompt_expansion. Both support topology, target_polycount 100-300000, symmetry_mode, should_remesh, enable_pbr and ta_pose; should_texture is image-only. |

Single-image models require exactly image1. Hitem multi-image models require 2-4 contiguous sockets in front, back, left, right order. Every socket requires one image, not a batch. All count/shape/encoded-file checks run before the first upload.

Meshy api_default omits optional fields. Target polygon count 0 likewise requests API defaults without submitting 0. Explicit true/false choices become JSON booleans; false is preserved. Text defaults to realistic style with prompt expansion disabled. Mode switching shows applicable controls without deleting linked sockets; text execution rejects still-connected images.

Outputs include a native FILE_3D for recent ComfyUI Preview3D/SaveGLB (Save 3D Model), plus URL, local path, task ID and response. GLB is preferred and its header, length and JSON are checked. A GLB inside a ZIP is safely extracted rather than relabeling the archive. Seeds are cache-only; Fixed reuses cached results when inputs stay unchanged. Default-off skip_error returns a valid native placeholder on failure.

Six credential-free examples connect native preview and saving; image workflows also include image loading:

- Hitem3D v2: [single image](examples/hitem3d-v2-image-to-3d图生3D.json), [front/back views](examples/hitem3d-v2-multi-image-to-3d多图生3D.json).
- Portrait v2.1: [single image](examples/hitem3d-portrait-v2.1-image-to-3d图生3D.json), [front/back views](examples/hitem3d-portrait-v2.1-multi-image-to-3d多图生3D.json).
- Meshy 6 Global: [image-to-3D](examples/meshy-6-global-image-to-3d图生3D.json), [text-to-3D](examples/meshy-6-global-text-to-3d文生3D.json).

Actual verification on 2026-11-05 used face=100000 for all four Hitem models: mesh for single-image paths and both with front/back references for multi-image paths. All four GLBs contained actual meshes; each multi-image result contained two textures. Meshy completed with target_polycount=100, triangle topology, remeshing enabled, and texture/PBR disabled. The textured Hitem multi-image runs took approximately 18-20 minutes; wait for a terminal status instead of submitting again during processing. No runtime outputs or task information are stored in examples.

## HY Preview, Muse and New FLUX Models

These are independent registrations and do not replace older nodes. Connect one IMAGE per socket using ComfyUI LoadImage. References preserve socket order, and all count/encoded-size checks run before any upload.

| Node | Supported inputs |
| --- | --- |
| `HY_Image_3_5_Preview` | `zhenzhen-image-hy-v3.5-preview`; 0-5 references; 1K/2K/4K; common `size` ratios or `custom`; custom width/height each 256-8192, at most 8,294,400 pixels. Multiples of 16 are recommended, not required. |
| `Muse_Image` | `zhenzhen-image-muse`; 0-9 references totaling at most 11 MiB; auto, 1:1, 16:9, 9:16, 4:3, 3:4, 3:2 or 2:3. The model chooses output dimensions and format. |
| `Muse_Video` | `zhenzhen-video-muse`; the same reference and ratio limits; fixed approximately 10-second 720p video with audio. References guide composition, not exact first/last frames. |
| `Flux_3_Image_Variants` | `flux-3-image-t2i`, `flux-3-image-i2i`, `flux-3-image-klein-t2i`, `flux-3-image-klein-i2i`. T2I rejects images; I2I requires 1-10 references, each encoded file at most 10 MB. |

HY `custom` submits paired width/height, while preset modes omit hidden dimensions. HY seed 0 requests upstream randomness. Muse seeds are cache-only: Fixed reuses cached results when all inputs remain unchanged.

All four FLUX models support 768sq/1k/1.5k/2k/4k, the existing 15 ratios plus auto, and safety tolerance 0-4. Standard shows grounding; Klein shows steps and output format. Steps 0 and format api_default omit those fields. Klein seeds accept 0-2147483647; Standard seeds only control the cache. The four new models do not submit `n` or inherit the legacy `flux-3-image` payload.

Credential-free examples:

- HY: [text](examples/HY35Preview文生图.json), [two references](examples/HY35Preview多图编辑.json), [custom dimensions](examples/HY35Preview自定义尺寸.json).
- Muse Image: [text](examples/MuseImage文本生成.json), [two references](examples/MuseImage多图参考.json).
- Muse Video: [text](examples/MuseVideo文本生成.json), [two references](examples/MuseVideo多图参考.json).
- FLUX Standard: [text](examples/flux-3-image-t2i文生图.json), [editing](examples/flux-3-image-i2i图像编辑.json).
- FLUX Klein: [text](examples/flux-3-image-klein-t2i文生图.json), [editing](examples/flux-3-image-klein-i2i图像编辑.json).

Actual verification on 2026-11-01: HY returned 1024x1024 text generation and 1280x720 two-reference custom-size output. Muse Image returned 1600x1600 text output and 1920x1280 two-reference output. All four FLUX models returned 768x768 images. Both Muse video paths returned 10-second 1280x720 H.264/AAC videos; Motion Standard returned 15-second 1280x720 H.264/AAC. All videos downloaded and fully decoded, not merely reached a successful task status.

## Legacy FLUX 3 Image and Vidu Q4

FLUX requires a non-empty prompt and accepts up to ten ordered local images. Resolution is `768sq`, `1k` (default), `1.5k`, `2k`, or `4k`. Select `auto` or one of 15 fixed aspect ratios; `grounding` defaults to true and `safety_tolerance` accepts 0-4 (default 2). The request uses `/v1/image/generations` and produces one IMAGE result.

Vidu Q4 keeps domestic/global I2V and R2V in one independent node. I2V requires exactly `image1` and allows an empty prompt. R2V requires a prompt and 1-15 images, optionally with up to three local AUDIO inputs or public MP3 URLs. Choose only one source per audio slot. Local audio requires FFmpeg, optionally configured with `SEEDANCE_FFMPEG`.

Vidu supports 3-16 seconds (default 5) and `540p`, `720p` (default), `1080p`, `2k`, or `4k`. Only R2V submits a ratio: `16:9` (default), `9:16`, `1:1`, `4:3`, or `3:4`. `generate_audio` and `is_rec` default to true; `watermark` defaults to false. The node uses `/v1/video/generations`, not Q3's request contract. Both new nodes use cache-only seeds and do not send undocumented seed fields to the API.

## Example Workflows

The [`examples`](examples) directory contains safe workflows with empty API key fields and no saved runtime results. It includes:

- Seedance 2.0 and Seedance 2.5 T2V/I2V/Multi workflows.
- Eight Wan 3.0 standard/Prime domestic/global I2V/R2V workflows.
- Four Omni 1.1 Flash Lowprice workflows covering text, first-frame, reference-image, and reference-video generation.
- FLUX 3, Hailuo H3/H3 Max, MiniMax H3, Kling, Vidu, HappyHorse, and Zhenzhen Video workflows.
- `flux-3-image*.json`: two legacy FLUX workflows and four new Standard/Klein T2I/I2I workflows.
- `vidu-q4-preview*.json`: four domestic/global I2V and image-plus-audio R2V workflows.
- `zhenzhen-image-nb-2.1*.json`: independent NB 2.1 text generation and local-image editing workflows.
- Seedream Pro/Flash, Qwen Image, Zhenzhen Image including six G v2.5 generation/editing examples, Midjourney, segmentation, region-editing, and layer-decomposition workflows.
- Hunyuan 3D preview/save workflows.
- Doubao, Qwen3 TTS, MiniMax Audio, Mureka, Whisper, Suno, and Flow Music workflows.
- Serial and concurrent generation examples.

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `SEEDANCE_API_KEY` | empty | API key used when no configuration node is connected |
| `SEEDANCE_BASE_URL` | `https://api.seedance.nz` | API gateway base URL |
| `SEEDANCE_POLL_INTERVAL` | `4` | Polling interval in seconds |
| `SEEDANCE_MAX_POLL_TIME` | `1800` | Maximum polling duration in seconds |
| `SEEDANCE_TIMEOUT` | `60` | Task submission request timeout |
| `SEEDANCE_UPLOAD_TIMEOUT` | `180` | Media upload timeout |
| `SEEDANCE_CA_BUNDLE` | empty | Optional custom CA bundle path |
| `SEEDANCE_FFMPEG` | auto | Optional FFmpeg executable path |
| `SEEDANCE_CURL` | auto | Optional system curl executable path |
| `SEEDANCE_SSL_VERIFY` | `1` | Set to `0` only for temporary TLS troubleshooting |
| `SEEDANCE_IMAGE_CONCURRENCY` | `30` | Image worker count from 1 to 30 |
| `SEEDANCE_VIDEO_CONCURRENCY` | `10` | Video worker count from 1 to 10 |

Generated-result size limits can also be adjusted with `SEEDANCE_IMAGE_MAX_MIB`, `SEEDANCE_AUDIO_MAX_MIB`, `SEEDANCE_FILE_MAX_MIB`, and `SEEDANCE_VIDEO_MAX_MIB`.

## Reliability

- Task creation avoids replaying ambiguous requests that may already have reached the upstream provider.
- Polling tolerates temporary network, response, and JSON failures.
- Media downloads use streaming reads, browser-compatible headers, integrity checks, and media-specific limits.
- Failed direct downloads retry without environment proxy settings and can fall back to system curl.
- File downloads use atomic temporary files and remove partial results after failure.
- Video results require a valid MP4 `ftyp` header; audio must decode successfully before returning.
- Each worker thread owns its HTTP session, preventing mutable session state from crossing concurrent tasks.
- `skip_error=true` returns contract-compatible placeholders so later batch items can continue.

## Troubleshooting

### Nodes Do Not Appear

Confirm the plugin path is:

```text
ComfyUI/custom_nodes/ComfyUI_Seedance
```

Install dependencies and restart ComfyUI.

### Missing API Key

Connect `Seedance API Config`, set `SEEDANCE_API_KEY`, or create `config/.env`.

### TLS Certificate Errors

On Windows, the default configuration uses both the Requests CA bundle and the system trust store. No additional `truststore` installation is required.

First update the networking packages in ComfyUI's Python environment:

```bash
python -m pip install -U requests certifi
```

For a corporate proxy, set `SEEDANCE_CA_BUNDLE` to a trusted CA bundle supplied by your administrator and restart ComfyUI. Do not disable certificate verification to work around a connection error.

### `native1080p` or `native4k` Is Rejected

Seedance 2.0 requires a Standard model for `native1080p` or `native4k`. Seedance 2.5 Standard supports `native1080p` but not `native4k`. Select a documented resolution for the active model.

### Multimodal Uploads Start Slowly

Large or numerous local media inputs must finish uploading before generation begins. The plugin reports upload progress and retries temporary upload failures.

### Generated Media Is Visible Remotely but Not in ComfyUI

Result delivery may be slower on some networks. The plugin uses direct, no-proxy, and system download paths with a 60-second read timeout and media-specific total limits. Check the ComfyUI console for sanitized transport diagnostics.

## Security and Data Handling

- Prompts and connected reference media are sent to the configured API endpoint.
- Never place API keys in public workflows or commits.
- Example workflows keep API keys and runtime fields empty.
- Temporary result URLs may expire; save important outputs locally.
- Runtime task identifiers, signed URLs, and generated media are not stored in this repository.

## Links

- [Chinese README (Default)](README.md)
- [API Documentation](https://api.seedance.nz/docs/)
- [GitHub Repository](https://github.com/T8mars/ComfyUI_Seedance)
- [Issue Tracker](https://github.com/T8mars/ComfyUI_Seedance/issues)
