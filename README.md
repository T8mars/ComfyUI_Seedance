# ComfyUI_Seedance

**语言：简体中文（默认） | [English](README_EN.md)**

## 入口导航

| 入口 | 适合用户 | 说明 | 打开 |
| --- | --- | --- | --- |
| 贞贞的平价AI小铺（国内版） | 国内用户、国内模型优先 | 主要调用国内模型，适合国内模型工作流。 | <a href="https://api.seedance.nz/sign-up?aff=5f4w"><kbd>进入国内版平价AI小铺</kbd></a> |
| 贞贞的AI工坊（海外版） | 海外用户、海外模型优先 | 主要调用海外模型，也包含部分国内模型。 | <a href="https://ai.t8star.org/register?aff=dP7j"><kbd>进入海外版AI工坊</kbd></a> |
| RunningHub APIKEY（国内版） | 需要适配更多 AI 应用的国内用户 | 适配更多 AI 应用，并可体验最新模型。 | <a href="https://www.runninghub.cn/user-center/1819214514410942465/webapp?inviteCode=rh-v1121"><kbd>获取国内版 APIKEY</kbd></a> |
| RunningHub APIKEY（海外版） | 海外模型、更宽松审核场景 | 审核更宽松，支持海外模型。 | <a href="https://www.runninghub.ai/user-center/1907375370302308353/webapp?inviteCode=rh-v1121"><kbd>获取海外版 APIKEY</kbd></a> |

# 👋🏻 Welcome to 贞贞的平价AI小屋

<img src="https://github.com/T8mars/Comfyui-zhenzhen/blob/main/pic/1.png" width="30%" alt="My favorite girl">
My favorite girl Go YounJung

# 网站宗旨：

本站开设初衷是方便粉丝朋友体验最新 AI 模型，仅服务于粉丝朋友，望理解。

Seedance 2.0 / 2.5 / FLUX 3 Video / HappyHorse / Wan 2.7 / Wan 3.0 / Kling / Hailuo 2.3 / Hailuo H3 / Hailuo H3 Max / MiniMax-H3 / MiniMax H3 OW / Vidu Q3 / Zhenzhen Video G / Animate 动作迁移系列视频生成、混元 3D v3.1 文生/多视图图生 3D、MiniMax H3 Context IR 视频提示词增强、FlashVSR / VOSR2 / Zhenzhen Upscaler 视频超分、VOSR2 4K 图片超分、Seedream / Dola Seedream / Qwen Image 3.0 / Qwen Image Global 2.1 / Zhenzhen Image G v2.5 / G / GK / Nano Banana / Midjourney 图片生成、GK v2 智能分割与区域编辑、Seedream / Dola Seedream 图层拆分、Midjourney 图生视频、Qwen3 TTS / MiniMax / Mureka / Doubao 音频生成、Whisper 语音转写以及 Suno / Flow Music 音乐 API 的 ComfyUI 节点插件，默认接入 [api.seedance.nz](https://api.seedance.nz)。

本插件提供视频、图片、音频、语音转写、Suno / Flow Music 与 Midjourney 工作流。Suno 使用一个 35 合 1 节点完成音乐生成、自定义模型训练、V6 公网音频翻唱/续写、歌词、素材导入、参考生成、混合、分轨、导出、编辑和分析；Flow Music 使用一个 9 合 1 节点完成生成、歌词、上传、续写、替换、改编、分轨、音频导出和音乐视频；Midjourney 使用一个 16 合 1 节点完成生成、融合、描述、编辑、放大、变体、扩图、局部重绘和图生视频；本地参考素材会自动上传到 API，不需要额外准备图床或外链。

## Nano Banana 3

**透明 PNG**：[标准版示例](examples/zhenzhen-image-nb-3透明背景.json) · [低价版示例](examples/zhenzhen-image-nb-3-lowprice透明背景.json)。文生图和编辑都可在种子控制后选择 `background`。默认 `opaque` 保持旧工作流的 RGB 输出；`transparent` 返回 RGBA，可直接连「保存图片」，并自动在 `output/seedance/` 保留原始 PNG。普通节点的 `mask` 是反向 Alpha（透明处为 1），`local_path` 仅在透明模式返回路径。并发接收图片也保留 RGBA；需要 RGB 的下游节点请先分离 Alpha。参见[真真 AI 接口说明](https://www.zzai.app/docs/nano-banana-3.html)。

独立节点 `Zhenzhen Image Nano Banana 3 生成/编辑` 支持 [文生图](examples/zhenzhen-image-nb-3文生图.json)和[参考图编辑](examples/zhenzhen-image-nb-3图像编辑.json)。不接图为文生图；编辑可按端口顺序接入最多 14 张，连接后会显示下一个参考图端口。分辨率为 1K、2K、4K 或 8K，每次输出一张。节点也有并发提交版本；ComfyUI 的种子仅控制本地缓存，不发送到 API。

### H3 极速换角与 Nano Banana 3 图层拆分

- [MiniMax H3 极速换角](examples/minimax-h3-comfyui-charswap-fast-token.json)：一张单人参考图和一段单人 MP4，时长选 5–15 秒且不超过原视频；不需要提示词。也支持视频并发提交。
- [Nano Banana 3 图层拆分](examples/zhenzhen-image-nb-3-layer-decomposition.json)：一张源图拆为 3–6 张同尺寸 PNG，支持逐层描述。背景在第一层，前景保留透明通道。节点同时保存原始文件并输出按顺序排列的图层和遮罩。

### Nano Banana 3 低价版

独立节点支持 [文生图](examples/zhenzhen-image-nb-3-lowprice文生图.json) 与 [参考图编辑](examples/zhenzhen-image-nb-3-lowprice图像编辑.json)，可选 1K、2K、4K、8K 和自动画幅，最多按序连接 14 张参考图（每张上传不超过 10 MB）。ComfyUI 种子仅控制本地缓存，不发送到 API；普通 NB3 和 NB3 图层拆分不受影响。

### LTX 视频去字幕与水印、FLUX 3.1 Video

- [LTX 去字幕与水印](examples/ltx-subtitle-watermark-remove.json)：输入一段自己有权处理的 5–20 秒 MP4/MOV，不用填写提示词或输出时长。
- FLUX 3.1 Video：[文生](examples/flux-3.1-video-text.json)、[首帧](examples/flux-3.1-video-frame.json)、[混合参考](examples/flux-3.1-video-reference.json)。支持 5–20 秒、720p 至 4K，输出带音轨；混合参考最多 8 项媒体。自动模式下单图视为首帧，单图作参考时请选择 reference。

### Seedance 2.0 / 2.5 Discount 与 Nano Banana 3 低价分层

- **Seedance 2.0 Discount**：[文生](examples/seedance-2.0-discount-t2v.json)、[首尾帧](examples/seedance-2.0-discount-i2v.json)、[多模态（示例用单张参考图）](examples/seedance-2.0-discount-multi.json)。480p/720p、4–15 秒。多模态最多 9 图、3 视频、3 音频，合计最多 12 项；参考视频累计最多 15 秒。
- **Seedance 2.5 Discount**：[文生](examples/seedance-2.5-discount-t2v.json)、[首尾帧](examples/seedance-2.5-discount-i2v.json)、[混合参考](examples/seedance-2.5-discount-multi.json)。480p/720p、4–30 秒，接入参考视频时输出最多 20 秒。多模态最多 30 图、10 视频、10 音频，合计最多 50 项，参考视频加音频总长不超过 30 秒。两种节点都有视频并发提交版，不开放样片、自动时长或上游种子。
- **[Nano Banana 3 低价分层](examples/zhenzhen-image-nb-3-layer-decomposition-lowprice.json)**：输入 1 张图，拆成 3–6 张从下到上排列的 PNG 图层，支持 1K、2K、4K 及逐层描述。工作流已连接透明度合并和保存节点；ComfyUI 种子仅用于缓存，原版分层节点保持不变。

## v0.28.39（2027-01-01）

导入示例后，在 **Seedance API Config** 填写自己的密钥；连接本地图片、录音或视频时，请在加载节点里选择实际文件。支持多个素材的节点会在接上前一个输入后显示下一个。图片和视频生成也可用并发提交节点。

| 工作流 | 使用说明 |
| --- | --- |
| Qwen Audio 4：[语音合成](examples/qwen-audio-4-tts.json) · [语音转写](examples/qwen-audio-4-asr.json) | 同步返回音频或文字。合成支持 WAV、MP3 和语速；转写通过 AUDIO 输入上传。 |
| Qwen Image 3.5：[文生图](examples/qwen-image-3.5-t2i.json) · [图像编辑](examples/qwen-image-3.5-i2i.json) | 编辑支持 1–10 张参考图，每次 1–6 张结果。尺寸可自动、按比例或自定义。持续编辑和透明输出不能同时开启。 |
| [MJ 2.5D](examples/comfyui-mj-25d.json) | 独立文生图模型，可调像素量和缩放倍数，不是 Midjourney V9。 |
| [短剧还原剧本](examples/drama-script.json) | 按集连接 1–100 段同分辨率硬字幕视频。内联正文自动保存为 Markdown，文件结果见 local_paths。 |
| [智能擦除](examples/smart-erase.json) · [Astra FI 插帧](examples/comfyui-astra-fi.json) | 手动擦除支持时间段或矩形规则。插帧请设置比源视频更高的帧率，最高 120 fps。 |
| H3 数字人：[Dasiwa Avatar](examples/comfyui-h3-dasiwa-avatar.json) · [Singularity V3](examples/comfyui-h3-singularity-v3.json) | 1–3 张参考图和一段足够长的录音，按所选秒数从开头截取。 |
| 参考生视频：[EverWorld Omni 1](examples/comfyui-everworld-omni-1.json) · [Dasiwa V6](examples/comfyui-h3-dasiwa-v6.json) | 分别支持 1–2 和 1–9 张图。 |
| [H3 视频编辑](examples/comfyui-h3-video-edit.json) | MP4 + 1–4 张参考图。主视频与可选对比视频分别输出。 |
| [MAGI 2.5](examples/magi-2-5.json) | 文生或多参：最多 50 图、10 视频、10 音频，单图也是参考图。用 @Image1、@Video1、@Audio1 指代。 |
| Seedance 2.6 Discount：[文生视频](examples/seedance-2.6-discount-t2v.json) · [首尾帧](examples/seedance-2.6-discount-i2v.json) | 4–30 秒，720p、1080p、2k、4k。图生跟随首帧，尾帧可选且须同比例。与 LowPrice 分开。 |

## v0.28.38（2026-12-30）

- 修复 [#4](https://github.com/T8mars/ComfyUI_Seedance/issues/4)：Windows 便携环境缺少签发机构证书时，插件原先可能跳过 Requests 的默认 CA 证书包，导致上传失败。现在默认同时使用 Requests 证书包和 Windows 系统信任库，保留自定义 CA 配置，保持证书校验开启。
- Midjourney 普通节点和图片并发提交节点的 Imagine 新增 V9、Fast、高清与思考模式，附 5 份示例。默认版本仍是 8.2；旧工作流无需修改。
- **V9 验证范围**：本地参数、连线和工作流重载测试通过。发布前实测中，服务端受理后返回失败，包括直接使用文档示例的请求，尚未验证出图和后续 4K 放大。

### Midjourney V9

在「Midjourney 图像与视频（16 合 1）」或「并发提交｜Midjourney 图片」选择 **Imagine → 模型版本 9**。界面自动切换为 Fast。旧工作流不需要改，默认版本仍为 8.2。

- [文生图](examples/midjourney-v9-imagine.json) · [参考图](examples/midjourney-v9-reference.json) · [高清](examples/midjourney-v9-hd.json) · [思考](examples/midjourney-v9-thinking.json) · [高清＋思考](examples/midjourney-v9-hd-thinking.json)。每份示例都连接了 4 个保存图片节点。
- 高清（`hd`）比例为 1:4 至 4:1，可与思考（`thinking`）一起开启。V9 不发送质量控件；请移除草图、Niji、角色／深度参考、提前停止及冲突的提示词参数。用 `--v 9` 时将版本设为 `unset`。外接速度请用 `fast`。
- Imagine、Edits 的 `sref` 可填图片 URL、数字代码或 `random`；`personalize` 可填情绪板代码，多个用空格分隔。
- 变体、重抽和选图沿用上游 `task_id`，不再指定版本。选图用 U1–U4；4K 放大只使用实际返回的 `buttons_json` 里对应的 `customId`，不要把选图当成 4K。V9 不支持平移、扩图、局部重绘和重塑。编辑时请把输出图片接到 Edits，选 8.2。
- 小屋文档：[版本与后续操作](https://www.zzai.app/docs/mj-overview.txt) · [Imagine 参数](https://www.zzai.app/docs/mj-imagine.txt)

## v0.28.37（2026-12-28）

- 修复通过 Comfy Registry 安装后，生成节点不显示「获取平价版APIKEY」按钮的问题。现在按实际安装目录识别插件，不再要求目录名为 `ComfyUI_Seedance`。
- 同步修复非默认目录下旧工作流的种子控件兼容逻辑。无需改名或重建工作流；更新后请重启 ComfyUI，并强制刷新浏览器。

## v0.28.36（2026-12-28）

- Nano Banana 3 标准版和低价版新增 `background`。选择 `transparent` 可直接保存透明 PNG，普通节点另提供遮罩和原图路径。并发接收保留透明通道；旧工作流默认仍为 `opaque`。
- 标准版新增 8K。更新 4 份文生图和编辑工作流，新增 [标准版透明背景](examples/zhenzhen-image-nb-3透明背景.json) 和 [低价版透明背景](examples/zhenzhen-image-nb-3-lowprice透明背景.json) 示例。
- 修复部分示例的种子控制和比例错位，以及旧 Midjourney 工作流加载时参数未正确恢复的问题。

## v0.28.35（2026-12-26）

可灵 4.5 多图参考、Seedance 2.6 Global Flash、LLM 和 19 个独立节点

### 可灵 4.5 Preview · 多图参考

- [多图参考示例](examples/kling-v4.5-preview-i2v-reference.json)：选择图生视频模型，切换到 `generation_type = reference`，按顺序连接 1–9 张图，接完一张出现下一张。用「图1」「图2」或 `Image 1`、`Image 2` 指代素材。两张图也按参考图处理，可单独设置画幅。
- 旧工作流默认 `frame`：首帧必填、尾帧可选，画幅跟随首帧。两种模式都需要提示词。新版支持 4–45 秒，原 3 秒示例加载时调至 4 秒，不再提交水印字段。
- [多图参考 → 480p 样片 → 1080p 正片](examples/kling-v4.5-preview-draft-to-video-reference.json)：正片节点只接收同账号 14 天内成功的 480p 样片任务 ID，沿用样片参数和图片，不需要再次接图。要换参考图，请先生成新样片。

在原 **Seedance 2.6** 和 **LLM API** 节点的模型下拉框中切换新模型。下表为 28 份工作流，导入后先填写 API 配置，按需替换示例素材。新增的 17 个图片和视频节点也可用「并发提交」。

| 功能 | 示例工作流 |
| --- | --- |
| Seedance 2.6 Global Flash | [文生视频](examples/seedance-2.6-global-flash-t2v.json) · [图生视频](examples/seedance-2.6-global-flash-i2v.json) · [多模态参考](examples/seedance-2.6-global-flash-multi.json) |
| Seedance 2.5 特价版 | [文生视频](examples/seedance-2.5-lowprice-text.json) · [图片参考](examples/seedance-2.5-lowprice-image.json) · [多模态参考](examples/seedance-2.5-lowprice-reference.json) |
| LLM 对话 | [Kimi K3.2 Flash 文本](examples/llm-moonshotai-kimi-k3.2-flash-text.json) · [混元 4.1 Flash 文本](examples/llm-tencent-hy4.1-flash-text.json) · [混元流式识图](examples/llm-tencent-hy4.1-flash-vision.json) |
| 图像生成与编辑 | [MOSS 观澜](examples/comfyui-moss-guanlan.json) · [Qwen 2511 试衣](examples/comfyui-qwen-2511-tryon.json) · [FLUX.2 Klein 局部重绘](examples/comfyui-flux-2-klein-inpaint.json) |
| 多图输出 | [角色卡](examples/comfyui-character-card.json) · [动漫转真人](examples/comfyui-anime-to-photo.json) |
| 语音 | [IndexTTS2](examples/comfyui-indextts2.json) · [VoxCPM2](examples/comfyui-voxcpm2.json) |
| H3 SelfLift | [音频驱动角色](examples/comfyui-h3-selflift-avatar.json) · [人像与场景](examples/comfyui-h3-selflift-scene.json) · [双采样](examples/comfyui-h3-selflift-dual.json) · [三图音乐视频](examples/comfyui-h3-selflift-mv.json) |
| H3 视频 | [音频驱动](examples/comfyui-h3-audio.json) · [角色替换](examples/comfyui-h3-character-swap.json) · [人物替换](examples/comfyui-h3-person-swap.json) · [独立生成](examples/comfyui-h3-continue-standalone.json) · [续写](examples/comfyui-h3-continue.json) |
| 动作与深度 | [Wan 舞蹈迁移](examples/comfyui-wan-animate-dance.json) · [Wan 全身动作](examples/comfyui-wan-animate-motion.json) · [DepthCrafter](examples/comfyui-depthcrafter.json) |

- **视频规格**：Global Flash 提供 480p、720p、native1080p。多模态模式按连接顺序展开，最多 10 张图、5 段视频、5 段音频。2.5 特价版为 720p、4–30 秒，仅支持文字、图片和音频参考（最多 30 图、10 音频），不能接视频或指定首尾帧。
- **角色与动作**：H3 续写开启 `context_enabled` 后把上一段接到 `previous_video`，不要占用 `video1`。人物替换始终用 `video1` 接原片（640×360、有声、24 fps，时长与选择一致）。H3 角色替换和 Wan 全身动作请使用正脸清晰的人像和单人视频，插画可能无法识别；舞蹈迁移要求 512×512、24 fps、49 帧。
- **图像**：试衣依次连接 3:4 人物照和服装图。局部重绘连接 1024×1024 图片与遮罩，白色重绘、黑色保留。角色卡分开保存整卡、特写、三视图；动漫转真人分别保存六张效果图与一张对比图。
- **对话与语音**：Kimi 仅支持文本，混元可识图。IndexTTS2 按音色、情绪顺序连接两段已授权录音，VoxCPM2 只需音色。每段 3–8 秒、16–48 kHz；朗读文本 1–48 字符。
- **超时处理**：新视频节点提交后默认等候响应 180 秒。若超时且未收到任务 ID，请先检查后台是否已创建任务，避免重复提交。

## v0.28.34（2026-12-24）

### 土豆文武短剧、图像与视频、文本向量、语音和图文决策

将示例 JSON 拖入 ComfyUI，在 Seedance API Config 填入自己的密钥。含加载节点的示例需选择本地图片、视频或音频。

| 节点 | 工作流 | 用法 |
| --- | --- | --- |
| MiniMax H3 Turbo · 土豆文武短剧 | [文生视频](examples/minimax-h3-turbo-se-tudou-drama-text.json) · [图片和音频参考](examples/minimax-h3-turbo-se-tudou-drama-reference.json) | 3–15 秒。最多 9 张图、3 段音频，按连接顺序用 `<Picture 1>`、`<Audio 1>` 引用。音频合计不超过 15 秒。 |
| MOSS + Krea 2 | [文生图](examples/comfyui-moss-krea2.json) | 选择 1K、2K 或 4K，输出单张 PNG。 |
| Aliyun | [视频超分](examples/aliyun-video-superres.json) | 输入 MP4/MOV，宽高各放大 2 倍，输出码率 1–20 Mbps。 |
| Seedance LLM · `zhenzhen-sn-5.6` | [文本](examples/llm-zhenzhen-sn-5.6-text.json) · [识图](examples/llm-zhenzhen-sn-5.6-vision.json) | 支持流式输出。用 `reasoning_effort` 调节推理强度，默认由接口决定。 |
| Seedance LLM · `zhenzhen-op-5.6` | [文本](examples/llm-zhenzhen-op-5.6-text.json) · [识图](examples/llm-zhenzhen-op-5.6-vision.json) | 支持流式输出。用 `reasoning_effort` 调节推理强度，默认由接口决定。 |
| SubQ Snap 1.3 | [文本](examples/zhenzhen-subq-snap-1.3-text.json) · [识图](examples/zhenzhen-subq-snap-1.3-vision.json) | 输入场景与问题 JSON，可附 16 张图。在 `answers_json` 读取单选、是非和分级评分结果。 |
| Inworld TTS 2 | [标准版](examples/inworld-tts-2.json) · [Flash](examples/inworld-tts-2-flash.json) | 499 个音色，支持语速调节。只有标准版支持语气指令；切换到 Flash 会保留但不发送该指令。 |
| Voxtral Mini TTS 3.1 | [语音合成](examples/voxtral-mini-tts-3.1.json) | 66 个音色，可在正文插入 `[pause]` 等标签。 |
| Inworld STT 1.5 | [语音转写](examples/inworld-stt-1.5.json) | 选择 `verbose_json`，从 `response.words` 读取逐词时间戳。 |
| Voxtral Transcribe 3.1 | [Mini](examples/voxtral-mini-transcribe-3.1.json) · [Small](examples/voxtral-small-transcribe-3.1.json) | 选择 `verbose_json`，从 `response.segments` 读取逐句时间戳。 |

### Seedance 文本向量（Embeddings）

向量用于检索和相似度比较，不返回聊天回答。选择 `text` 输入一整段，`lines` 按非空行分条，或用 `json` 输入字符串数组（如 `["红色单车","蓝色单车"]`）。示例预览 `summary`；下游请连接 `vectors_json`，得到按输入顺序排列的二维数组。单条文本也返回一行。建库和查询请使用同一模型。

- [baai/bge-m3](examples/embedding-baai-bge-m3.json) · 批量
- [qwen/qwen3-embedding-4b](examples/embedding-qwen-qwen3-embedding-4b.json) · 批量
- [qwen/qwen3-embedding-8b](examples/embedding-qwen-qwen3-embedding-8b.json) · 批量
- [zhenzhen/gm-embedding-001](examples/embedding-zhenzhen-gm-embedding-001.json) · 批量
- [zhenzhen/gm-embedding-2](examples/embedding-zhenzhen-gm-embedding-2.json) · 批量
- [zhenzhen/pplx-embed-v1-0.6b](examples/embedding-zhenzhen-pplx-embed-v1-0.6b.json) · 单段
- [zhenzhen/text-embedding-3-large](examples/embedding-zhenzhen-text-embedding-3-large.json) · 批量
- [zhenzhen/text-embedding-3-small](examples/embedding-zhenzhen-text-embedding-3-small.json) · 批量
- [zhenzhen/text-embedding-ada-002](examples/embedding-zhenzhen-text-embedding-ada-002.json) · 批量
- [zhenzhen/voyage-4-lite](examples/embedding-zhenzhen-voyage-4-lite.json) · 单段

## v0.28.33（2026-12-22）

### Seedance 2.6 特价版示例

原版和 Flash 版各提供 3 份示例。原版新增「图片参考」，Flash 版的「混合参考」更名为「多模态参考」。旧工作流的文件名和连线不变。

| 模型 | 仅提示词 | 参考图片（非首帧） | 图片、视频和音频 |
| --- | --- | --- | --- |
| 原版特价版 | [文生视频](examples/seedance-2.6-lowprice-text.json) | [图片参考](examples/seedance-2.6-lowprice-image.json) | [多模态参考](examples/seedance-2.6-lowprice-reference.json) |
| Flash 特价版 | [文生视频](examples/seedance-2.6-flash-lowprice-text.json) | [图片参考](examples/seedance-2.6-flash-lowprice-image.json) | [多模态参考](examples/seedance-2.6-flash-lowprice-reference.json) |

## v0.28.32（2026-12-21）

### Muse Glimmer 1.5、Seedance 2.6 Flash 特价版与 Lyria 4

- **Seedance LLM**：在原节点选择 `zhenzhen/muse-glimmer-1.5`，可用[文本对话](examples/llm-zhenzhen-muse-glimmer-1.5-text.json)或[流式识图](examples/llm-zhenzhen-muse-glimmer-1.5-vision.json)。该模型的 `max_tokens` 上限为 943718。
- **Seedance 2.6 LowPrice**：普通节点和并发提交节点都可切换到 `seedance-2.6-flash-lowprice`，默认仍为原版。Flash 支持 4–30 秒、720p 或 1080p，最多 10 张图片、5 段视频、5 段音频。连接上一项后显示下一项，参考图不是首尾帧。示例：[文生视频](examples/seedance-2.6-flash-lowprice-text.json) · [图片参考](examples/seedance-2.6-flash-lowprice-image.json) · [多模态参考](examples/seedance-2.6-flash-lowprice-reference.json)。
- **Lyria 4 音乐生成**：独立节点 `zhenzhen/lyria-4` 支持[文本生成音乐](examples/zhenzhen-lyria-4-text.json)或[器乐参考](examples/zhenzhen-lyria-4-reference.json)。参考可接入一个本地 `AUDIO`，或填写一个公开 HTTPS 链接，二选一。请使用 3–300 秒、无歌声和说话声的 MP3/WAV（上传上限 10 MiB）。节点保存原始 48 kHz 立体声 MP3，`audio` 可接试听，`audio_path` 返回本地路径。

示例未填写密钥。导入后请填写 API 配置，含参考素材的示例可在加载节点中选择自己的文件。

## v0.28.31（2026-12-20）

### MOSS Portrait、Wonder 3.5、Seedance 2.6 LowPrice 和 GM Helium

- [MOSS Portrait 人像生成](examples/comfyui-moss-portrait.json)：输入 1–4000 个字符的提示词，默认比例 3:4，输出一张 PNG。
- [Wonder 3.5 图片放大](examples/comfyui-wonder-3.5.json)：连接一张无透明通道的 RGB 图，不用提示词。每边 64–8192 像素，最多 3200 万像素，长宽比不超过 10:1，上传的 PNG 不超过 20 MB。2k / 4k 对应输出长边 2048 / 4096 像素。
- Seedance 2.6 LowPrice 独立节点：[文生视频](examples/seedance-2.6-lowprice-text.json) / [图片参考](examples/seedance-2.6-lowprice-image.json) / [多模态参考](examples/seedance-2.6-lowprice-reference.json)。时长 4–30 秒，默认 5 秒、720p，可选 1080p。参考图不是首尾帧；连入素材后逐个显示下一路，最多 30 张图片、10 段视频、10 段音频。每段至少 2 秒，视频和音频分别累计不超过 30 秒。
- 在 Seedance LLM API 选择 `zhenzhen/gm-helium`：[文本对话](examples/llm-zhenzhen-gm-helium-text.json) / [流式识图](examples/llm-zhenzhen-gm-helium-vision.json)。最多输出 65,536 tokens，含推理。
- 三个新生成节点均有并发提交版。导入示例后，在 Seedance API Config 填入自己的密钥；带素材的示例请在加载节点中选择本地文件。

## v0.28.30（2026-12-19）

### Seedance 2.6、MAGI-2 按次版、StepAudio 3 和 Gemini Decision

- **Seedance 2.6**：单节点切换 Flash、标准版、Global 标准版的[文生视频](examples/seedance-2.6-flash-t2v.json)、[首尾帧](examples/seedance-2.6-standard-i2v.json)和[多模态](examples/seedance-2.6-standard-multi.json)。时长 4–30 秒，图生比例跟随首帧。多模态接上一路才显示下一路：Flash 最多 10 图 / 5 视频 / 5 音频，标准版和 Global 最多 30 / 10 / 10。
- [续写](examples/seedance-2.6-standard-multi-extend.json)和 [Global 编辑](examples/seedance-2.6-global-standard-multi-edit.json)需要参考视频，自动跟随原比例。只有 Global 支持自动时长、模型种子和返回尾帧（见 response）；其他版本的种子只控制本地缓存。Global 不面向中国大陆提供服务。
- **MAGI-2 按次版**：独立[纯文本](examples/magi-2-per-task-text.json)和[参考素材](examples/magi-2-per-task-reference.json)示例。固定 1080p，图片只作参考，不是首尾帧。最多 10 图 / 5 视频 / 3 音频；提示词可写 @Image1、@Video1、@Audio1。两个视频节点都有并发提交版。
- **StepAudio 3**：[TTS](examples/stepfun-stepaudio-3-tts.json) 支持 7 种音色，可将 AUDIO 直接接入 [ASR Max](examples/stepfun-stepaudio-3-asr-max.json) 转写。[Gemini Decision](examples/zhenzhen-gm-decision-latest.json) 输入 state 和 questions JSON，输出完整决策、首题选项和原始响应，不走聊天接口。
- [示例目录](examples/)中选择对应型号，填写自己的 API 密钥，并在加载节点选择本地素材。

## v0.28.29（2026-12-18）

### Suno V6.1 Wild、Muse 2 与视频字幕擦除

- **Suno**：原节点选择 `suno-generation` → `v6.1-wild` 生成音乐（[试听两首](examples/suno-v6.1-wild-generation.json)）。已有歌曲可直接[下载原文件](examples/suno-download-existing.json)：选 `suno-download`，填同账号已完成的源任务 `task_id`，`audio_index` 从 1 开始。也可[连接生成与下载](examples/suno-download-linked.json)。`formats` 可一次选择 MP3、M4A、WAV 的任意组合，全部原文件自动保存到输出目录；`result_paths` 按选择顺序列出路径，前两种格式还提供音频输出。旧 `suno-wav` 保留。
- **Muse Image 2**：[文生图](examples/zhenzhen-image-muse2-text.json) / [参考图编辑](examples/zhenzhen-image-muse2-edit.json)，支持 1K、2K、4MP。**Muse Video 2**：[文生视频](examples/zhenzhen-video-muse2-text.json) / [单首帧](examples/zhenzhen-video-muse2-frame.json) / [参考生视频](examples/zhenzhen-video-muse2-reference.json)，输出 4–30 秒 720p 有声视频。图像和视频均可依次接入最多 10 张参考图，编码为 PNG 后合计不超过 11 MiB。视频 `auto` 把第一张作为首帧，`reference` 不固定首帧。
- **Volc 视频字幕擦除**：[标准](examples/volc-subtitle-erase-standard.json) / [高精度](examples/volc-subtitle-erase-high-precision.json)。输入一个不超过 500 MB 的 MP4、MOV、M4V 或 WEBM。仅高精度可选擦除字幕或全部文字、文件大小或画质优先。上述三个新增节点均有并发提交版。

## v0.28.28（2026-12-16）

- 在 `Seedance LLM API` 的模型列表中新增 DeepSeek V4.1 Flash 1214，保留原有 46 个型号的顺序和默认值。
- 新增[文本对话](examples/llm-deepseek-v4.1-flash-1214.json)和[流式识图](examples/llm-deepseek-v4.1-flash-1214-vision-stream.json)工作流。修复追加模型后，旧示例生成器可能漏掉先前型号的问题。

## v0.28.27（2026-12-16）

- **[妙手视频镜头切分](examples/comfyui-miaoshou-segment-video.json)**：接入单条 MP4/MOV（最长 120 秒），将 `clips` 连接到「保存视频」，按原顺序逐段保存无声 MP4。可同时获取各段网址、本地路径与片段数。并发接收时，每路保留该任务的全部片段。
- **PixVerse V7**：[文生](examples/pixverse-v7-text.json)、[首帧](examples/pixverse-v7-frame.json)、[混合参考](examples/pixverse-v7-reference.json)。支持 3–60 秒、480p 至 2k；混合参考最多 30 图、5 视频、5 音频。
- **真真 Ideogram 4.6**：[文生](examples/zhenzhen-ideogram-4.6-text.json)、[图像编辑](examples/zhenzhen-ideogram-4.6-edit.json)。编辑最多六张参考图，支持 1k/2k/4k；与原 Ideogram 4.6 节点分开。
- **可灵 4.5 Preview**：[文生](examples/kling-v4.5-preview-t2v.json)、[首尾帧](examples/kling-v4.5-preview-i2v.json)、[480p 样片转高清](examples/kling-v4.5-preview-draft-to-video.json)。转高清要连接样片的 `task_id`，不是视频链接。首帧必填、尾帧可选；多图参考请切换为 reference。
- **Suno**：现有支持版本选择的操作新增 `v6.1`，默认仍为 `v6`。[V6.1 工作流](examples/suno-v6.1-generation.json)连接两路音频保存。LLM 增加 12 个型号；[Jev 1.14](examples/llm-typesafe-jev-1.14.json)走同步结构化决策接口，`prompt` 是待判断状态，`decision_questions` 填问题 JSON。

## v0.28.26（2026-12-11）

- 新增 Seedance 2.0 / 2.5 Discount 两个独立节点及对应并发提交节点，共 6 个模型，支持文生、首尾帧和多模态参考。
- 新增 [Nano Banana 3 低价分层](examples/zhenzhen-image-nb-3-layer-decomposition-lowprice.json)独立节点，从单张图拆分 3–6 张有序 PNG 图层。7 份示例均不含密钥。
- 2.0 多模态示例使用已实测成功的单张参考图；本次三类混合素材测试返回上游错误。2.5 三类混合素材实测通过。

## v0.28.25（2026-12-10）

- 新增 [LTX 视频去字幕与水印](examples/ltx-subtitle-watermark-remove.json)独立节点和视频并发提交节点，输入一段有权处理的 5–20 秒视频，无需提示词。
- 新增 FLUX 3.1 Video 独立节点和视频并发提交节点，支持[文生](examples/flux-3.1-video-text.json)、[首帧](examples/flux-3.1-video-frame.json)及[混合参考](examples/flux-3.1-video-reference.json)，总计最多 8 项参考素材，输出带音轨。

## v0.28.24（2026-12-10）

- 新增 Nano Banana 3 低价版独立节点和图片并发提交节点，支持 1K、2K、4K、8K、自动画幅及最多 14 张有序参考图。新增[文生图](examples/zhenzhen-image-nb-3-lowprice文生图.json)和[双图编辑](examples/zhenzhen-image-nb-3-lowprice图像编辑.json)工作流。普通 NB3 与图层拆分保持兼容。

## v0.28.23（2026-12-09）

- 新增 [MiniMax H3 极速换角](examples/minimax-h3-comfyui-charswap-fast-token.json)：一张单人参考图和一段单人 MP4 即可换角，无需提示词，支持视频并发提交。
- 新增 [Nano Banana 3 图层拆分](examples/zhenzhen-image-nb-3-layer-decomposition.json)：一张源图拆为 3–6 个 PNG 图层，保留透明通道及自下而上的图层顺序。原 Nano Banana 3 生成和编辑节点不变。

## v0.28.22（2026-12-09）

- Midjourney 普通节点与图片并发提交节点的 Imagine、Edits 新增 Niji 7 / Niji 6 直选，与 v8.2、v7、Niji 8 共用「模型版本」下拉。旧工作流版本和开关值保留；Describe、后续任务及图生视频保持原有请求方式。

## v0.28.21（2026-12-09）

- 新增独立 Nano Banana 3 节点 `zhenzhen-image-nb-3`，支持 1K / 2K / 4K、最多 14 张顺序参考图和并发提交。新增[文生图](examples/zhenzhen-image-nb-3文生图.json)与[双图编辑](examples/zhenzhen-image-nb-3图像编辑.json)工作流。

## v0.28.20（2026-12-09）

- 独立 Tripo H3.5 节点，支持[文生](examples/tripo-h-v3.5-text-to-3d.json)、[单图](examples/tripo-h-v3.5-image-to-3d.json)、[多视图](examples/tripo-h-v3.5-multiview-to-3d.json)并可预览和保存 GLB。多视图四个端口固定可见，需按正、左、后、右连续连接 2–4 张图。
- 支持快速贴图、去光照与分部件白模选项，面数限制随几何质量变化。原有 Tripo 15 合 1 节点及工作流保持不变。

## v0.28.19（2026-12-09）

- 新增独立 HappyWan 节点和并发提交节点，支持 Standard / Prime、国内 / 海外、文生 / 首尾帧 / 参考生，共 12 个模型。
- 参考模式最多 50 图、10 视频、10 音频。编辑跟随源视频时长与比例；延长仅 Prime，并只返回新增片段。Prime 可选自动时长。
- 示例包含 [国内文生](examples/happywan-standard-t2v.json)、[海外首尾帧](examples/happywan-global-prime-i2v.json)、[混合参考](examples/happywan-prime-r2v.json)、[编辑](examples/happywan-global-standard-r2v-edit.json)和[延长](examples/happywan-global-prime-r2v-extend.json)。

## v0.28.18（2026-12-07）

- [RelayVSR ×2](examples/comfyui-relayvsr-x2.json)：接入一条 MP4/MOV，输出宽高各两倍的 HEVC 10 位 MP4；`detail` 调节细节，不改变尺寸。示例保留视频编码；浏览器不支持预览时，可用本地播放器打开输出。
- [BEN3 透明抠图](examples/comfyui-ben3-background-removal.json)：无需提示词，支持单图；示例把图像与透明度合并后保存为 PNG。原 RMBG 3.0 工作流不变。

## v0.28.17（2026-12-06）

- Seedance LLM 新增 Qwen4 35B A3B、MiniMax M4，保留 Muse Spark Open。
- 新增 RMBG 3.0 透明抠图、FlashVSR+ 2K 视频放大及 Kandinsky 2K/4K 图片放大。[透明 PNG 工作流](examples/comfyui-rmbg3-background-removal.json)已连接原始透明度。
- Vivix W1.2 海外四档共用一个节点，支持文生、首尾帧和多模态参考；PixVerse V6 Max 国内／海外文生和单图共用一个节点。
- 独立节点：[FLUX 3.1 文生图](examples/flux-3.1-image.json)和[参考图编辑](examples/flux-3.1-image-edit.json)、[Recraft V2](examples/recraft-v2.json)、[MAI Transcribe 2.5](examples/mai-transcribe-2.5.json)（语言、时间戳、说话人选项）。Whisper 不变。

## v0.28.16（2026-12-03）

### Midjourney 模型版本

在 **Imagine（文生图 / 参考图生成）** 或 **Edits（图片编辑）** 中，用 **模型版本** 下拉直接切换 v8.2、v8.1、v7、Niji 8、Niji 7、Niji 6 等版本。普通节点和图片并发提交都支持。Describe 是图片反推提示词，没有 MJ 版本参数；Blend 不接收此参数，放大、变体等基于原任务，图生视频用独立的视频类型。

旧工作流中的版本值和 Niji 开关原样保留：旧开关打开、版本为 unset 时仍默认 Niji 8。手动从下拉选择一个明确版本时，会关闭未连线的旧 Niji 开关，避免切回 v7 时误用 Niji 7。若旧提示词带有版本标记，建议移除标记后再使用下拉切换。

- [文生图](examples/midjourney-niji8-imagine.json) · [指令编辑（1–4 张图）](examples/midjourney-niji8-edits.json) · [原生高清](examples/midjourney-niji8-hd.json) · [24 张草图](examples/midjourney-niji8-draft.json)
- Niji 8 不发送质量控件，拒绝角色／深度参考参数和提前停止。草图仅用于 Imagine，不能同时开启 HD；草图工作流保存拼图，所有结果地址和本地路径见节点的 JSON 输出。

## v0.28.15（2026-12-02）

### 混元 3D v3.6、Seed Audio 1.5、Anima Base 与 LLM

- `Hunyuan3D_v3_6` 支持文生、1–8 张多视图图生 GLB，提供几何/纹理模式、目标面数和视角设置。结果附附加资源链接；示例：[文生](examples/hunyuan3d-v3.6-text-to-3d.json)、[图生](examples/hunyuan3d-v3.6-image-to-3d.json)。
- Seed Audio 1.5 按输出分为[音频生成](examples/dola-seed-audio-1.5.json)、[音频分轨](examples/dola-seed-audio-1.5-separation.json)、[视频翻配](examples/dola-seed-audio-1.5-video-dubbing.json)、视频配音（只输出音频：[海外](examples/dola-seed-audio-1.5-video-voice-over.json)、[国内](examples/doubao-seed-audio-1.5-video-voice-over.json)）。分轨输出所有音轨及 `stems_json`，翻配同时输出视频与独立音轨。
- [Anima Base](examples/Anima-base-t2i.json)是独立文生图节点。现有 LLM 下拉框新增 [Muse Spark Open](examples/zhenzhen-muse-spark-open.json)、[MiniMax M3](examples/minimax-minimax-m3.json) 和 [MiniMax M3.1 Flash](examples/minimax-minimax-m3.1-flash.json)。

## v0.28.14（2026-11-29）

### Moss Image JC

在原 `Moss_Image` 节点的 `model` 下拉框选择 `moss-image-jc`，即可文生图，支持 1K、2K、4K，不接收参考图。[JC 工作流](examples/moss-image-jc.json)预设 3:4、1K。旧工作流继续默认使用 `moss-image`，原有比例、单图编辑连线和缓存种子不变。

## v0.28.13（2026-11-29）

新增 MiniMax H3 Turbo 1MP、Ref 768p 和武戏 1440p 三个独立节点，附五份工作流。

三个独立节点均支持 3–15 秒视频、最多 3 段参考音频和并发提交。本地参考按已接端口从小到大排列，通过 `<Picture n>` 和 `<Audio n>` 在提示词中引用；不接收参考视频。`seed` 只控制 ComfyUI 缓存。

- [Turbo 1MP](examples/minimax-h3-comfyui-turbo-1mp.json)：0–6 张图，672p / 736p / 768p；另附[纯文生视频](examples/minimax-h3-comfyui-turbo-1mp-text.json)示例。
- [Ref 768p](examples/minimax-h3-comfyui-ref-768p.json)：0–9 张图，480p / 672p / 736p / 768p；另附[图像 + 音频参考](examples/minimax-h3-comfyui-ref-768p-mixed.json)示例。
- [武戏 1440p](examples/minimax-h3-comfyui-wuxia-1440p.json)：1–9 张图，480p / 768p / 1088p / 1440p；可单独开启 `wuxia` 动作模式。

## v0.28.12（2026-11-28）

新增两个独立节点：Ideogram 4.6 文生图和图像编辑，均支持并发提交。

- [文生图](examples/ideogram-v4.6.json)：透明背景示例使用 `JoinImageWithAlpha` 将 `image` 和 `mask` 合成后保存 PNG。
- [图像编辑](examples/ideogram-v4.6-edit.json)：`image1` 接待编辑原图，其后最多接 4 张参考图；填写同尺寸的公开 `mask_url` 时，额外参考图最多 3 张。蒙版模式或高精度模式下保持原图比例。
- 两个节点的 `seed` 仅控制 ComfyUI 缓存，不会传给 API；`very_low` 不支持 `4k`。并发接收节点只返回 RGB，如需保留透明通道请使用普通节点和示例中的 Alpha 连线。

## v0.28.11（2026-11-28）

- 新增独立节点 `Seed_TTS_3_0`（`bytedance-seed/seed-tts-3-0`）：可搜索 502 个官方音色，也可填写音色短名或完整 ID；支持表达指令和 0.5–2 倍语速，输出 24 kHz 单声道 WAV 和 ComfyUI `AUDIO`。附[空密钥示例](examples/seed-tts-3-0.json)。

## v0.28.10（2026-11-27）

- 新增独立节点 `Anima_V1_T2I`（`Anima-v1-t2i`）：输入提示词和比例，单次输出一张图；不上传参考图，种子只用于 ComfyUI 缓存。支持并发提交，附 [空密钥工作流](examples/Anima-v1-t2i%E6%96%87%E7%94%9F%E5%9B%BE.json)。

## v0.28.9（2026-11-26）

- 新增 `Minimax_H3_ComfyUI_Digital_Human`，支持同一人物的 1–3 张图和 1 段驱动音频，可按秒或按帧设置时长。现有数字人 Token 节点也可连接 1–3 张参考图，保留原单图工作流和音频端口。
- `zhenzhen-image-gk-v15-edit` 可连接 1–5 张图，按输入槽位顺序提交；同节点的文生图模式不变。
- 三图和五图用法见 [普通数字人](examples/minimax-h3-comfyui-digital-human-3refs.json)、[数字人 Token](examples/minimax-h3-comfyui-digital-human-token-3refs.json) 和 [GK v1.5 Edit](examples/zhenzhen-image-gk-v15-edit-5refs.json)。Token 三图、GK 五图上限按模型更新通知接入，尚未实测线上满张数生成。

## v0.28.8（2026-11-25）

- 独立 `Magi_2_Video` 合并 `magi-2` 和 `magi-2-global`，支持 1080p 文生、首尾帧和混合参考视频，原生种子、音轨开关和并发提交。参考模式最多 10 张图片、5 段视频、5 段音频。
- `Seedance_LLM_API` 新增 `moonshotai/kimi-k3.1-pro` 和 `zhenzhen/gk-4.7`，保留原有文本、图片与流式用法。新增 8 份空密钥[示例工作流](examples)。

真实验证：MAGI-2 国内文生、海外图/视频/音频混合参考均完成生成、下载和解码（1920×1080，各 120 帧）；Kimi 文本和 GK 4.7 图片流式问答成功。首尾帧通过请求构建和 ComfyUI 队列校验，未另发生成任务。

- `Kling_V4_Long_Image`：电商详情页需要 1-3 张商品图，可选短、中、长；网页模式可选一张风格图和一张主体图。输出单张 PNG 长图，宽度 1024 或 2048，高度随内容变化。
- `Gemini_2_5_TTS`：Pro / Flash 两款合用一个节点，提供 30 个音色与表达指令，输出 WAV 和 ComfyUI 原生 AUDIO。
- 新增四个独立的 H3 固定 768p 节点：WF、JY、人物替换、数字人。WF/JY 需要 1-6 张图，可选 0-3 段音频，只有 JY 可加一段视频。人物替换需要 1-5 张图和一段 MP4，可按秒数或帧数设置；数字人需要一张图和一段驱动音频，时长须覆盖音频。
- `HeyGen_Avatar_6`：Avatar 6 与 Turbo 共用一个节点。可选择官方形象和音色朗读台词，也可连接音频或填写公网 HTTPS 音频链接驱动对口型，支持 1080p/2k。
- `Miora_3D`：不接图时为文生 3D；接图后按正、左、右、后、上、下、左前、右前顺序输入最多八张图。提供带纹理或白模、目标面数以及 PBR，返回原生 FILE_3D 和已下载文件清单。
- 现有 LLM 节点新增 `zhenzhen/gm-4-hydrogen`、`zhenzhen/gm-4-carbon`、`zhenzhen/gm-4-neon`、`zhenzhen/hy-4-flash`，沿用文本、图片和流式输入输出路径，旧默认值不变。新增 21 份[空密钥示例](examples)；重启 ComfyUI 后刷新页面。

真实验证截至 2026-11-21 16:32（北京时间）：14 个模型均可通过当前测试 Key 调用，10 个型号的 12 条路径完成生成与结果检查。Kling 电商长图为 1024×4663、网页长图为 1024×5376；两款 Gemini TTS 均解码为 24 kHz 单声道；四款 LLM 均返回有效回答；H3 WF/JY 均解码为 1376×768、124 帧、有音轨；Miora 单图白模与默认文生纹理均返回可预览 GLB。Miora 首次文生白模终态返回服务暂不可用。两款 HeyGen 已受理、仍在处理；H3 人物替换和数字人已受理、仍在排队。四项均未取得成片，未重复提交或取消上游任务。

851 项离线测试、14 项整合包专项与实际画布的 21 份示例验证通过。并发分支完成队列校验，多参考口共完成 31 路连续接线及缩放、重载测试；真实 Miora GLB 在原生 3D 预览中可拖拽旋转。

## v0.28.7（2026-11-19）

- 独立 `Kling_V4_Image`：支持文生图、最多 10 张参考图、2k/4k、普通模式 1-9 张或连贯组图 2-4 张。输出有序的 IMAGE 和 URL 列表，可直接连接 Save Image 保存每张图片。
- 独立 `MAI_Image_2_7`：合并标准版和 Flash，支持 1k/2k、画幅预设、自定义比例与像素尺寸、最多 5 张参考图。参考编辑时由服务端决定尺寸。附并发提交节点，不改变 MAI 2.6。
- 独立 `Qwen_Audio_3_1_TTS`：Flash 提供 69 个系统音色，Plus 提供 4 个音色；Next 支持描述生成及最多 3 段本地或公网参考音频，按顺序用 `@voice1` 至 `@voice3` 引用。不改变原 Qwen3 TTS 节点。
- `Seedance_LLM_API` 增加 `zhenzhen/g6.2-astra` 和 `zhenzhen/g6.2-sol`，默认模型和 API 渠道不变。
- 新增 13 份空密钥[示例工作流](examples)，覆盖 Kling 文生/参考/组图、两款 MAI 的文生/编辑、三款 Qwen 音频以及 GPT-6.2 的文本和图片流式示例。重启 ComfyUI 并刷新后可用。

八个新型号的九次真实测试全部通过：Kling 参考生成一张、组图生成两张 2048×2048 图片；MAI 标准文生、Flash 编辑各返回一张 1024×1024 图片；Qwen Flash/Plus 为 22.05 kHz 单声道，Next 带音频参考为 24 kHz 双声道；Astra 文本与 Sol 图片流式均返回有效回答。最大素材数量、4k 和其余输出格式仅做本地检查，未逐项真实调用。

## v0.28.6（2026-11-17）

- 现有 `Seedance_2_5_Video` 增加国内/海外 Flash 的 T2V、I2V、Multi 共六个模型，原 Standard 型号、默认值和工作流端口不变。Flash 支持 4-30 秒或自动时长、480p/720p；I2V 支持首帧及可选尾帧，比例为 adaptive。Multi 最多 10 图、5 视频、5 音频，单段音视频 2-30 秒，合计不超过 30 秒；支持参考、编辑和续写，Flash 不支持 draft。
- 增加四个独立 H3 ComfyUI 视频节点，均有对应并发提交节点，沿用 10 路接收、可靠下载、`skip_error` 和标准种子控制。接口使用 `/v1/video/generations`，不是 `/v1/videos`。
- `Seedance_LLM_API` 增加本渠道模型 `zhenzhen-fb-5.2`、`zhenzhen/g6.1-sol`，文档确认的聊天模型列表共 21 个，仍可刷新当前 Key 可用的模型。
- 增加独立 `Doubao_Seed_TTS_2_0`，不替换原有音色克隆/ICL 节点。点击 `Voice Library` 可搜索并按性别、语种、用途筛选 473 个公开音色，选择后写入真实 speaker ID；也可手填自定义音色。支持语音指令、语速、音量、音调和展开的高级参数，输出原生 AUDIO，并连接 Save Audio 保存。
- 保存 21 份空密钥示例：八份 Flash、九份 H3、两份 Fable、两份 TTS。文件名分别以 `seedance-2.5-…flash-`、`minimax-h3-comfyui-charswap/wuxi/max-10020/max-10021`、`zhenzhen-fb-5.2`、`doubao-seed-tts-2.0` 开头，均位于 [examples](examples)。重启 ComfyUI 后强制刷新浏览器加载前端更新。
- 823 项离线回归、62 项整合包 Python 专项、14 组前端回归和 31 个运行时脚本语法检查通过。实际画布覆盖 21 份新示例及 8 份旧 Standard 示例、16 个普通/并发素材配置的 180 路连续接线，以及音色搜索、筛选、保存重载和桌面/手机布局。原有 102 个其他节点类实现与 370 份示例的空密钥、连线审计通过。

| H3 独立节点 | 素材与参数 |
| --- | --- |
| `Minimax_H3_ComfyUI_CharSwap` | 1-9 张参考图与恰好一个 MP4；保留原视频音频。5-15 秒，或帧数 22-362、步长 17，二者互斥。480p/768p/1088p/auto；比例随分辨率变化。 |
| `Minimax_H3_ComfyUI_Wuxi` | 最多 9 图、3 音频、3 MP4；视频参考需有图。5-15 秒，480p 至 2160p 七档，六种比例。支持原生 seed；音频用自然语言描述。 |
| `Minimax_H3_ComfyUI_Max_10020` | 最多 6 图、3 音频，不接受视频。3-15 秒，480p/608p/672p/768p，横竖屏，支持 Picture/Audio 标签；seed 只控制缓存。 |
| `Minimax_H3_ComfyUI_Max_10021` | 最多 9 图、3 音频，不接受视频；音频需配图。时长、分辨率、比例及标签同 10020；seed 只控制缓存。 |

真实验证范围：国内 Flash 三种模式、海外 Flash 多参、Wuxi、10020、10021 已完成生成、下载及视频解码；Fable 返回非空回答，TTS 下载并解码为有效 24 kHz 音频。海外 Flash 文生/图生终态返回输出音频版权审核失败；CharSwap 提交返回 HTTP 503 且无任务 ID，未自动重发。不能将这三项标记为已跑通。高分辨率、满数量素材与全部音色仅做离线边界检查，未逐项调用 API。

## v0.28.5（2026-11-16）

- Tripo 多视图生成使用四个固定视图接口：选择多视图与 `input_mode=views` 后直接显示 `front / left / back / right`，不再只初始显示两个。原有 2-4 张参考图、任务 ID 复用、接口顺序和已有连线保持兼容；其他节点仍按原规则逐张展开。
- 五个多视图型号均通过实际画布四路鼠标接线、旧两图工作流重载、缩放、模式切换和四图提示提交数据检查；未调用生成 API。786 项离线回归、32 项整合包 Python 专项测试及 13 组前端回归通过。

## v0.28.4（2026-11-16）

- 修复共享素材接口恢复逻辑：旧工作流残留的隐藏坐标和占位符，不再导致连接第二张后第三个接口仍在画布外。保留“连接前一张后展开下一张”，不改模型上限、接口顺序、原有连线或请求参数；Seedream / Dola 5.5 也恢复逐张展开。
- Tripo 多视图保留逐张展开，标明 `image1=front`、`image2=left`、`image3=back`、`image4=right`；五份多视图示例补齐四张参考图，仍兼容原有 2-4 张连续参考图或上游多视图任务 ID 工作流。
- 新增独立 `Seedance LLM API 文本/图像对话` 节点，注册名为 `Seedance_LLM_API`，只请求 `https://api.seedance.nz`，复用本包的 API Config，不依赖其他节点包或额外 SDK。
- 模型刷新从本渠道 `/v1/models` 获取目录，并与文档确认的 19 个聊天模型取交集，不会把同样标记为 `openai` 的图片、视频或 3D 型号加入选择器。2026-11-16 测试 Key 实际返回 18 个可用聊天模型；本地文档列表与账户可用目录可能不同，请使用刷新按钮确认。
- 支持系统提示词、外接文本、最多四路本地图片、对话历史连线、非流式与流式接收、可选温度、输出长度及超时控制。`glm-5.3` 按文档仅允许文本；其他模型的视觉能力以接口实际支持为准。未复制文档未确认的视频输入。
- 新增四份空密钥示例，均使用 ComfyUI 原生文本预览。两次最小真实请求已验证文本、图片理解、流式解析和历史传递；其余模型未逐个调用，也未重新创建 Tripo 任务。
- 786 项离线回归、57 项整合包 Python 专项测试、13 组前端回归和 29 个前端脚本语法检查通过。22 个素材节点系列、122 个普通/并发型号配置通过实际画布逐张展开至上限、旧隐藏数据恢复、缩放和保存重载；NB 与 Tripo 另通过鼠标拖线连接前三张。五份四视图示例和四份 LLM 示例已验证排队、预览、Fixed 缓存及错误跳过；此次素材接口修复未创建 API 生成任务。

### Seedance LLM API

DeepSeek V4.1 Flash 1214：在原节点的 `model` 中选择 `deepseek/deepseek-v4.1-flash-1214`。示例：[文本对话](examples/llm-deepseek-v4.1-flash-1214.json) · [流式识图](examples/llm-deepseek-v4.1-flash-1214-vision-stream.json)。识图时可在「加载图像」中选择自己的图片。

1. 添加 `Seedance API Config`，填写平价小屋的 API Key，连接新 LLM 节点的 `api_config`。
2. 点击 `Refresh LLM Models` 按当前 Key 刷新聊天模型；该按钮不参与工作流参数序列化。刷新失败不切换渠道，也不擅自更换已选型号。
3. 输入 `prompt`，或连接外部文本节点。支持视觉的型号可连接 `image1` 至 `image4`；每路一张图，最终限制仍由所选型号决定。
4. `text` 为最终回答，`reasoning` 为接口明确返回的推理文本，`history_json` 可接到下一个 LLM 节点的 `history`，`response` 保留结果字段。非空系统提示词会替换历史中的旧系统提示词，留空则保留原历史。
5. 默认不发送温度；需要时切换 `temperature_mode=custom`。`max_tokens` 包含模型推理消耗，较小的预算可能不足以得到最终回答。`stream` 流式接收完成后统一输出，不会重复发送中断的请求。

`seed` 只控制 ComfyUI 缓存，不发给 LLM；输入不变且 Fixed 时复用结果。`skip_error=true` 时输出空回答、保留输入历史，并在 `response` 返回错误。示例见 `examples/SeedanceLLM*.json`。新增节点需重启 ComfyUI 并刷新浏览器。

## v0.28.3（2026-11-13）

- Seedream / Dola 5.5 图像编辑改为直接显示全部 `image1` 至 `image10` 参考图接口，不再依赖逐路展开；普通节点和并发提交节点同步生效。文生模式仍隐藏未连接的图片接口，已连接接口保留供校验。
- 不改变 API 素材上限、节点注册、端口顺序或既有连线。十路连线、模型切换、缩放、保存重载和工作流提交内容均通过实际 ComfyUI 画布检查，无需重新创建工作流；前端更新后需强制刷新页面。

## v0.28.2（2026-11-11）

- 新增三个独立节点：`MiniMax H3 ComfyUI Max 视频生成`、`MiniMax H3 Image 文生图/图像编辑`、`Qwen Image 2.1 Turbo 文生图/图像编辑`，以及各自的通用并发提交节点。
- ComfyUI Max 使用 `/v1/video/generations` 提交及查询，不套用 MiniMax V2 或 `/v1/videos` 协议；支持 3-15 秒、七档分辨率、9 图和 3 音频参考。全部本地素材编码与大小检查完成后才开始上传。
- MiniMax Image 支持 16 图、1k/2k/4k 与 JPEG/PNG/WebP；Qwen Turbo 支持 4 图、1k/2k，连接参考图后才提供 720p；提示词上限按 8192 个 UTF-8 字节检查。两个图片模型的原生种子接受 0，-1 省略；视频种子仅控制 ComfyUI 缓存。
- 保存 8 份空密钥示例，包含文生图、图像编辑及视频文本/图片/音频/混合参考，均连接原生保存节点。保留旧节点和工作流布局、Fixed 缓存、`skip_error` 与并发失败隔离。
- 三个模型的 6 条真实路径均已成功：两个图片模型各自的文生图与双图编辑，以及 3 秒、480p 的文本视频和图片加音频参考视频。两条视频实际均为 864×480、73 帧；Qwen 720p 编辑实际输出为 736×736。首次文本视频提交 HTTP 502、未返回任务 ID，保留结果不明确记录，用户明确授权后手动重发一次并成功；节点不会自动重放此类提交。
- 760 项离线回归、16 项整合包 Python 专项测试、11 组前端回归、28 个前端脚本语法检查和 345 份工作流连线/空密钥审计通过。8 份示例通过真实画布缩放、重载、后端排队及原生保存；文本节点连线、Fixed 缓存和并发失败隔离已验证。最大素材数量与高分辨率边界通过离线测试，未逐档创建真实任务。

### MiniMax H3 / Qwen Turbo 参数

| 节点 | 提交与轮询 | 参数与参考素材 |
| --- | --- | --- |
| `Minimax_H3_ComfyUI_Max` | `/v1/video/generations` | `seconds` 为 3-15 的整数字符串，默认 5；`metadata.resolution` 为 480p/608p/768p/896p/1088p/1280p/1440p；`metadata.ratio` 为 16:9/9:16；最多 9 张参考图，每张编码 PNG 不超过 10 MiB、合计不超过 50 MiB；最多 3 段音频，编码 WAV 合计不超过 10 MiB，写入 `metadata.audio_urls`。 |
| `Minimax_H3_Image` | `/v1/image/generations` | 无图为文生图，最多 16 张有序参考图；`metadata.resolution` 为 1k/2k/4k，默认 2k；`metadata.output_format` 为 jpeg/png/webp，默认 jpeg；支持十种预设比例。 |
| `Qwen_Image_2_1_Turbo` | `/v1/image/generations` | 无图为文生图，最多 4 张有序参考图；文生图为 1k/2k，图像编辑另支持 720p；不发送未声明的 `output_format`；支持八种预设比例。 |

查询路径为对应提交路径加 `/{task_id}`；等待 `data.status=SUCCESS` 后，使用共享可靠下载器读取 `data.result_url`。图片原生 `metadata.seed` 范围为 0-2147483647，默认 -1 不发送。参考端口逐路展开，但不删除端口或更改连线索引。示例文件以 `minimax-h3-comfyui-max`、`minimax-h3-image`、`qwen-image-2.1-turbo` 开头。

## v0.28.1（2026-11-11）

- 原 Seedance 2.5 节点追加默认关闭的 `draft` 开关；独立 `Seedance 2.5 样片转高清成片` 节点包含国内/海外两个 draft-to-video 型号，通过样片 `task_id` 连线，不上传普通低清视频，也不重新发送提示词或素材。
- 新增独立 `Seedream / Dola 5.5 图像生成与编辑`，包含四个国内/海外文生图与图生图型号，支持透明 PNG、自定义像素和 1-10 张参考图。
- 新增独立 `Seedream / Dola 5.5 图像分层`，包含两个型号，完整输出有序图片/蒙版列表，保留每层实际尺寸、原始文件和可选图层元数据；最大图片数包含底图，可设置 2-100。
- 保存 11 份空密钥示例。六个 5.5 型号及国内/海外草稿转成片均有真实成功记录；透明背景和两张分层结果均通过 ComfyUI 原生保存检查。特定旧样片的失败记录与后续成功复核分别列于下方，不将接口受理等同于生成成功。
- 744 项离线回归、52 项整合包 Python 专项测试、10 组前端回归、27 个前端脚本语法检查及 337 份工作流审计通过。新增示例及六份旧 Seedance 2.5 示例通过真实画布和后端排队校验；Fixed 缓存与并发失败隔离也经过原生执行验证。

- 新增 Tripo 六组独立节点，按生成、重新贴图、重拓扑、网格处理、格式转换和 Splat 分组，覆盖 25 个模型；参数和素材端口按型号、模式显示。
- 新增 29 份空密钥示例，包含全部型号，以及单图/四视图贴图、GLB 智能分割、生成到分割再补全的自动连线。
- 三条代表性真实路径已完成提交、轮询、下载和 GLB 网格检查：P1 文生 3D、分割 v1、指定部件 quick_cap 补全；未逐一创建其余型号任务。
- 29 份 Tripo 示例通过实际画布与后端排队校验；三个实测 GLB 的原生预览、保存、旋转及窄屏检查通过。既有节点注册、端口和工作流参数顺序保持兼容。

## v0.28.0（2026-11-08）

- G 2.6 LowPrice 按新版文档支持 1k/2k/4k、最多 16 张有序参考图、质量档位和可选 Flare/Sunburst 版本。GIF 改用显式格式与自动画幅，仅接受文本；原始动画保存与独立保存节点保持兼容。
- 现有 `Kling 4 Omni` 追加 `zhenzhen-video-kling-v4-flash` 选项，默认仍是原 Omni；按模型分别处理接口、时长、画幅和素材限制，不改主体/音色节点。
- 新增独立 `Zhenzhen Video G Omni 1.2 Flash Lowprice` 及并发提交版本，并新增 10 份无凭据示例，覆盖两个视频模型的文本、多图、本地视频、URL 视频及 LowPrice 2k/4k 图片。
- 9 条真实节点路径完成提交、轮询、下载和解码：LowPrice 2k/4k/GIF，以及两个 Flash 视频模型各自的文生、单图参考、本地视频参考。692 项离线回归、297 份工作流审计和真实画布兼容检查通过。

## v0.27.1（2026-11-07）

- 按最新文档，将 G 2.6 LowPrice 的有序参考图上限从 2 张更新为 10 张；同步普通节点、并发提交节点的校验、上传和动态插槽显示，原工作流端口及 GIF 保存功能保持不变。
- 完整离线回归 680 项通过，普通与并发节点的真实画布检查通过；覆盖 10/11 张边界、上传顺序、型号切换、缩放、重载和旧示例兼容。本次没有重复发起生成任务。

## v0.27.0（2026-11-06）

- 新增独立 `保存 GIF / Save GIF` 节点：可直接复制本地原始 GIF，或把 IMAGE 帧编码为 GIF；支持帧率、循环次数、可选逐帧时长、独立文件名前缀和动画预览，不调用生成 API。
- 三个 G 2.6 GIF 示例已连接独立保存节点，原样保留源文件字节、帧时长和循环信息；并发示例新增三路帧编码保存，另增一份不需要密钥的本地图像帧示例。原生成节点的自动保存保持不变。
- 原文件另存和逐帧编码均通过真实 ComfyUI 执行、动画播放、下载和窄屏检查；另修复 Windows 并发创建输出目录时路径命名空间不一致的问题，目录边界检查保持生效。
- 完整回归 676 项、287 份工作流审计、25 个前端脚本语法检查通过；保存功能完全在本地验证，没有重复发起生成任务。

## v0.26.1（2026-11-06）

- 按恢复后的文档，在现有 `Meshy_6_Global` 节点补回 `meshy-6-global-text-to-3d`，图生仍为默认型号。文生支持 1-600 字符提示词、realistic/sculpture 风格和可选提示词扩写；图生不发送这些字段，文生不发送图片或 `should_texture`。
- 新控件追加在原有种子控件之后，保留旧图生工作流的控件顺序、插槽、Fixed 缓存及原生 3D 输出；新增一份空密钥文生预览/保存工作流。
- 2026-11-06，文生型号完成真实提交、轮询、下载与 GLB 网格检查：约 168 秒，2,210,916 字节，包含非空网格。原有图生路径不重复生成。
- 完整回归 653 项、286 份工作流审计和 25 个前端脚本检查通过；六份 3D 示例、旧版图生工作流兼容，以及实际模型的原生预览/保存均已验证。

## v0.26.0（2026-11-05）

- 新增独立 `Zhenzhen Image G 2.6 图像 / GIF`、`Z-image 文生图`、`Krea V3 图像生成/编辑` 节点，旧 2.5 节点不变。三个 G 2.6 型号均支持 GIF 模式、原始动图自动保存、全部帧输出与动画预览；新增 13 份空密钥示例，包含三模型 GIF 并发。
- 2026-11-05，六个图像型号的 9 条真实路径通过：三个 G 2.6 GIF、三个双图静态编辑、Krea 文生图/编辑及 Z-image。GIF 检查包含实际格式、帧数、帧间差异和原始时长，不将单张静态图当成动画。
- 本批完整验证通过 649 项离线测试、285 份工作流审计和 25 个前端脚本语法检查；13 份新示例和 3 类并发提交节点通过真实画布检查，普通/并发 GIF 动画播放及原文件下载均已验证。
- 新增三个独立 3D 节点：Hitem3D v2、Hitem3D Portrait v2.1、Meshy 6 Global，沿用现有 3D 提交、轮询及可靠下载流程，不修改旧混元节点。
- 两个 Hitem3D 节点各包含单图和多图型号；多图需要 2-4 张，顺序为正、后、左、右，与混元多视图顺序不同。
- 新节点输出原生 `FILE_3D`、模型 URL、本地路径、任务 ID 和响应，可连接 ComfyUI 的预览/保存节点；保留 `skip_error` 和标准缓存种子。
- 首发时新增 5 份空密钥工作流。当时 Meshy 文生型号暂时下架，因此该版本先开放图生入口；后续恢复见上方更新记录。
- 2026-11-05，5 个可用型号均完成真实上传、提交、轮询、下载和非空 GLB 网格检查。627 项离线测试、272 份工作流审计及 23 个前端脚本语法检查通过；原生预览、保存、旋转和窄屏显示检查也通过。

## v0.25.0（2026-11-01）

- 新增独立 HY Image 3.5 Preview、Muse Image、Muse Video 节点，以及四模型 FLUX 3 Image / Klein 节点；旧 FLUX 节点及原工作流不改名、不改端口。
- HY 支持文生图、最多 5 张参考图、1K/2K/4K、常用画幅与自定义像素尺寸、负面提示词及原生种子。
- Muse 图像与视频各支持最多 9 张参考图，上传前检查合计不超过 11 MiB；视频固定约 10 秒、720p、带音频，不伪造首尾帧或静音控制。
- 四个 FLUX 新型号区分文生图/编辑与标准版/Klein 参数；新型号不提交旧接口的 `n`，Klein 使用原生种子、可选步数及 JPEG/PNG。
- 新节点保留 `skip_error`、标准 Fixed/Randomize 控制、可靠下载和 30 路图片/10 路视频并发；新增 11 份空密钥工作流，见下方说明。
- Motion Video 已按最新文档重新核对，请求协议和原有端口未变；标准版重新完成 15 秒、720p 生成、下载与全片解码，不把服务端底层模型名称作为客户端参数。
- 2026-11-01，7 个新型号及 Motion 标准版共 11 条实际调用路径均通过。完整离线回归 607 项、267 份工作流审计、22 个前端脚本语法检查通过；11 份新示例、4 份旧 Motion 示例及 4 类新并发节点通过真实画布检查。

## v0.24.0（2026-10-27）

- 新增 5 个独立 Kling 4 节点：文生视频、首尾帧图生视频、Omni 全能参考、主体创建和音色创建；原 Kling 节点与旧工作流保持不变。
- 三个视频模型支持 3-30 秒、720p/1080p、文档规定的画幅和可选水印；Omni 支持图片、视频、图片/视频主体 ID 与音色 ID，并校验交叉数量限制。
- 主体、音色 ID 可通过 STRING 端口连到 Omni；全部新节点保留 `skip_error`、缓存种子与可靠下载，三个视频节点可连接现有 10 路并发接收节点。
- 5 个模型均已完成真实调用。Omni 的图片、视频、主体 ID、音色 ID 同时传入测试及视频主体创建也已通过；三个视频下载后完成 H.264/AAC 全片解码，音色试听 WAV 也已下载解码。
- 新增 11 份空密钥示例，包含主体/音色与 Omni 连线流程；视频 ID 创建音色入口需自备有效的上游视频 ID，本轮实测的是本地音频入口。
- 完整离线回归通过568项测试，256份工作流通过JSON与敏感信息审计，21个前端脚本通过语法检查；普通与并发节点的真实画布检查及整合包Python加载也通过。

## v0.23.0（2026-10-25）

Motion Video 是素材输入的例外：只使用持久公网图片 URL，不会把本地素材上传为临时链接。

- 新增独立 `Zhenzhen_Motion_Video` 动效视频节点，切换 `zhenzhen/motion-video` 与 `zhenzhen/motion-video-pro`，支持生成和已完成任务修订，不改变已有视频节点。
- 支持 15/30/45/60 秒、三种比例、720p/1080p、10 个模板及文字素材；参考素材只接受最多 4 个持久公网图片 URL，不使用临时上传链接。
- 提供标准视频输出、可选封面/预览/HTML/字幕 URL、分镜与降级场景信息；沿用固定种子缓存、`skip_error`、可靠下载及 10 路视频并发。
- 四份空密钥示例覆盖 Standard/Pro 生成与连线修订，见下方 Motion Video 说明。
- 两个模型均完成 15 秒、720p 真实生成与修订、下载及全片解码；Pro 修订确认 4 个持久图片 URL 已完整到达 API，但参考图实际渲染仍有差异，见下方说明。548 项离线测试、245 份工作流审计、20 个前端脚本和真实画布检查通过。生成场景本身仍可能被上游布局校验拒绝，节点会明确报错而不会把预览当成成功成片。

## v0.22.0（2026-10-23）

- 新增独立 `Moss Image 图像生成/编辑` 节点，支持 `moss-image` 文生图、单张本地参考图编辑与 8 种预设画幅（默认 9:16），不发送分辨率、批量或 API 种子参数。保留标准缓存种子、`skip_error`、可靠下载与 30 路图片并发；新增两份无凭据工作流。
- Moss 文生图和本地单图编辑均已完成真实提交、轮询、下载和解码，返回两张 1456×1456 图片；两次下载均通过已有腾讯 COS 官方域名回退恢复 TLS 连接。完整回归通过 531 项测试，241 份工作流和 19 个前端脚本通过检查；普通/并发节点的真实画布缩放与保存重载通过验证。
- 新增独立 `Zhenzhen Image NB Pro / 2.1 Lowprice 生成/编辑` 节点，支持两个 Lowprice 模型的文生图、单图编辑、最多 14 张有序参考图、1k/2k/4k 和模型对应的画幅，原 NB 节点不变。
- 新增独立 `Doubao 音色克隆 / Seed ICL 2.0 语音合成` 节点，支持本地或网址语音样本训练、试听下载、音色 ID 输出及连接后续合成；参数按模式显示，高级选项可展开。
- 两个节点保留标准缓存种子和 `skip_error`；NB Lowprice 支持现有 30 路图片并发。新增九份无凭据工作流，包含图片模型的文生图/编辑/多图合成和音色训练/合成/完整串联。
- 两个 NB 模型均通过 1k 文生图、单图和满 14 图真实验证，六条路径返回已下载解码的 1024×1024 图片；Doubao 使用匹配的英语语言参数完成训练及串联合成，试听 WAV 与合成 MP3 均成功下载解码为 24 kHz 音频。519 项离线测试、239 份工作流及 19 个前端脚本通过检查，真实画布验证包含模型切换、缩放与保存重载。

## v0.21.0（2026-10-11）

- 新增独立 `MAI Image 2.6 / Flash 生成/编辑` 节点，合并 `mai-image-2-6` 与 `mai-image-2-6-flash`，支持文生图、单图编辑及最多 5 张参考图合成，每次返回一张 PNG。
- 文生图支持 1k/2k、常用比例、自定义比例、精确宽高、自动画幅及联网检索；参考图模式自动隐藏并省略不生效的尺寸参数。保留种子缓存、`skip_error` 和 30 路图片并发。
- 保存六份无凭据示例，覆盖两个模型的文生图、单图编辑和双图合成。六条真实节点路径均完成上传（参考模式）、提交、轮询、下载与解码，返回 1024×1024 图片。
- 完整离线回归通过 497 项测试，230 份工作流和 18 个前端脚本通过检查；真实 ComfyUI 画布验证覆盖普通/并发节点的尺寸切换、参考连线、缩放及保存重载。

## v0.20.0（2026-10-11）

- 新增独立 `Topaz 视频高清修复` 节点，使用模型 `Topaz-Upscale-LowPirce`，支持单条本地 MP4 自动上传或公网直链。
- 分辨率支持 `720p / 1080p / 2K / 4K`，修复模型支持 `Ultra / Max / High / Medium / Low`，默认 `1080p / Max`；不需要提示词或输出时长。
- 沿用可靠视频下载、`skip_error`、标准缓存种子和 10 路视频并发提交；新增本地素材、网址素材两份无凭据示例。
- 真实节点验证使用 1 秒本地 MP4、`720p / Low`，完成上传、提交、轮询、下载与完整解码，返回 1112×832、24 帧 H.264 视频。完整离线回归通过 484 项测试；224 份工作流及 17 个前端脚本通过检查。

## v0.19.0（2026-10-10）

- 新增独立 `Zhenzhen Image Nano Banana 2.1 生成/编辑` 节点，支持 5–5000 字符提示词、1k/2k/4k、常用画幅及 `auto`、最多 14 张参考图；每次生成一张，不发送输出格式参数。
- 新增独立 `FLUX 3 Image 图像生成/编辑` 节点，支持文生图、最多 10 张参考图编辑、五档分辨率和 15 种固定比例及 `auto`。
- 新增独立 `Vidu Q4 Preview 图生/参考视频（4 合 1）` 节点，包含国内/海外 I2V 与 R2V，支持 3–16 秒、540p 至 4k；参考模式支持最多 15 张图片和 3 段 MP3 音频，本地音频自动转换上传。
- 三个节点均支持标准缓存种子、`skip_error`、可靠下载以及原有图片/视频并发提交。修复当前 ComfyUI 临时计算布局时可能丢失隐藏素材插槽的问题，保留全部插槽与连线。
- 新增八份无凭据工作流；NB 2.1 和 FLUX 的文生图/图像编辑及 Vidu 四条模型路径均完成真实提交、轮询、下载和媒体解码检查。NB 2.1 两条路径均返回 1024×1024 图片，视频按 3 秒、540p 请求验证。
- 完整离线回归通过 470 项测试；222 份示例工作流和 17 个前端脚本通过检查。

## v0.18.0（2026-10-02）

- 原 `Seedream / Dola Seedream` 图像节点新增国内与海外 V5 Flash 文生图/图生图模型，保留 Pro 为默认选项；Flash 支持 5–5000 字符提示词、`1k` / `1.5k` / `2k` 或自定义宽高，以及最多 10 张、单张不超过 30 MB 的参考图。
- 原图层拆分节点新增国内 `seedream-v5-flash-layer-decomposition` 与海外 `dola-seedream-5.0-flash-layer-decomposition`，继续按顺序输出完整 IMAGE/MASK 列表。
- 新增六份无凭据工作流，覆盖国内/海外 Flash 的文生图、单图编辑和图层拆分。
- 六条模型路径均完成真实节点验证；完整离线回归通过 448 项测试，214 份示例工作流和 16 个前端脚本通过检查。

## v0.17.0（2026-09-21）

- 新增独立的 `Qwen_Image_Global_2_1` 节点：文生图或最多 10 张参考图编辑；支持 1k/2k/4k、8 种画幅和可选原生 seed，不向接口发送旧版 `megapixels` 或多图数量字段。
- 新增独立的 `Animate_Motion_Transfer` 节点：一张角色图片与一条动作视频，支持本地素材或公网 URL，提供分辨率、帧数、动作/镜头等文档参数；无需提示词，seed 仅用于 ComfyUI 缓存。
- 两个节点均接入原有 `skip_error`、可靠媒体下载与通用图片/视频并发包装；示例见 `examples/qwen-image-global-2.1*.json` 和 `examples/animate-motion-transfer*.json`。

## v0.16.0（2026-09-12）

- `Suno 音乐生成与处理（34 合 1）` 新增 `suno-create-model`、`suno-upload-cover` 与 `suno-upload-extend`。
- 创建模型支持 6 到 24 段本地音频或公网直链，并单独输出后续操作可连接的 `model_id`。
- V6 上传翻唱与上传续写支持 `v6`、`v6-wild`、`v6-mini`，按当前模式动态显示有效字段；三个示例工作流均不包含 API Key 或运行结果。
- 三条新增路径均已完成真实节点验证；完整离线回归通过 433 项测试，204 份示例工作流通过 JSON 与敏感信息检查。

## v0.15.0（2026-09-09）

- 新增独立的 `Zhenzhen Image G v2.5 LowPrice 生成/编辑` 节点，支持文生图、最多 15 张参考图编辑、1K/2K/4K 和文档规定的固定画幅。
- 新增 `Zhenzhen Image G v2.5 Official 生成/编辑（2 合 1）` 节点，包含 Flare 与 Sunburst，支持最多 16 张参考图、单次 1 到 4 张图片、质量、格式、背景和精确像素尺寸。
- 两个节点均支持可靠图片下载、`skip_error`、标准 ComfyUI 缓存种子和 30 路图片并发提交，并提供三个模型各自的文生图与图像编辑示例。
- 三个模型均完成真实节点路径验证：LowPrice 与 Flare 完成文生图，Sunburst 完成单参考图上传与编辑，结果全部成功下载为有效 ComfyUI IMAGE。完整离线回归通过 425 项测试，201 份示例工作流通过 JSON 与敏感信息检查。

## v0.14.0（2026-09-09）

- 新增独立的 `VOSR2 4K 图片超分` 与 `VOSR2 2K 视频超分` 节点，严格使用 `vosr2-image-upscale` 和 `vosr2-video-upscale` 的独立接口契约。
- 支持本地图片、本地视频及公开视频 URL，沿用可靠媒体下载、`skip_error`、标准随机种子缓存，并分别提供 30 路图片与 10 路视频并发提交版本。
- 新增两份不含凭据和运行结果的示例工作流。图片与视频节点均已完成真实上传、提交、轮询、下载和媒体有效性校验。
- 完整离线回归通过 413 项测试，195 份示例工作流全部通过 JSON 与敏感信息检查。

## v0.13.0（2026-09-06）

- 新增独立的 `MiniMax-H3 V2 多模态视频生成` 节点，严格使用模型 `MiniMax-H3` 和 V2 提交、查询及结果协议，不改变已有 MiniMax H3 OW 节点和工作流。
- 支持文生视频、首尾帧、多模态参考和驱动音频模式；可接入最多 9 张参考图、3 段参考视频、3 段参考音频，并提供 10 路视频并发提交版本。
- 新节点支持 480P/768P、标准随机种子缓存、`skip_error`、动态素材控件和可靠媒体下载，新增四份不含凭据的示例工作流。
- 完成 4 秒、480P 文生视频真实上传、提交、轮询、下载和 MP4 校验；完整离线回归通过 402 项测试。

## v0.12.0（2026-09-04）

- Hailuo H3 Max 节点升级为 4 合 1，新增 `hailuo-h3-max-turbo-t2v` 与 `hailuo-h3-max-turbo-i2v`，原节点注册名和已有工作流保持兼容。
- 按模型严格分流分辨率：原 H3 Max 使用 `480P/768P`，Max Turbo 使用 `480p/768p`；切换模型时前端自动匹配合法值。
- 新增两份无凭据 Turbo 示例工作流，分别覆盖文生视频和首帧/可选尾帧图生视频。
- 两个 Turbo 模型均完成 5 秒、480p 的真实上传、提交、轮询、下载与 MP4 校验；完整离线回归通过 391 项测试。

## v0.11.0（2026-09-01）

- 新增独立的 `Hailuo H3 Max 视频生成（2 合 1）` 节点，支持 `hailuo-h3-max-t2v` 与 `hailuo-h3-max-i2v`，不改变原 Hailuo H3 节点及既有工作流。
- 严格区分模型参数：T2V 使用固定比例，I2V 支持首帧与可选尾帧且不发送比例；两者支持 5 到 15 秒及 480P/768P。
- 新节点支持标准随机种子缓存、`skip_error`、动态素材控件和可选 10 路视频并发提交，并新增两份无凭据示例工作流。
- 两个模型均完成 5 秒、480P 的真实上传、提交、轮询、下载与 MP4 校验；完整离线回归通过 390 项测试。

## v0.10.0（2026-08-30）

- 新增独立的 `Zhenzhen Video G Omni 1.1 Flash Lowprice（4 模式）` 节点，使用精确模型 ID，并保持原 Omni Flash Lowprice 节点与已有工作流不变。
- 支持文生视频、首帧生视频、1/3 图参考生视频和参考视频生成；提供 4/6/8/10 秒、720p/1080p/4k、16:9/9:16、动态素材输入、`skip_error`、标准随机种子及 10 路视频并发提交。
- 新增四份不含凭据和运行结果的示例工作流，覆盖全部四种生成模式。
- 完成 4 秒、720p 文生视频真实节点全链路验证；完整离线回归通过 382 项测试，185 份示例工作流通过 JSON 与敏感信息审计，15 个前端脚本通过语法检查。

## v0.9.0（2026-08-25）

- Wan 3.0 节点由 4 合 1 扩展为 8 合 1，新增国内/海外 Prime I2V 与 R2V 四个模型，并保持已有工作流兼容。
- 按模型严格区分思考参数：仅标准海外模型发送 `enable_thinking`，Prime 海外模型不会发送该参数。
- 新增 4 份 Prime 示例工作流，并增强腾讯 COS 生成结果下载兼容性；图片、视频、音频和通用文件共享可靠下载恢复链路。
- 四个 Prime 模型均完成 2 秒、480P 的真实节点全链路验证；完整离线回归通过 381 项测试，181 份示例工作流通过 JSON 与敏感信息审计，15 个前端脚本通过语法检查。

## v0.8.1（2026-08-25）

- 新增完整英文说明文档 `README_EN.md`，覆盖安装、配置、节点目录、并发工作流、示例、环境变量和常见问题。
- 中英文 README 顶部可互相切换；GitHub 与 Comfy Registry 继续默认显示中文 `README.md`。
- 完整离线回归通过 376 项测试，177 份示例工作流通过 JSON 与敏感信息审计，15 个前端脚本通过语法检查。

## v0.8.0（2026-08-24）

- 新增 `Wan 3.0 图生/参考生视频（4 合 1）` 节点，覆盖国内/海外 I2V 与 R2V；I2V 支持首尾帧，R2V 支持最多 10 图、5 视频、5 音频及可选文件或网页参考。
- 节点按模型动态显示有效素材与参数，支持原生随机种子、`skip_error` 和视频 10 路并发提交；无效参数会在上传素材前拦截。
- 新增 4 份逐模型安全示例工作流。四个模型均以 2 秒、480P 完成真实上传、提交、轮询、下载和 H.264 MP4 验证，两条 R2V 路径均同时使用了本地图片、视频和音频。
- 完整离线回归通过 373 项测试，177 份示例工作流通过 JSON 与敏感信息审计，15 个前端脚本通过语法检查。

## v0.7.1（2026-08-22）

- 根据真实接口行为，将混元 3D v3.1 图生 3D 的提示词改为必填，并保留 1 到 8 张有序多视图输入。
- 视频提交日志会递归隐藏素材 URL 与运行时标识，请求体本身保持不变。
- Lowprice 参考视频与混元图生 3D 已完成真实节点全链路验证；GLB 结果通过完整性检查及 ComfyUI 原生预览、保存验证。

## v0.7.0（2026-08-22）

- 新增 `Zhenzhen Video G Omni Flash Lowprice（4 模式）` 节点，支持 4/6/8/10 秒文生视频、单首帧、1/3 张参考图和参考视频；分辨率支持 720p/1080p/4k，并提供 10 路视频并发提交版本。
- 新增 `混元 3D v3.1` 二合一节点，支持文生 3D 与 1 到 8 张有序多视图图生 3D；结果直接输出 ComfyUI 原生 `FILE_3D_GLB`，可连接 `Preview3D` 和 `SaveGLB`。
- 兼容混元真实响应同时返回 ZIP 与 GLB 的结构，自动选择真正的 `.glb` 文件并校验 GLB 文件头、版本和完整长度。
- 新增 GK v2 智能分割与区域编辑节点，支持 `object_indices`、`boxes`、`selection_regions` 三类选择结构；区域编辑提供 30 路图片并发提交版本。
- 新增按模式动态显示素材与参数的前端交互，以及 8 份文生/图生/参考视频、3D 预览保存、分割区域编辑示例工作流。
- 完整离线回归通过 361 项测试，173 份示例工作流通过 JSON 与敏感信息审计，14 个前端脚本通过语法检查；真实 GLB 已通过 ComfyUI 原生预览与保存节点验证。

## v0.6.0（2026-08-21）

- 新增独立的 `Zhenzhen Image GK v2 图像编辑（1-3 图）` 节点，严格支持文档规定的 1 到 3 张参考图、`auto` 与固定画幅、`1k|2k`、`n=1..10` 和可选内容检查，并提供 30 路图片并发提交版本。
- 新增 `Flow Music 音乐生成与处理（9 合 1）` 节点，覆盖音乐生成、歌词生成、音频上传、续写、片段替换、整曲改编、人声伴奏分离、音频下载和音乐视频。
- Flow Music 按操作动态显示参数，支持本地音频上传、`clip_id` 节点连线、标准 seed 缓存、`skip_error`，并复用图片、音频、视频和通用文件的可靠下载链路。
- 新增 10 份可直接加载的安全示例工作流；所有操作和 GK v2 图像编辑均完成真实节点调用验证，API Key、任务号、素材标识和运行结果保持空白。
- 完整离线回归通过 350 项测试，165 份示例工作流通过 JSON 与敏感信息审计，12 个前端脚本通过语法检查，Comfy Registry 校验与完整打包通过。

## v0.5.27（2026-08-20）

- 修正发布提交的 GitHub 作者关联，统一使用仓库账号 `T8mars` 的 GitHub noreply 邮箱。

## v0.5.26（2026-08-20）

- 正式发布到 Comfy Registry，Publisher ID 为 `t8star`，节点 ID 为 `seedance`，可通过 ComfyUI-Manager 或 Comfy CLI 安装。
- 补全官方 Registry 元数据、仓库链接、系统兼容性声明和自动发布工作流。

## v0.5.25（2026-08-18）

- 将视频超分模型名修正为 `FlashVSR_video_upscale`，节点显示、请求日志、README 与示例工作流同步更新。
- 保留旧内部节点类型 `FashVSR_Video_Upscale` 作为兼容入口，已有工作流无需重建。

## v0.5.24（2026-08-18）

- 新增独立 `FlashVSR 480P 视频超分` 节点，严格使用模型名 `FlashVSR_video_upscale` 和兼容端点 `/v1/video/generations`，请求仅发送一个 `metadata.video_url`。
- 节点支持本地 `VIDEO` 自动上传或公网视频直链，源视频须为 480P、3 到 15 秒；提供标准 seed 缓存、`skip_error` 和 10 路视频并发提交版本。
- Seedance 2.5 Standard 六个模型的 `resolution` 新增文档枚举 `native1080p`，原默认 `480p`、控件顺序、素材输入和请求结构保持不变。
- 新增可直接加载的 FlashVSR 示例工作流，API Key 与运行结果保持空白；真实节点测试以 854×480、3 秒 H.264 输入完成上传、提交、轮询和下载，结果为有效 1920×1024 H.264 MP4。
- 完整离线回归通过 335 项测试，155 份示例工作流通过 JSON 与敏感信息审计。

## v0.5.23（2026-08-16）

- 修复任务创建响应丢失时自动重放 POST、可能重复创建同一生成任务的问题。视频、图片、音频、语音转写、Suno、Midjourney 与 Context IR 统一只在确认请求尚未发送的连接失败或明确 `429` 时重试；读取超时、连接中断与 `5xx` 不再自动重放。
- 图片、视频、音频和通用结果下载新增独立安全上限，Python、无代理直连与系统 `curl` 三条下载路径都会同时检查响应长度和实际接收字节；超限立即清理 `.part` 文件且不再重复下载。
- 默认下载上限分别为图片 64 MiB、音频 512 MiB、通用文件 1024 MiB、视频 8192 MiB，可在启动 ComfyUI 前通过 `SEEDANCE_IMAGE_MAX_MIB`、`SEEDANCE_AUDIO_MAX_MIB`、`SEEDANCE_FILE_MAX_MIB`、`SEEDANCE_VIDEO_MAX_MIB` 调整。
- `SEEDANCE_SSL_VERIFY=0` 暂时保留兼容，但现在会发出明确的安全弃用警告且不再静默关闭底层 TLS 警告；`SEEDANCE_CA_BUNDLE` 优先于旧开关，推荐使用自定义 CA 或 Windows 证书库。
- 节点输入输出、并发 Future、`skip_error`、seed 缓存和现有工作流结构保持不变；新增网络可靠性专项回归覆盖全部七类任务提交与三种下载通道，完整离线回归通过 325 项测试。

## v0.5.22（2026-08-15）

- 修复部分 ComfyUI 版本中并发提交节点把一次模型参数校验错误重复展开到 `api_config`、全部素材插槽和所有控件，导致整个工作流显示数十项“无效输入”的问题。
- 全部图片与视频并发提交节点改为独立包装类，不再继承原生成节点的队列验证函数；节点名称、输入端口、控件顺序、Future 输出和旧工作流连线保持不变。
- 原生成节点的严格模型校验仍会在 Future 创建前同步执行，参数错误不会进入并发池；开启 `skip_error` 时仍只隔离当前一路，不影响其余任务。
- 使用本机 ComfyUI 队列验证实测 3 个并发节点共用图片和 API 配置时为 0 项错误，无效模型只定位到 `model` 自身；完整离线回归通过 313 项测试和 1499 个子测试。

## v0.5.21（2026-08-14）

- 将 `MiniMax H3 OW Fast 视频生成` 节点由 2 合 1 扩展为 5 合 1，新增 `minimax-h3-ow-t2v-fast`、`minimax-h3-ow-fl2va-audio-drive-fast` 和 `minimax-h3-ow-ref2va-audio-drive-fast`。
- T2V Fast 仅使用必填提示词；两种 Audio Drive Fast 严格使用 1 张 `image1` 和 1 段 `audio`，本地音频转为 WAV 上传后按文档发送到 `metadata.audio_urls` 单元素数组。
- 保留原有 I2V Fast 单首帧与 R2V Fast 最多 9 张参考图的行为；`image1..image9` 和 `api_config` 的输入位置不变，旧工作流可继续加载。
- 前端按模型动态显示 0、1 或 9 个图片插槽，并仅在两种 Audio Drive 模型下显示音频输入；原节点与 10 路视频并发提交版本同步生效。
- 新增 3 份逐模型示例工作流，认证字段和运行结果保持空白；三个新模型均已用 5 秒、480p 完成真实提交、素材上传、轮询、下载与 MP4 校验。
- 完整离线回归通过 313 项测试，154 份示例工作流通过 JSON 与敏感信息审计，11 个前端脚本通过语法检查。

## v0.5.20（2026-08-12）

- 新增独立的 `Zhenzhen Image GK v2 文生图` 节点，支持 5 种常用画幅、单次 1 到 10 张请求，并提供 30 路图片并发提交版本。
- 新增 `Wan 2.7 Global 图像生成/编辑（3 合 1）` 节点，覆盖 T2I、I2I 与 I2I Pro；文生图支持宽高和思考模式，图像编辑支持最多 9 张有序参考图，并提供图片并发提交版本。
- 新增 `Qwen3 TTS 语音合成（2 合 1）`、`MiniMax 音频（4 合 1）` 和 `Mureka BGM（2 合 1）` 节点，覆盖普通/指令语音、音乐、高清/快速语音、声音克隆及多结果背景音乐。
- 音频节点统一支持本地素材上传、异步任务轮询、结果下载与解码、标准 seed 缓存控制和 `skip_error`；Mureka 会按接口顺序保留并下载全部音频结果。
- 新增 12 份逐模型示例工作流，API Key、任务号和运行结果均保持空白；前端按所选模型动态显示有效参数与素材插槽。
- 12 个模型均已通过真实提交、轮询、下载和 ComfyUI 输出解码验证；完整离线回归通过 310 项测试，151 份示例工作流通过 JSON 与敏感信息审计，整合包成功注册 66 个节点。

## v0.5.19（2026-08-11）

- `Seedream / Dola Seedream v5 Pro 图层拆分（2 合 1）` 节点新增海外模型 `dola-seedream-5.0-pro-layer-decomposition`，原国内模型仍为默认值。
- 两个模型共用文档规定的单图输入、可选提示词、`auto` / `1k` / `1.5k` / `2k` 分辨率和 PNG/JPEG 输出参数。
- 节点继续按 API 返回顺序输出完整 IMAGE/MASK 列表，不合批、不缩放、不去重；模型选择追加在原有 seed 控制之后，旧工作流不会发生控件值错位，未保存模型字段时仍按国内模型执行。
- 新增 Dola 海外图层拆分工作流，并更新国内工作流显式保存模型选择；API Key 与运行结果保持空白。
- 海外 Dola 模型已使用 512×512 本地图片、`auto` 和 PNG 完成真实节点验证，返回 1 张底图和 4 个异尺寸图层，5 组 IMAGE/MASK 均成功下载并解码。
- 完整离线回归通过 300 项测试，139 份示例工作流通过 JSON 与敏感信息审计，10 个前端脚本通过语法检查。

## v0.5.18（2026-08-11）

- 新增 `MiniMax H3 Context IR 提示词增强（3 合 1）` 节点，包含 `minmax-h3-context-ir-text`、`minmax-h3-context-ir-image` 和 `minmax-h3-context-ir-multimodal`。
- 节点严格使用兼容端点 `POST /v1/video/generations` 与 `GET /v1/video/generations/{id}`，从成功响应的 `result_text` 输出可继续连接到视频生成节点的增强提示词。
- Text 支持 4 到 15 秒和 6 种固定比例；Image 支持 1 到 2 张首尾帧；Multimodal 支持最多 9 图、3 视频和 3 音频，并支持可选或自适应比例。
- 多模态素材真实验证确认：图片使用顶层 `images`，视频必须使用 `metadata.video_urls` 复数数组，音频使用 `metadata.audio_url` 数组；图、视频和音频可在同一任务中一起提交。
- 前端按模型动态显示适用比例和素材插槽；节点支持 `skip_error` 与标准 ComfyUI seed 缓存控制，但不加入图片或视频 Future 并发包装器。
- 新增 Text、Image、Multimodal 三份示例工作流，全部保持 API Key、任务号和运行结果为空。
- 三个模型均使用 4 秒参数完成真实节点测试并返回非空增强提示词；Image 使用正常尺寸参考图，Multimodal 同时上传图片、H.264 MP4 和 WAV。
- 完整离线回归通过 299 项测试，138 份示例工作流通过 JSON 与敏感信息审计；整合包成功导入 59 个节点。

## v0.5.17（2026-08-10）

- 修复 API 后台任务已成功且浏览器可下载，但节点从结果 CDN 立即报 `ConnectionError` 的问题；失效的 `HTTP_PROXY` / `HTTPS_PROXY` 环境变量不再同时拖垮 Python 与系统下载回退。
- 图片、视频、音频和通用结果文件在原连接发生连接/代理错误后，会先用不读取环境代理的独立 Session 直连；仍失败才使用系统 `curl` 和原有重试。
- 下载时限保持 v0.5.16 的快速连接与宽松读取策略：连接 `8s`、读取 `60s`、图片单次总时限 `60s`，视频 `180s`，音频与通用文件 `300s`。
- 不改变节点输入输出、任务提交、轮询、素材上传、HTTP 业务错误处理、媒体完整性校验和并发调度。
- 完整离线回归通过 288 项测试；整合包 Python 成功导入 58 个节点。

## v0.5.16（2026-08-10）

- 所有生成节点的图片、视频、音频和通用结果文件，单次读取等待统一延长到 60 秒，以适应海外结果服务器和较慢的媒体直链。
- 图片单次下载总时限由 45 秒提高到 60 秒；视频仍保留 180 秒总时限，音频和通用文件仍保留 300 秒总时限。
- 连接超时继续保持 8 秒，无法建立连接时仍会快速切换系统下载通道；既有重试、原子落盘、完整性校验和并发失败隔离逻辑保持不变。
- 完整离线回归通过 287 项测试，135 份示例工作流通过 JSON 与敏感信息审计。

## v0.5.15（2026-08-10）

- 将 `v0.5.14` 的图片下载恢复机制扩展到全部视频、Seed Audio、Suno 音视频和通用结果文件，以及 Midjourney 视频结果。
- 视频、音频和通用文件首次发生连接、TLS、读取或完整性错误时，会立即关闭当前线程连接并切换系统 `curl`，不额外等待；系统通道失败后再以 1 秒、2 秒短间隔使用全新 Python Session。
- 所有文件型结果先写入 `.part`，确认非空且与响应长度一致后再原子替换最终文件；失败、中断和重试都会清理临时文件。
- 视频下载完成后必须通过 MP4 `ftyp` 头校验，音频必须成功解码为 ComfyUI `AUDIO`；返回网页、截断内容或损坏媒体不会被误当成成功结果。
- 真实强制故障验证：4 秒 480p 视频通过系统通道约 0.2 秒下载为有效 MP4；Seed Audio WAV 约 2.4 秒下载并解码为 24 kHz 双声道波形。完整离线回归通过 286 项测试，135 份示例工作流通过 JSON 审计。

## v0.5.14（2026-08-10）

- 修复图片任务已经成功、但 Python 下载结果直链发生 `ConnectionError` 时 ComfyUI 无法预览或保存图片的问题。
- 所有图片生成节点统一使用浏览器兼容请求头；首次连接、TLS 或读取错误会立即关闭当前线程连接并切换系统 `curl` 下载，不额外等待。
- 系统下载通道不可用或失败时，会通过全新 Python Session 在 1 秒、2 秒后继续重试；签名结果 URL 不进入进程参数、控制台日志或最终错误信息。
- 节点输入、输出和工作流结构保持不变；普通图片、图层拆分、Midjourney 图片及 30 路图片并发均复用同一恢复链路。
- 使用真实 NB Flash 1K 任务强制模拟 Python `ConnectionError`，系统通道在约 6.1 秒内下载并解码为 `1×1024×1024×3` ComfyUI 张量；完整离线回归通过 280 项测试，135 份示例工作流通过 JSON 审计。

## v0.5.13（2026-08-09）

- 全部 29 个生成与处理节点统一提供 ComfyUI 标准 `seed` 控件，支持 `fixed`、`randomize`、`increment` 和 `decrement`。
- `fixed` 状态下，节点所有输入保持不变时会复用 ComfyUI 缓存，不会重复提交任务；修改种子或任一其他输入后会重新执行。
- 原生支持种子的模型继续按原有位置、默认值和请求格式透传；其余节点的种子只参与本地缓存判断，不会改变既有 API 请求。
- 并发提交节点同步支持种子缓存，并发接收节点继续实时等待各路结果；固定种子不会影响单路失败隔离。
- 新增旧工作流控件迁移：没有保存种子控制状态的工作流默认使用 `randomize`，已有字段和连线顺序保持不变。
- 完整离线回归通过 275 项测试，135 份示例工作流通过 JSON 与敏感信息审计。

## v0.5.12（2026-08-09）

- 新增 `MiniMax H3 OW Fast 视频生成（2 合 1）` 节点，包含 `minimax-h3-ow-i2v-fast` 与 `minimax-h3-ow-r2v-fast`。
- I2V Fast 严格使用 1 张首帧图；R2V Fast 支持 1 到 9 张参考图。两者支持 5/10/15 秒、480p/720p 与 8 种画幅，并提供独立视频并发提交节点。
- Hailuo H3 国内模型默认分辨率及三份示例工作流更新为 `768P`，同时继续保留 `2K` 选项和既有工作流兼容性。
- 两个 Fast 模型均完成最小规格真实生成、轮询、下载与 MP4 校验。Hailuo H3 Multi 也已完成 5 秒 `768P` 真实生成与 MP4 校验；T2V 与 I2V 已真实提交，但当前测试凭证在任务创建前被接口拒绝，未记录为生成通过。
- 完整离线回归通过 268 项测试，135 份示例工作流通过 JSON 与敏感信息审计。

## v0.5.11（2026-08-09）

- 新增独立的 `Seedream v5 Pro 图层拆分` 节点，接入 `seedream-v5-pro-layer-decomposition`；单图输入，提示词可选，支持 `auto` / `1k` / `1.5k` / `2k` 与 PNG/JPEG。
- 节点完整遍历 `image_urls`，按 API 顺序输出 IMAGE 与 MASK 列表：第 1 项为底图，后续为全部图层；不同尺寸结果不会被缩放、拼批或截断。
- 透明通道转换为标准 ComfyUI MASK。新增示例工作流使用原生 `Join Image with Alpha` 逐项恢复 RGBA，并由 `Save Image` 保存全部结果，无需额外辅助节点。
- 最低规格真实节点验证返回 6 张图片，6 个 URL、6 个 IMAGE、6 个 MASK 与 `image_count` 完全一致；底图和 5 个异尺寸透明图层均成功下载与解码。
- 完整离线回归通过 264 项测试，133 份示例工作流通过 JSON 与敏感信息审计。

## v0.5.10（2026-08-09）

- 全部 27 个 API 生成节点统一支持默认关闭的 `skip_error`；开启后，单个任务失败会返回符合原输出类型的占位结果并继续执行下游工作流。
- 补齐 Seedream、Zhenzhen Image G、Qwen Image 3.0、Zhenzhen Image GK v1.5 和 Nano Banana 图像节点的错误占位输出，URL 与任务字段在失败时保持为空。
- 并发提交任务会逐路保留 `skip_error` 策略；即使并发接收节点保持默认 `failure_mode=raise`，开启跳错的单路失败也不会取消其他图片或视频任务。
- 严格预检失败会直接转为可跳过的失败 Future，不会继续请求 API；未开启 `skip_error` 时仍保持原有失败即报错行为，兼容既有工作流。
- 完整离线回归通过 255 项测试并审计 132 份示例工作流；内置 ComfyUI Python 环境通过全部 22 项跳错与并发专项测试。

## v0.5.9（2026-08-08）

- Hailuo H3 节点新增海外 T2V、I2V、Multi 三个模型，现有节点扩展为国内/海外 6 合 1，并按最新文档支持 `768P` 与 `2K`。
- 新增 `FLUX 3 视频生成与草稿增强（8 合 1）` 节点，覆盖国内/海外 T2V、I2V、V2V 与 Draft Enhance；I2V 支持最多 10 张关键帧，V2V 可连接本地视频或填写公网 MP4 直链。
- FLUX 3 支持 5 到 20 秒、HD/FHD、文档列出的 8 种比例、草稿缓存、音频开关和安全容忍度；前端按模型动态显示适用素材与参数。
- H3 新增 3 份海外模型工作流，FLUX 3 新增 8 份逐模型工作流；Draft Enhance 示例通过节点连线传递 `draft_cache`，认证字段和运行结果保持空白。
- 已对 3 个 H3 Global 模型和 8 个 FLUX 3 模型逐一完成最小时长真实生成，11 条路径均返回有效 MP4；H3 Global Multi 同时使用图片、视频和音频，两条 Draft Enhance 均使用同线路真实草稿缓存完成。
- 完整离线回归通过 250 项测试并审计 132 份示例工作流；ComfyUI 实机画布已验证 FLUX 3 模式切换、媒体插槽恢复和 H3 Global 多模态连线。

## v0.5.8（2026-08-07）

- 按最新 API 文档将 Seedance 2.5 Multi 扩展到最多 30 张图片、10 个视频和 10 段音频，总计 50 个参考素材。
- Seedance 2.5 使用独立素材上限，原 Seedance 2.0、Hailuo 等节点的既有素材数量与行为保持不变。
- Multi 前端按图片、视频、音频各显示一个可连接的下一插槽，连接后逐步展开，避免 50 个输入一次铺满节点。
- 六份 Seedance 2.5 示例工作流已迁移到新的 50 素材输入契约，并保持 API Key 与运行结果为空。
- 已用国内 Multi 完成 10 张参考图、4 秒、480p 的真实生成，并校验结果为有效 MP4 流，确认不再受旧版 9 图上限影响。

## v0.5.7（2026-08-07）

- 新增 `Seedance 2.5 Standard 视频生成（6 合 1）` 节点，合并国内与海外的 T2V、I2V 和 Multi 六个模型。
- 支持 4 到 30 秒以及模型智能时长，分辨率覆盖 `480p`、`720p`、`1080p`、`2k`、`4k`。
- I2V 支持必填首帧与可选尾帧；Multi 按 `metadata.content` 混合提交图片、视频和音频。
- 前端按模型动态显示素材输入，原节点与配套并发提交节点均可连接现有 10 路视频并发接收节点。
- 新增六份逐模型示例工作流；两份 Multi 示例均预接图片、视频和音频，API Key 保持空白。
- 视频结果改为带连接/读取时限的流式下载，使用 `.part` 临时文件完整写入后再原子落盘；慢连接会自动清理并重试，不再留下 0 字节最终文件。
- 六个模型均已使用 4 秒、480p 完成真实生成与结果下载；两个 Multi 路径同时传入图片、视频和音频，国内/海外 I2V 均由 `ffprobe` 验证为 H.264、854×480、97 帧、约 4.04 秒。
- 完整离线回归共 236 项测试通过，121 份示例工作流 JSON 全部通过解析与安全检查。

## v0.5.6（2026-08-06）

- 新增 `Qwen Image 3.0 / Pro 图像生成/编辑（8 合 1）` 节点，覆盖国内与海外的标准版、Pro 版 T2I/I2I 模型；I2I 支持 1 到 3 张参考图。
- Qwen 尺寸严格分为自动、`metadata.ratio + metadata.resolution` 和顶层自定义 `size` 三种模式，支持 `n=1..6`、负面提示词、提示词扩写和可选 seed。
- 新增 `MiniMax H3 OW 视频生成（3 合 1）` 节点，覆盖 T2V、I2V、R2V；支持 5/10/15 秒、480p/720p 与文档规定的 8 种画幅。
- 两个节点均提供配套并发提交版本，可分别连接现有 30 路图片或 10 路视频并发接收节点；前端会按模型和尺寸模式动态显示适用控件。
- 动态素材插槽兼容当前 ComfyUI 画布实现：不适用且未连接的插槽移出绘制区域，已有连线和工作流插槽索引保持不变。
- 新增 11 份逐模型示例工作流，文生路径无需素材，图像编辑、图生视频和参考生视频工作流均预接本地参考图。
- 已完成 8 个 Qwen 模型与 3 个 MiniMax 模型的真实生成、轮询、下载和解码验证；3 个视频均为 480p、约 5 秒的有效 MP4。
- 完整离线回归共 222 项测试通过，覆盖参数分流、素材限制、并发注册、动态前端和工作流安全。

## v0.5.5（2026-08-04）

- 新增可选并发工作流，图片与视频分别使用独立线程池，单个接收节点固定支持 30 路图片或 10 路视频。
- 为 4 个图片节点、15 个视频节点增加并发提交版本；Midjourney 图片与视频使用各自的专用提交节点，避免混合输出误分类。
- 并发接收节点保持槽位顺序，默认在任一任务失败时明确报错，也可选择仅替换失败槽并输出脱敏状态摘要。
- 原有节点、参数和工作流保持不变；新增 2 路最小验证与 30/10 路完整示例共 4 份。
- 已完成 30 张图片与 10 段 4 秒视频的同批真实验证，全部生成、下载并转换为有效 ComfyUI 媒体输出。
- 配置节点会在请求前检查 API Key，避免把提示词误填到 `api_key` 时出现难以理解的请求头编码错误。
- 修复所有动态参数节点在缩放后隐藏控件仍被绘制、与可见控件重叠的问题，覆盖 Zhenzhen Image G/NB/V3.1、Hailuo H3、Suno、Midjourney 及其并发提交版本。
- 动态控件改为统一使用 ComfyUI 兼容的隐藏与恢复机制，并完成真实画布模型切换、节点缩放和前端日志检查。
- Lowprice 提示词按上游真实限制在提交前校验 5 到 5000 字符；并发提交节点会在创建 Future 前单独报告提示词错误，不会把一条错误展开成全部输入无效，也不会延迟到接收阶段。
- 已按用户同结构工作流真实复测两路 Lowprice 图像编辑：共用一张参考图并发提交，两路均成功完成并由同一接收节点输出有效图片。
- 并发接收节点会汇总每个子任务的上传、轮询与下载进度，不再只在整个 Future 完成后跳动。
- 图片结果改为流式读取；单次连接使用较短的连接/读取超时和 45 秒总时限，遇到损坏分块或慢连接会尽快关闭并重试，避免 API 已完成后长时间停在接收节点。

## v0.5.4（2026-07-31）

- 新增 `Hailuo H3 视频生成` 三模型合一节点，支持 `hailuo-h3-t2v`、`hailuo-h3-i2v` 与 `hailuo-h3-multi`。
- H3 固定 2K，支持 5 到 15 秒；I2V 支持首尾帧，Multi 支持最多 9 图、3 视频和 3 音频。
- 前端会按模型动态显示可用素材输入，并新增文生视频、首尾帧图生视频和多模态参考生视频三份工作流。
- 三个模型均已完成 5 秒真实生成和结果下载；Multi 同时验证了图片、视频、音频输入。

## v0.5.3（2026-07-27）

- 优化 `Zhenzhen Image G 图像生成/编辑` 的 Lowprice `size` 控件，改为常用比例下拉。
- 新增 `custom` 模式，支持手动填写比例或 `WxH`，并仅在选择 `custom` 时显示输入框。
- 兼容旧工作流中的自由尺寸，同时更新 Lowprice 与 G-2 的四份示例工作流。

## v0.5.2（2026-07-27）

- 优化 `Midjourney 图像与视频（16 合 1）` 节点，下拉项在 action ID 后显示中文用途。
- `size` 改为常用比例选择，并提供 `custom` 手填 `w:h` 比例；仅选择 custom 时显示手填框。
- 默认使用 `relax`、`1:1`、`quality=1`、`version=8.2`、`SQUARE` 和向右平移，旧工作流中的 `unset`、空比例及自由比例会自动迁移。
- 同步更新 19 份 Midjourney 示例工作流。

## v0.5.1（2026-07-26）

- 修正同一节点内 G-2 与 `zhenzhen-image-g-v2-lowprice` 的参数分流，Lowprice 现为默认模型。
- Lowprice 支持 `1k` / `2k` / `4k`、顶层 `size`、`n=1..10` 和最多 16 张可选参考图。
- G-2 两个模型继续使用固定 `1k` 与 `metadata.ratio`，图像编辑最多 10 张参考图。

## v0.5.0（2026-07-26）

- 新增 `Zhenzhen Image Nano Banana 生成/编辑` 节点，一个节点合并 `zhenzhen-image-nb-flash`、`zhenzhen-image-nb-2`、`zhenzhen-image-nb-2-lite` 和 `zhenzhen-image-nb-pro`。
- 四个模型均支持文生图和最多 14 张参考图编辑；节点按模型动态限制 `resolution`、`size` 和 `n`。
- `Zhenzhen Video V3.1` 节点新增 `zhenzhen-video-v31-lite`，Lite 仅支持文生视频；V3.1 时长固定为 8 秒，并支持 720p、1080p 和 4k。
- V3.1 Fast 支持最多 3 张参考图，Quality 禁止三图 reference，Lite 禁止任何图片输入；前端会自动隐藏当前模型不支持的图片插槽。
- 新增 8 份 Nano Banana 文生图/图像编辑工作流和 1 份 V3.1 Lite 文生视频工作流；原有 4 份 V3.1 工作流已迁移到新插槽布局。

## v0.4.0（2026-07-25）

- 新增 `Midjourney 图像与视频（16 合 1）` 节点，覆盖官方登记的 16 个操作。
- 使用独立 `/v1/midjourney/*` 客户端、显式动作规格表和动作级字段白名单；任务查询兼容三条官方文档路径。
- 动态界面仅显示当前操作需要的字段，并保留外部 STRING 连线和已连接输入。
- 支持最多 4 张本地图片或公网 URL、结构化生成参数、任务 ID / custom ID 串联、ComfyUI MASK、首尾帧视频和 1 / 2 / 4 路视频结果。
- 固定输出 4 张候选图、四宫格、4 路视频、文本、全部结果 URL / 本地路径、任务 ID、按钮 JSON 和完整响应。
- 新增 19 份示例工作流，覆盖全部 16 个操作，并补充参考图、任务复用视频和首尾帧视频。
- 全量插件测试 165 项通过；16 个操作均已达到各自文档终态，图片、视频、文字、任务串联、本地素材上传和最多 4 路并发均正常。
- Describe 的真实完成响应兼容已修正并复测成功；Modal 的 region 模式已完成 MASK 上传和最终图片下载。文档所述无 mask outpaint 当前仍被上游要求提供 mask，保留为上游待修复项。

## v0.3.0（2026-07-25）

- 新增 `Suno 音乐生成与处理（31 合 1）` 节点，一个 `operation` 下拉覆盖官方登记的全部 31 项。
- 使用独立 `/v1/music/*` 客户端、显式 action 注册表和动作级字段白名单，支持同步响应与异步任务查询。
- 动态界面只显示当前操作所需字段；`prompt`、任务 ID 和 URL 均可连接前置字符串节点。
- 支持本地音频自动上传、公网音频 URL、最多 4 段参考音频，以及前后 Suno 节点的任务串联。
- 固定输出最多两路 `AUDIO`、一路 `VIDEO`、文本、全部结果 URL/本地路径、任务 ID 和完整响应。
- 新增 31 份一一对应的示例工作流，并补充完整动作、前端联动、结果提取和工作流安全测试。
- 已逐项真实验证全部 31 个操作到达最终成功状态；可下载产物均完成转存，音频完成解码，MV 使用 7 秒导入音频任务验证。
- 全量插件测试 118 项通过，覆盖字段白名单、外部文本输入、失败与超时、部分产物容错、动态控件和示例安全检查。

## v0.2.10（2026-07-25）

- 新增 `Zhenzhen Image GK v1.5 图像生成/编辑` 节点，合并 `zhenzhen-image-gk-v15` 与 `zhenzhen-image-gk-v15-edit`。
- 节点支持顶层 `size` 与 `n` 参数；编辑模型需要连接 `image1`，并按文档只提交第一张参考图。
- 新增 GK v1.5 文生图和图像编辑示例工作流。
- 已按最新 API 文档完成节点、示例和本地校验；真实提交检查遇到上游 429，按确认不继续重试。

## v0.2.9（2026-07-25）

- 新增 `Whisper 1 语音转写` 节点，接入同步 `/v1/audio/transcriptions` multipart 接口。
- 节点输入 ComfyUI `AUDIO`，自动转换为 wav 上传，输出转写文本和原始响应。
- 支持 `json`、`verbose_json`、`srt`、`text`、`vtt` 五种 `response_format`。
- 已真实验证 `whisper-1` 可完成最小音频转写请求并返回文本。

## v0.2.8（2026-07-25）

- Zhenzhen Image G 节点新增 `zhenzhen-image-g-v2-lowprice`，与 G-2 模型共用节点；该模型可纯文生图，也可连接参考图后通过 `images[]` 提交。
- 新增 `Zhenzhen Video G Omni Flash`、`Zhenzhen Video GK v1.5`、`Zhenzhen Video V3.1` 三个视频节点，V3.1 节点内合并 `zhenzhen-video-v31-fast` 与 `zhenzhen-video-v31-quality`。
- Zhenzhen Video 节点支持 prompt、时长、分辨率、画幅、可选反向提示词、seed 和最多 2 张参考图。
- 已真实验证本次新增 5 个模型均可提交、轮询完成并下载结果。

## v0.2.7（2026-07-21）

- 新增 Zhenzhen Image G-2 图像生成/编辑节点，支持 `zhenzhen-image-g2-t2i` 与 `zhenzhen-image-g2-i2i`。
- G-2 节点使用 `/v1/image/generations` 图片异步端点；`resolution` 固定为 `1k`，可选 `ratio`，图像编辑最多支持 10 张参考图。
- 新增 Zhenzhen Image G-2 文生图和图像编辑示例工作流，示例不保存 API Key、任务 ID、结果地址或运行缓存。
- 已真实验证 G-2 文生图和图像编辑可提交、轮询完成并下载结果。

## v0.2.6（2026-07-16）

- 新增 10 个 Vidu Q3、Hailuo 2.3 和 Kling 示例工作流，覆盖已真实跑通的文生视频、图生视频、首尾帧、参考生视频和视频编辑模式。
- Vidu 示例包含文生视频、图生视频和首尾帧；Hailuo 示例包含文生视频、标准图生视频和 Fast 图生视频。
- Kling 示例包含文生视频、图生视频/首尾帧、O3 参考生视频和 O3 视频编辑。
- 示例仅使用插件节点与 ComfyUI 核心加载/保存节点，API Key 保持空白，不保存任务 ID、结果地址或运行缓存。

## v0.2.5（2026-07-16）

- 新增 Kling 视频生成节点，合并接入 Kling 文生视频、图生视频/首尾帧和 O3 参考生视频模型。
- 新增 Kling O3 视频编辑节点，支持 `kling-o3-std-edit` 与 `kling-o3-pro-edit`，视频输入使用 `metadata.content[].video_url`。
- 已真实验证 `kling-v3.0-std-t2v`、`kling-v3.0-std-i2v`、`kling-o3-4k-r2v` 和 `kling-o3-std-edit` 可提交、轮询完成并下载结果。
- 当前实测 `kling-o3-std-r2v` / `kling-o3-pro-r2v` 提交阶段返回上游 502；`kling-elements-advanced` 需要额外的 frontal image element 结构；motion / lip-sync 属于特殊流程，暂不暴露为节点。

## v0.2.4（2026-07-16）

- 新增 Hailuo 2.3 视频生成节点，合并支持文生视频、图生视频和 fast 图生视频。
- 支持 `hailuo-2.3-t2v-standard`、`hailuo-2.3-t2v-pro`、`hailuo-2.3-i2v-standard`、`hailuo-2.3-i2v-pro`、`hailuo-2.3-fast-i2v`、`hailuo-2.3-fast-pro-i2v`。
- 已真实验证 6 个 Hailuo 2.3 模型均可提交、轮询完成并下载结果；图生视频首帧图短边需大于 300px。

## v0.2.3（2026-07-16）

- 新增 Vidu Q3 视频生成节点，合并接入文生视频、图生视频、首尾帧和参考生视频模型。
- 新增 Vidu Q3 短剧成片节点，接入 `vidu-q3-drama-short-play` 与 `vidu-q3-ad-short-play`，并上传参考资产图。
- 实测状态：`t2v`、`i2v`、`start-end` 已完成真实任务并下载结果；R2V 与短剧成片当前在提交阶段返回上游 `502 invalid_upstream_response`，待上游通道修复后复测。

## v0.2.2（2026-07-15）

- 新增 Zhenzhen Upscaler 视频超分节点，支持本地 `VIDEO` 自动上传或公网 MP4 直链，目标分辨率为 `720p`、`1080p`、`2k`、`4k`。

## v0.2.1（2026-07-14）

- 新增 Wan 2.7 Spicy 图生视频节点，支持首帧图、2 到 15 秒、720p / 1080p、可选音频 URL、反向提示词、提示词扩展与 seed。
- Seedream 图片节点新增 `model_family`，可在国内 `seedream-v5-pro` 与海外 `dola-seedream-5.0-pro` 之间切换。
- 新增 HappyHorse 1.1 文生视频、图生视频和参考图生视频示例工作流。
- 新增 Doubao Seed Audio 参考图识别人物和语音克隆示例工作流。
- 发布示例已移除任务 ID、结果地址和签名上传地址等运行缓存，不会改变节点或连线结构。

## v0.2.0（2026-07-13）

- 新增 HappyHorse 1.1 文生视频、图生视频和参考图生视频。
- 新增 Doubao Seed Audio 1.0 异步音频生成，支持音色 ID、参考图或最多 3 段参考音频。
- 新增 Seedream v5 Pro 文生图/图像编辑和最多 10 张参考图。
- 除 API 配置节点外，插件节点底部统一提供“获取平价版APIKEY”按钮，且不写入 workflow JSON。
- 保持既有节点注册键和输入输出顺序不变，旧工作流可继续加载。
- 已真实验证 Seed Audio 的模型发现、提交、轮询、WAV 下载和 ComfyUI `AUDIO` 解码链路。

## 功能特点

- 支持文生视频、图生视频、多模态视频
- 支持 Seedance 2.5 Standard 国内/海外文生、首尾帧图生和多模态参考生视频
- 支持 HappyHorse 1.1 文生视频、图生视频和参考图生视频
- 支持 Wan 2.7 Spicy 图生视频
- 接入 Kling 文生视频、图生视频、O3 参考生视频和 O3 视频编辑
- 支持 Hailuo 2.3 文生视频、图生视频和 fast 图生视频
- 支持 Hailuo H3 文生视频、首尾帧图生视频和多模态参考生视频
- 支持独立的 Hailuo H3 Max / Max Turbo 文生视频和首尾帧图生视频节点
- 支持独立的 MiniMax-H3 V2 多模态视频节点：文生、首尾帧、9 图、3 视频、3 参考音频及单路驱动音频
- 支持 MiniMax H3 Context IR 文本、首尾帧和图/视频/音频多模态视频提示词增强
- 支持 FLUX 3 Video 国内/海外文生、最多 10 图关键帧图生、视频编辑和草稿增强
- 支持 MiniMax H3 OW Fast 文生、单首帧图生、最多 9 图参考生和单图单音频驱动视频
- 接入 Vidu Q3 文生视频、图生视频、首尾帧、参考生视频和短剧成片
- 支持 FlashVSR 480P 视频超分
- 支持 VOSR2 单图 4K 超分和单视频 2K 超分
- 支持 Animate Motion Transfer 单图单视频动作迁移
- 支持 Zhenzhen Upscaler 视频超分
- 支持 Zhenzhen Video G / GK / V3.1 视频生成，V3.1 包含 Fast / Quality / Lite
- 支持国内 Seedream v5 Pro、海外 Dola Seedream 5.0 Pro 和 Zhenzhen Image G v2.5 / G / GK / Nano Banana 文生图 / 图像编辑
- 支持 Qwen Image Global 2.1 文生图与最多 10 图参考编辑
- 支持 Doubao Seed Audio 1.0 异步音频生成
- 支持 Whisper 1 同步语音转写
- 支持 Suno 35 项音乐生成、自定义模型、V6 公网音频翻唱/续写、引用、编辑、分轨、导出与分析操作
- 支持 Flow Music 9 项音乐生成、歌词、上传、续写、替换、改编、分轨、下载和视频渲染操作
- 支持 Midjourney 16 项图片生成、编辑、二次操作、局部重绘和图生视频
- 支持图片 30 路、视频 10 路独立并发提交与按槽位接收，原节点仍可单独运行
- 图像编辑按节点支持最多 16 张参考图
- 除 `Seedance API Config` 外，插件节点底部统一提供“获取平价版APIKEY”按钮
- 内置 18 个 Seedance 2.0 模型变体
- 接入 6 个 Seedance 2.5 Standard 模型，并提供独立六合一节点
- 接入 3 个 HappyHorse 1.1 视频模型、1 个 Wan 2.7 Spicy 视频模型、8 个 Wan 3.0 标准版/Prime 视频模型、21 个 Kling 视频/编辑模型、6 个 Hailuo 2.3 视频模型、6 个 Hailuo H3 视频模型、4 个 Hailuo H3 Max / Max Turbo 视频模型、1 个 MiniMax-H3 V2 多模态视频模型、8 个 FLUX 3 Video 模型、3 个 MiniMax H3 Context IR 提示词增强模型、8 个 MiniMax H3 OW 视频模型、15 个 Vidu Q3 模型、1 个 FlashVSR 视频超分模型、1 个 VOSR2 图片超分模型、1 个 VOSR2 视频超分模型、1 个 Zhenzhen Upscaler 视频超分模型、5 个 Zhenzhen Video 模型、2 个 Dola Seedream 图片模型、8 个 Qwen Image 3.0 图片模型、13 个 Zhenzhen Image G / GK / NB 图片模型、1 个 Doubao Seed Audio 模型、1 个 Whisper 转写模型、35 项 Suno 操作和 9 项 Flow Music 操作
- 支持国内线路和 `global` 海外线路
- 支持 `standard`、`fast`、`mini` 三档模型
- 自动上传 IMAGE、VIDEO、AUDIO 参考素材
- 生成过程中显示 ComfyUI 进度条
- 生成完成后自动下载结果，视频输出为 `VIDEO`、图片输出为 `IMAGE`、音频输出为 `AUDIO`
- 支持 `skip_error`，批量工作流失败时可返回占位视频或静音音频
- API key 可来自配置节点、环境变量或本地 `config/.env`

## 节点列表

| 节点 | 用途 | 主要输入 |
| --- | --- | --- |
| `Seedance API Config` | API 连接配置 | `base_url`、`api_key` |
| `Seedance 文生视频 (Text to Video)` | 纯文本生成视频 | `model`、`prompt`、时长、分辨率、比例 |
| `Seedance 图生视频 (Image to Video)` | 首帧图生成视频，可选尾帧图 | `first_image`、可选 `last_image`、`prompt` |
| `Seedance 多模态视频 (Multimodal Video)` | 图片、视频、音频混合参考生成视频 | 最多 9 张图、3 个视频、3 段音频 |
| `Seedance 2.5 Standard 视频生成（6 合 1）` | 国内/海外 T2V、I2V、Multi 六模型统一调用 | 4 到 30 秒或智能时长、首尾帧、最多 30 图 10 视频 10 音频 |
| `Seedream / Dola Seedream V5 Pro/Flash 图像生成/编辑（8 合 1）` | 国内 / 海外 Pro 与 Flash 文生图和图像编辑；无参考图时使用 t2i，有参考图时使用 i2i | `model_family`、`prompt`、分辨率、输出格式、可选参考图 |
| `Seedream / Dola Seedream V5 Pro/Flash 图层拆分（4 合 1）` | 国内 / 海外 Pro 与 Flash 单图图层拆分 | `model`、单张 `image`、可选提示词、分辨率、输出格式 |
| `Qwen Image 3.0 / Pro 图像生成/编辑（8 合 1）` | 国内 / 海外标准版与 Pro 文生图、图像编辑 | `model`、`prompt`、尺寸模式、`n`、可选 1 到 3 张参考图 |
| `Qwen Image Global 2.1 文生图/图像编辑` | 海外文生图或 1 到 10 图编辑 | `prompt`、1k/2k/4k、画幅、原生 seed、可选参考图 |
| `Zhenzhen Image G 图像生成/编辑` | G-2 / G v2 文生图和图像编辑；按 `model` 决定是否需要参考图 | `model`、`prompt`、`resolution=1k`、`ratio`、可选参考图 |
| `Zhenzhen Image G v2.5 LowPrice 生成/编辑` | G v2.5 文生图与最多 15 图参考编辑 | `prompt`、`resolution`、`size`、`nsfw_check`、可选参考图 |
| `Zhenzhen Image G v2.5 Official 生成/编辑（2 合 1）` | Flare / Sunburst 文生图与最多 16 图参考编辑 | `model`、`prompt`、尺寸、质量、数量、格式、背景、可选参考图 |
| `Zhenzhen Image GK v1.5 图像生成/编辑` | GK v1.5 文生图和图像编辑；编辑支持 1–5 张参考图 | `model`、`prompt`、`size`、`n`、参考图 |
| `Zhenzhen Image GK v2 文生图` | GK v2 文生图，支持 7 种固定比例和单次 1 到 12 张请求 | `prompt`、`size`、`n` |
| `Zhenzhen Image GK v2 图像编辑（1-3 图）` | GK v2 多图参考编辑，独立于文生图请求结构 | `prompt`、1 到 3 张参考图、`aspect_ratio`、`resolution`、`n` |
| `Zhenzhen Image Nano Banana 生成/编辑` | 4 个 Nano Banana 模型的文生图和最多 14 图参考编辑 | `model`、`prompt`、`resolution`、`size`、`n`、可选参考图 |
| `Zhenzhen Image Nano Banana 2.1 生成/编辑` | 独立 NB 2.1 文生图/参考图编辑 | `prompt`、1k/2k/4k、标准画幅及 `auto`、最多 14 张参考图 |
| `Zhenzhen Image NB Pro / 2.1 Lowprice 生成/编辑` | 两个 Lowprice 模型的文生图/参考图编辑 | `model`、1-5000 字符、1k/2k/4k、最多 14 张参考图 |
| `Zhenzhen Video G Omni Flash` | `zhenzhen-video-g-omni-flash` 视频生成 | `prompt`、时长、分辨率、比例、可选参考图 |
| `Zhenzhen Video G Omni Flash Lowprice（4 模式）` | `zhenzhen-video-g-omni-flash-lowprice` 文生、首帧、参考图和参考视频生成 | `mode`、`prompt`、4/6/8/10 秒、720p/1080p/4k、1 或 3 张参考图、可选参考视频 |
| `Zhenzhen Video G Omni 1.1 Flash Lowprice（4 模式）` | `zhenzhen-video-g-omni-1.1-flash-lowprice` 文生、首帧、参考图和参考视频生成 | `mode`、`prompt`、4/6/8/10 秒、720p/1080p/4k、1 或 3 张参考图、可选参考视频 |
| `Zhenzhen Video GK v1.5` | `zhenzhen-video-gk-v15` 视频生成 | `prompt`、时长、分辨率、比例、可选参考图 |
| `Zhenzhen Video V3.1` | Fast / Quality / Lite 视频生成；Lite 仅文生视频 | `model`、`prompt`、固定 8 秒、分辨率、比例、按模型可选参考图 |
| `Zhenzhen Motion Video 动效视频 (Standard / Pro)` | Canvas 2D 动效生成与成片修订 | `model`、`operation`、`prompt`、时长、模板、文字、最多 4 个持久图片 URL |
| `HappyHorse 1.1 视频生成` | `happyhorse-1.1-t2v` 文生视频、`happyhorse-1.1-i2v` 图生视频或 `happyhorse-1.1-r2v` 参考图生视频 | `model`、`prompt`、时长、分辨率、最多 9 张参考图 |
| `Wan 2.7 Spicy 图生视频` | `wan-2.7-spicy-i2v` 图生视频 | `first_image`、`prompt`、时长、分辨率、可选音频 URL |
| `Wan 3.0 图生/参考生视频（8 合 1）` | 国内/海外标准版与 Prime I2V/R2V 八模型统一调用 | I2V 首尾帧；R2V 最多 10 图、5 视频、5 音频及可选文件/网页 URL |
| `Kling 视频生成` | Kling 文生视频、图生视频/首尾帧和 O3 参考生视频 | `model`、`prompt`、时长、比例、最多 4 张参考图 |
| `Kling 4 文生视频` | `kling-v4-t2v` | 提示词、3-30秒、720p/1080p、画幅、水印 |
| `Kling 4 首尾帧图生视频` | `kling-v4-i2v` | 首帧、可选尾帧、提示词、时长、分辨率；不发送画幅 |
| `Kling 4 Omni 全能参考视频` | `kling-v4-omni`、`zhenzhen-video-kling-v4-flash` | 原 Omni 支持主体/音色；Flash 为独立协议，图片与视频参考二选一 |
| `Kling 4 主体创建` | `kling-v4-custom-element` | 正面图加1-3张不同视角图，或单条主体视频；输出 element_id |
| `Kling 4 音色创建` | `kling-v4-custom-voice` | 音频或上游视频ID；输出 voice_id 与试听音频 |
| `Kling O3 视频编辑` | Kling O3 视频编辑 | `video_url` 或 `input_video`、`prompt`、时长 |
| `Hailuo 2.3 视频生成` | Hailuo 2.3 文生视频、图生视频和 fast 图生视频 | `model`、`prompt`、时长、分辨率、首帧图 |
| `Hailuo H3 视频生成` | Hailuo H3 国内/海外文生、首尾帧图生和多模态参考生视频 | `model`、`prompt`、5 到 15 秒、768P/2K、按模型使用图片/视频/音频 |
| `Hailuo H3 Max 视频生成（4 合 1）` | Hailuo H3 Max / Max Turbo 文生视频与首尾帧图生视频 | `model`、必填 `prompt`、5 到 15 秒、按模型选择 480P/768P 或 480p/768p、I2V 首尾帧 |
| `MiniMax-H3 多模态视频生成` | MiniMax V2 文生、首尾帧、多模态参考及音频驱动视频 | 必填 `prompt`、4 到 15 秒（驱动音频可到 60 秒）、480P/768P、固定/自适应比例、9 图/3 视频/3 参考音频/1 驱动音频 |
| `FLUX 3 视频生成与草稿增强（8 合 1）` | FLUX 3 国内/海外 T2V、I2V、V2V 与 Draft Enhance | `model`、`prompt`、5 到 20 秒、HD/FHD、最多 10 图或一个视频、`draft_cache` |
| `MiniMax H3 Context IR 提示词增强（3 合 1）` | 通过文本、首尾帧或图/视频/音频素材增强视频提示词 | `model`、`prompt`、4 到 15 秒、按模型使用比例和参考素材 |
| `MiniMax H3 OW 视频生成（3 合 1）` | MiniMax H3 OW 文生、图生和参考图生视频 | `model`、`prompt`、5/10/15 秒、480p/720p、可选参考图 |
| `MiniMax H3 OW Fast 视频生成（5 合 1）` | MiniMax H3 OW Fast 文生、图生、多图参考和音频驱动视频 | `model`、`prompt`、5/10/15 秒、480p/720p、按模型连接图片与音频 |
| `Vidu Q3 视频生成` | Vidu Q3 文生、图生、首尾帧和参考生视频 | `model`、`prompt`、时长、比例、可选参考图 |
| `Vidu Q3 短剧成片` | Vidu Q3 短剧 / 广告短片成片 | `model`、`prompt`、`script_name`、参考资产图 |
| `Vidu Q4 Preview 图生/参考视频（4 合 1）` | 国内/海外 I2V 与 R2V | 3–16 秒、540p/720p/1080p/2k/4k、I2V 单图、R2V 最多 15 图/3 音频 |
| `FLUX 3 Image 图像生成/编辑` | 文生图与最多 10 张参考图编辑 | `prompt`、`resolution`、`aspect_ratio`、`grounding`、`safety_tolerance` |
| `FLUX 3 Image / Klein 文生图与编辑（4 合 1）` | 四个独立型号，编辑最多 10 张参考图 | `model`、画幅、分辨率；Klein 原生种子、步数和格式 |
| `HY Image 3.5 Preview 图像生成/编辑` | 文生图、最多 5 图参考及精确尺寸 | 画幅、自定义宽高、1K/2K/4K、负面提示词、种子 |
| `Muse Image 图像生成/合成` | 文生图、最多 9 图参考合成 | 常用画幅；素材总计不超过 11 MiB |
| `Zhenzhen Image G 2.6 图像 / GIF` | LowPrice、Flare、Sunburst；静态生成/编辑与 GIF | 按型号显示参考图、画幅、格式及帧参数，自动保存原文件 |
| `保存 GIF / Save GIF` | 原始 GIF 另存，或 IMAGE 帧编码 | 帧率、循环、逐帧时长、本地路径与动画预览；无需 API |
| `Z-image 文生图` | `z-image-t2i` | 8 种画幅、原生种子，不接受参考图 |
| `Krea V3 图像生成/编辑` | T2I / I2I，最多 8 张参考图 | 预设/自定义尺寸、Berry/Jam、推理等级、PNG/JPEG、原生种子 |
| `Muse Video 文生/参考生视频` | 文生视频、最多 9 图构图参考 | 常用画幅；固定约 10 秒、720p、带音频 |
| `MAI Image 2.6 / Flash 生成/编辑` | 双模型文生图、单图编辑、最多 5 图合成 | `model`、`prompt`、尺寸、自动画幅、联网检索 |
| `Moss Image 图像生成/编辑` | 独立 Moss 文生图或单张参考图编辑 | 必填 `prompt`、8 种比例、可选 `image1` |
| `Hitem3D v2 单图/多图生成 3D` | 单图及正/后/左/右多视图 | `request_type`、`resolution`、`face`，输出原生 3D 文件 |
| `Hitem3D Portrait v2.1 单图/多图生成 3D` | 人像单图及 2-4 多视图 | 分辨率只支持 `1536pro`，其余参数同 Hitem3D |
| `Meshy 6 Global 文生/图生 3D` | 文字或单张参考图 | 文生风格与扩写、拓扑、多边形数量、对称、重网格、纹理、PBR 和 T 姿态 |
| `FlashVSR 480P 视频超分` | `FlashVSR_video_upscale` 单视频超分 | 480P、3 到 15 秒的 `input_video` 或 `video_url` |
| `VOSR2 4K 图片超分` | `vosr2-image-upscale` 单图片超分 | 必须连接且只提交一张 `input_image` |
| `VOSR2 2K 视频超分` | `vosr2-video-upscale` 单视频超分 | `input_video` 或 `video_url` 二选一 |
| `Topaz 视频高清修复` | `Topaz-Upscale-LowPirce` 单视频修复 | 本地 MP4 或公网直链、四档分辨率、五档修复模型 |
| `Animate 角色动作迁移` | 单角色图片 + 单动作视频迁移 | 本地图片/视频或公网 URL、分辨率、帧率、姿态与动作控制 |
| `Zhenzhen Upscaler 视频超分` | `zhenzhen-upscaler` 视频超分 | `input_video` 或 `video_url`、目标分辨率 |
| `Doubao Seed Audio 1.0 音频生成` | 异步音频生成，使用 `/v1/audio/generations` | `prompt`、可选音色 ID / 参考图 / 最多 3 段参考音频 |
| `Doubao 音色克隆 / Seed ICL 2.0 语音合成` | 训练音色和使用已训练音色朗读 | 本地/网址样本、试听文本、`speaker`、合成音频参数 |
| `Whisper 1 语音转写` | 同步语音转写，使用 `/v1/audio/transcriptions` | `audio`、`response_format` |
| `Suno 音乐生成与处理（35 合 1）` | 音乐生成、自定义模型、V6 公网音频翻唱/续写、混合、编辑、分轨、导出与分析 | `operation` 和当前操作动态显示的输入 |
| `Flow Music 音乐生成与处理（9 合 1）` | 音乐生成、歌词、上传、续写、替换、改编、分轨、音频导出和视频渲染 | `operation` 和当前操作动态显示的输入 |
| `Midjourney 图像与视频（16 合 1）` | 图片生成、融合、描述、编辑、二次操作、局部重绘和图生视频 | `operation` 和当前操作动态显示的输入 |
| `并发提交｜...` | 使用对应原节点的完整参数异步提交图片或视频任务 | 与对应原节点相同 |
| `并发接收图片（30 路）` | 接收最多 30 个图片 Future，并按输入槽位输出图片 | `future_1` ... `future_30`、`failure_mode` |
| `并发接收视频（10 路）` | 接收最多 10 个视频 Future，并按输入槽位输出视频 | `future_1` ... `future_10`、`failure_mode` |

视频生成节点输出：

| 输出 | 说明 |
| --- | --- |
| `video` | 已下载到本地的结果视频，可继续连接保存或预览节点 |
| `video_url` | API 返回的视频直链 |
| `task_id` | 远端任务 ID |
| `response` | 完整 JSON 响应文本 |

图片节点输出：

| 输出 | 说明 |
| --- | --- |
| `image` | 已下载并转换为 ComfyUI `IMAGE` 的结果，可连接预览或保存节点 |
| `image_url` | API 返回的临时图片直链 |
| `task_id` | 远端图片任务 ID |
| `response` | 完整 JSON 响应文本 |

音频节点输出：

| 输出 | 说明 |
| --- | --- |
| `audio` | 已下载并转换为 ComfyUI `AUDIO` 的结果，可连接音频保存或后续处理节点 |
| `audio_url` | API 返回的临时音频直链 |
| `audio_path` | 已下载到本地输出目录的音频文件路径 |
| `task_id` | 远端音频任务 ID |
| `response` | 完整 JSON 响应文本 |

语音转写节点输出：

| 输出 | 说明 |
| --- | --- |
| `text` | 转写文本；`srt` / `vtt` / `text` 格式会直接返回对应文本 |
| `response` | 原始响应文本；`json` / `verbose_json` 格式会格式化为 JSON 字符串 |

Suno 节点输出：

| 输出 | 说明 |
| --- | --- |
| `audio1` / `audio2` | 前两条可解码音频结果 |
| `video` | `generate-mp4` 等操作返回的视频 |
| `text` | 歌词、标签、分析结果或可读摘要 |
| `primary_url` | 第一条主要结果地址 |
| `result_urls` | 全部识别结果地址的 JSON 数组 |
| `primary_path` | 第一条已转存结果的本地路径 |
| `result_paths` | 全部已转存结果路径的 JSON 数组 |
| `task_id` | 可直接连接后续 Suno 节点 |
| `response` | 完整 JSON 响应文本 |

Midjourney 节点输出：

| 输出 | 说明 |
| --- | --- |
| `image1` ... `image4` | 最多 4 张候选图片 |
| `grid_image` | 四宫格或合成预览图 |
| `video1` ... `video4` | 最多 4 路已下载视频 |
| `text` | Describe 文本或动作返回的可读文本 |
| `primary_url` | 第一条主要结果地址 |
| `result_urls` | 全部图片、四宫格和视频地址的 JSON 数组 |
| `primary_path` | 第一条已转存结果的本地路径 |
| `result_paths` | 与 `result_urls` 对齐的本地路径 JSON 数组 |
| `task_id` | 可直接连接后续 Midjourney 节点 |
| `buttons_json` | 服务端返回的可用按钮及 custom ID |
| `response` | 完整 JSON 响应文本 |

## 安装

### ComfyUI-Manager

在 ComfyUI-Manager 的节点管理器中搜索 `ComfyUI Seedance` 或 `seedance`，点击安装并重启 ComfyUI。

也可以使用官方 Comfy CLI：

```bash
comfy node install seedance
```

### 手动安装

进入 ComfyUI 的 `custom_nodes` 目录并克隆插件：

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/T8mars/ComfyUI_Seedance.git
```

使用 ComfyUI 对应的 Python 安装依赖：

```bash
cd ComfyUI
python -m pip install -r custom_nodes/ComfyUI_Seedance/requirements.txt
```

如果你使用的是 ComfyUI 便携包，请用便携包自带的 Python 执行安装命令。安装完成后重启 ComfyUI，节点会出现在 `Seedance` 分类下。

## API Key 配置

在 [api.seedance.nz/console](https://api.seedance.nz/console) 创建 API 令牌后，任选一种方式配置。

### 方式一：配置节点

添加 `Seedance API Config` 节点：

- `base_url`: `https://api.seedance.nz`
- `api_key`: 你的 API 令牌

然后把它的 `api_config` 输出连接到生成节点。

### 方式二：环境变量

Windows CMD：

```cmd
set SEEDANCE_API_KEY=your_api_key_here
```

PowerShell：

```powershell
$env:SEEDANCE_API_KEY = "your_api_key_here"
```

macOS / Linux：

```bash
export SEEDANCE_API_KEY=your_api_key_here
```

设置后再启动 ComfyUI。

### 方式三：本地 `.env`

在插件目录下创建 `config/.env`：

```env
SEEDANCE_API_KEY=your_api_key_here
SEEDANCE_BASE_URL=https://api.seedance.nz
```

`config/.env` 已被 `.gitignore` 忽略，适合本机长期使用。

## 快速开始

1. 添加 `Seedance API Config`，填写 API key。
2. 添加一个生成节点：
   - `Seedance 文生视频 (Text to Video)`：只用文本生成视频
   - `Seedance 图生视频 (Image to Video)`：用首帧图、可选尾帧图生成视频
   - `Seedance 多模态视频 (Multimodal Video)`：混合图片、视频、音频参考
   - `Seedance 2.5 Standard 视频生成（6 合 1）`：在国内/海外文生、图生与多模态六个模型间切换
   - `HappyHorse 1.1 视频生成`：在 `happyhorse-1.1-t2v`、`happyhorse-1.1-i2v` 和 `happyhorse-1.1-r2v` 间切换
   - `Wan 2.7 Spicy 图生视频`：连接首帧图，使用 `wan-2.7-spicy-i2v`
   - `Wan 3.0 图生/参考生视频（8 合 1）`：在国内/海外标准版与 Prime I2V/R2V 间切换，按模式连接首尾帧或多模态参考素材
   - `Kling 视频生成`：在 Kling 文生、图生/首尾帧和 O3 参考生视频模型间切换
   - `Kling O3 视频编辑`：连接 `input_video` 或填写公网 MP4 `video_url`
   - `Hailuo 2.3 视频生成`：在 Hailuo 文生视频、图生视频和 fast 图生视频模型间切换
   - `Hailuo H3 视频生成`：在 H3 文生、首尾帧图生和多模态参考生视频模型间切换
   - `Vidu Q3 视频生成`：在 Vidu 文生、图生、首尾帧和参考生视频模型间切换
   - `Vidu Q3 短剧成片`：填写短剧脚本内容、`script_name`，并连接至少 1 张参考资产图
   - `Zhenzhen Video G Omni Flash`：使用 `zhenzhen-video-g-omni-flash`
   - `Zhenzhen Video G Omni Flash Lowprice（4 模式）`：使用 `zhenzhen-video-g-omni-flash-lowprice`
   - `Zhenzhen Video G Omni 1.1 Flash Lowprice（4 模式）`：使用 `zhenzhen-video-g-omni-1.1-flash-lowprice`
   - `Zhenzhen Video GK v1.5`：使用 `zhenzhen-video-gk-v15`
   - `Zhenzhen Video V3.1`：在 `zhenzhen-video-v31-fast`、`zhenzhen-video-v31-quality` 和仅文生视频的 `zhenzhen-video-v31-lite` 间切换
   - `FlashVSR 480P 视频超分`：连接一段 480P、3 到 15 秒的 `input_video`，或填写公网 `video_url`
   - `VOSR2 4K 图片超分`：连接一张 `input_image`
   - `VOSR2 2K 视频超分`：连接 `input_video`，或填写公网 `video_url`
   - `Topaz 视频高清修复`：连接 MP4 `input_video` 或填写公网直链，选择分辨率与修复模型
   - `Zhenzhen Upscaler 视频超分`：连接 `input_video` 或填写公网 MP4 `video_url`
3. 选择 `model`，设置 `seconds`、`resolution`、`ratio`。
4. 运行工作流。
5. 将 `video` 输出连接到 `SaveVideo` 或其他视频节点。

图片或视频并发生成：

1. 添加多个名称以 `并发提交｜` 开头的生成节点；它们保留对应原节点的参数和素材输入。
2. 图片提交节点连接 `并发接收图片（30 路）`，视频提交节点连接 `并发接收视频（10 路）`。
3. 将各提交节点的 `future` 按需要连接到接收节点的 `future_1`、`future_2` 等插槽。
4. 接收节点会并行等待并按插槽顺序输出。`failure_mode=raise` 会在失败时停止并指出槽位；`placeholder` 会保留其他成功槽，并在 `status_json` 中给出脱敏状态。
5. 不需要并发时继续使用原节点即可；旧工作流无需迁移。

并发接收节点按媒体类型通用，并不限制模型。示例中的 GK v1.5 只是演示用节点，可以替换或混合连接下列提交节点：

| 接收节点 | 可连接的并发提交节点 |
| --- | --- |
| `并发接收图片（30 路）` | Seedream / Dola Seedream、Qwen Image Global 2.1、Zhenzhen Image G、GK v1.5、Nano Banana、VOSR2、Midjourney 图片 |
| `并发接收视频（10 路）` | Seedance 文生/图生/多模态、Animate 动作迁移、Zhenzhen Video G/GK/V3.1、HappyHorse、Wan、Kling、Hailuo、Vidu、FlashVSR、VOSR2、Topaz、Upscaler、Midjourney 视频 |

不同原节点的输入参数和素材类型不同，所以每个原节点都有对应的 `并发提交｜...` 版本；它们输出统一的图片 Future 或视频 Future。同类型 Future 可以混接到同一个接收节点，例如 `Seedream future -> future_1`、`Image G future -> future_2`、`Nano Banana future -> future_3`。

图片生成或编辑：

1. 添加 `Seedream / Dola Seedream V5 Pro/Flash 图像生成/编辑（8 合 1）`。
2. 填写 `prompt`：Pro 为 5 到 2000 字符，Flash 为 5 到 5000 字符。
3. 选择 `model_family`：国内/海外的 V5 Pro 或 V5 Flash；旧工作流仍默认国内 Pro。
4. 不连接参考图时执行文生图；连接 `image1` 到 `image10` 中任意参考图时执行图像编辑。
5. Pro 选择 `1k`、`2k` 或 `custom`；Flash 还可选择 `1.5k`。选择 `custom` 后设置 `width` 和 `height`。
6. 将 `image` 输出连接到 `Preview Image` 或 `Save Image`。

Zhenzhen Image G 图片生成或编辑：

1. 添加 `Zhenzhen Image G 图像生成/编辑`。
2. 默认使用 `zhenzhen-image-g-v2-lowprice`；也可切换到 `zhenzhen-image-g2-t2i` 或 `zhenzhen-image-g2-i2i`。
3. Lowprice 可选择 `1k`、`2k`、`4k`，并设置 `size` 与 `n`；G-2 固定 `1k`，按需选择 `ratio`。
4. `zhenzhen-image-g2-i2i` 需要连接 1 到 10 张参考图；Lowprice 可不连接图，也可连接最多 16 张参考图。
5. 将 `image` 输出连接到 `Preview Image` 或 `Save Image`。

Zhenzhen Image G v2.5 图片生成或编辑：

1. LowPrice 路线添加独立的 `Zhenzhen Image G v2.5 LowPrice 生成/编辑`；Official 路线添加 `Zhenzhen Image G v2.5 Official 生成/编辑（2 合 1）`。
2. 不连接参考图时执行文生图；连接参考图后执行图像编辑。LowPrice 最多 15 张，Official 最多 16 张。
3. LowPrice 支持 1K/2K/4K、固定比例和可选内容检查，始终返回一张图。
4. Official 可选择 Flare 或 Sunburst、1 到 4 张输出、质量、PNG/JPEG/WebP 与背景；选择 `custom` 后填写符合约束的 `宽x高` 像素尺寸。
5. Official 编辑选择 `preserve_reference` 时不发送 `size`，用于保留参考图比例。

Zhenzhen Image GK v1.5 图片生成或编辑：

1. 添加 `Zhenzhen Image GK v1.5 图像生成/编辑`。
2. 选择 `zhenzhen-image-gk-v15` 生成图片，或选择 `zhenzhen-image-gk-v15-edit` 编辑参考图。
3. 填写提示词，选择 `size`，按需设置 `n`。
4. 编辑模式从 `image1` 开始连接 1–5 张参考图，连接后逐个展开，按槽位编号顺序提交。
5. 将 `image` 输出连接到 `Preview Image` 或 `Save Image`。

Zhenzhen Image Nano Banana 图片生成或编辑：

1. 添加 `Zhenzhen Image Nano Banana 生成/编辑`。
2. 在 Flash、NB 2、NB 2 Lite 和 NB Pro 四个模型间切换；分辨率、比例和图片数量会随模型自动调整。
3. 填写提示词；不连接参考图时执行文生图，连接 `image1` 到 `image14` 时执行图像编辑。
4. `nb-flash` 固定 1k；`nb-2` 支持 0.5k 到 4k；`nb-2-lite` 固定 1k 且 `n` 可为 1 到 4；`nb-pro` 支持 1k、2k、4k。
5. 将 `image` 输出连接到 `Preview Image` 或 `Save Image`。

音频生成：

1. 添加 `Doubao Seed Audio 1.0 音频生成`。
2. 填写 5 到 2048 字符的 `prompt`。
3. 可选填写 `speaker` 音色 ID，或连接 1 张参考图，或连接最多 3 段参考音频；三类来源互斥。
4. 建议先使用默认 `wav` 输出，最容易被 ComfyUI 解码。
5. 将 `audio` 输出连接到音频保存、预览或后续处理节点。

语音转写：

1. 添加 `Whisper 1 语音转写`。
2. 连接 ComfyUI `AUDIO` 输入，节点会自动转换为 wav 并通过 multipart 提交。
3. 选择 `response_format`，默认 `json` 会输出普通转写文本和格式化响应。
4. 将 `text` 输出连接到文本展示、字幕处理或后续提示词节点。

Suno 音乐生成与处理：

1. 添加 `Suno 音乐生成与处理（35 合 1）`，选择 `operation`。
2. 音乐生成、歌词、音效和风格标签操作直接填写当前显示的文本字段。
3. 素材导入、创建音色和参考生成可连接本地 `AUDIO` 或填写公网音频 URL；导入源音频至少 6 秒。
4. 续写、翻唱、编辑、分轨和导出可把前一个 Suno 节点的 `task_id` 直接连接过来；翻唱、双曲混合、采样和三项添加动作还需填写 `prompt`，双曲混合连接两个任务。
5. 按结果类型连接 `audio1`、`video` 或 `text`，其余结果可从 URL、路径和完整响应输出读取。

Flow Music 音乐生成与处理：

1. 添加 `Flow Music 音乐生成与处理（9 合 1）`，选择 `operation`，节点会自动收起无关控件。
2. 音乐生成至少填写 `sound_prompt` 或 `lyrics`；歌词生成填写 `prompt`。
3. 外部音频可连接本地 `AUDIO` 或填写公网 `audio_url`，上传完成后从 `clip_id` 输出连接续写、替换、改编、分轨、下载或视频操作。
4. 生成、续写、替换和 Cover 可选 `lyria-3.5`；片段替换示例默认使用已完成真实验证的 `lyria-3.5`，其他操作不会发送该字段。
5. 音频、视频、文本、分轨文件路径和新的 `clip_id` 均有独立输出。

Midjourney 图片与视频：

1. 添加 `Midjourney 图像与视频（16 合 1）`，选择 `operation`，节点会自动收起无关控件。
2. Imagine / Edits 直接填写或连接 `prompt`；Blend / Describe / Edits 可连接本地 `IMAGE` 或填写同槽公网图片 URL。
3. Upscale、Variation、Reroll、Zoom、Pan、Inpaint 和 Remix 可直接连接前一个 Midjourney 节点的 `task_id`。
4. 普通图片二次操作的 `index` 使用 1 到 4；任务复用视频的 `index` 使用 0 到 3。也可从 `buttons_json` 取得 custom ID。
5. 局部重绘先运行 Inpaint，待其到达 `MODAL` 后连接到 Modal；当前请使用已实测成功的 `region` 模式并连接 ComfyUI `MASK`。文档所述无 mask `outpaint` 目前会被上游拒绝。
6. 按动作连接图片、视频或文本输出；完整示例已覆盖参考图、任务复用视频和首尾帧视频。

示例工作流位于：

- `examples/seedance_text_to_video.json`
- `examples/seedance_image_to_video.json`
- `examples/seedance_multimodal_video.json`
- `examples/seedance-2.5-*.json`（6 份，覆盖国内/海外 T2V、I2V、Multi）
- `examples/wan-3.0-*.json`（8 份，覆盖国内/海外标准版与 Prime I2V/R2V）
- `examples/flowmusic-*.json`（9 份，所有依赖源音乐的操作均通过节点连线传递 `clip_id`）
- `examples/flux-3-video-*.json`（8 份，覆盖国内/海外 T2V、I2V、V2V、Draft Enhance）
- `examples/flux-3-image*.json`（旧节点 2 份，新 Standard/Klein 文生图与编辑各 1 份，共 6 份）
- `examples/vidu-q4-preview*.json`（4 份，国内/海外 I2V 与图片+音频 R2V）
- `examples/海螺hailuo-h3*.json`（8 份，覆盖国内/海外 H3 T2V、I2V、Multi，以及 H3 Max T2V/I2V）
- `examples/minmax-h3-context-ir-*.json`（3 份，覆盖 Text、Image、Multimodal）
- `examples/seedream-v5-pro-图像编辑和文生图.json`
- `examples/seedream-v5-pro图层拆分.json`
- `examples/seedream-v5-pro宽审核文生图.json`
- `examples/seedream-v5-pro宽审核图像编辑.json`
- `examples/seedream-v5-flash*.json`（3 份，文生图、图像编辑、图层拆分）
- `examples/dola-seedream-5.0-flash*.json`（3 份，海外文生图、图像编辑、图层拆分）
- `examples/zhenzhen-image-g2文生图.json`
- `examples/zhenzhen-image-g2图像编辑.json`
- `examples/zhenzhen-image-g-v2-lowprice文生图.json`
- `examples/zhenzhen-image-g-v2-lowprice图像编辑.json`
- `examples/zhenzhen-image-g-v2.5-*.json`（6 份，LowPrice、Flare、Sunburst 各含文生图和图像编辑）
- `examples/zhenzhen-image-gk-v15文生图.json`
- `examples/zhenzhen-image-gk-v15图像编辑.json`
- `examples/zhenzhen-image-nb-*.json`（旧节点 8 份，4 个旧模型各含文生图和图像编辑）
- `examples/zhenzhen-image-nb-2.1*.json`（2 份，独立 NB 2.1 文生图和本地图片编辑）
- `examples/zhenzhen-video-g-omni-flash文生视频.json`
- `examples/zhenzhen-video-g-omni-flash图生视频.json`
- `examples/zhenzhen-video-g-omni-flash-lowprice*.json`（4 份，覆盖文生、首帧、参考图和参考视频）
- `examples/zhenzhen-video-g-omni-1.1-flash-lowprice*.json`（4 份，覆盖文生、首帧、参考图和参考视频）
- `examples/zhenzhen-video-gk-v15文生视频.json`
- `examples/zhenzhen-video-gk-v15图生视频.json`
- `examples/zhenzhen-video-v31-fast文生视频.json`
- `examples/zhenzhen-video-v31-fast图生视频.json`
- `examples/zhenzhen-video-v31-quality文生视频.json`
- `examples/zhenzhen-video-v31-quality图生视频.json`
- `examples/zhenzhen-video-v31-lite文生视频.json`
- `examples/wan2.7图生视频宽审核.json`
- `examples/zhenzhen-video-upscaler-视频高清化.json`
- `examples/快乐马happy-horse-1.1文生视频.json`
- `examples/快乐马happy-horse-1.1图生视频.json`
- `examples/快乐马happy-horse-1.1参考生视频.json`
- `examples/seed-audio-1.0音频生成（识别图片人物）.json`
- `examples/seed-audio-1.0音频生成（语音克隆）.json`
- `examples/whisper-1语音转写.json`
- `examples/suno-*.json`（38 份，覆盖全部 35 个 operation）
- `examples/midjourney-*.json`（28 份：19 份基础示例、4 份 Niji 8 示例、5 份 V9 示例）
- `examples/vidu-q3文生视频.json`
- `examples/vidu-q3图生视频.json`
- `examples/vidu-q3首尾帧视频.json`
- `examples/海螺hailuo-2.3文生视频.json`
- `examples/海螺hailuo-2.3图生视频.json`
- `examples/海螺hailuo-2.3-fast图生视频.json`
- `examples/海螺hailuo-h3文生视频.json`
- `examples/海螺hailuo-h3图生视频首尾帧.json`
- `examples/海螺hailuo-h3多模态参考生视频.json`
- `examples/可灵kling-v3.0文生视频.json`
- `examples/可灵kling-v3.0图生视频首尾帧.json`
- `examples/可灵kling-o3参考生视频.json`
- `examples/可灵kling-o3视频编辑.json`
- `examples/并发图片2路最小验证.json`
- `examples/并发视频2路最小验证.json`
- `examples/并发图片30路示例.json`
- `examples/并发视频10路示例.json`

可以直接把 JSON 文件拖进 ComfyUI 加载。

## 模型选择

每个生成节点提供 6 个对应任务类型的模型：

| 档位 | 国内线路 | 海外线路 |
| --- | --- | --- |
| Standard | `seedance-2.0-standard-*` | `seedance-2.0-global-standard-*` |
| Fast | `seedance-2.0-fast-*` | `seedance-2.0-global-fast-*` |
| Mini | `seedance-2.0-mini-*` | `seedance-2.0-global-mini-*` |

`*` 由节点类型决定：

- `t2v`：文生视频
- `i2v`：图生视频
- `multi`：多模态视频

Seedance 2.5 使用独立的六合一节点，仅包含 Standard 国内/海外线路：

| 任务 | 国内线路 | 海外线路 |
| --- | --- | --- |
| 文生视频 | `seedance-2.5-standard-t2v` | `seedance-2.5-global-standard-t2v` |
| 图生视频 | `seedance-2.5-standard-i2v` | `seedance-2.5-global-standard-i2v` |
| 多模态视频 | `seedance-2.5-standard-multi` | `seedance-2.5-global-standard-multi` |

该节点支持 4 到 30 秒和 `480p`、`720p`、`1080p`、`2k`、`4k`、`native1080p`；选择 `-1` 时按接口要求提交 `metadata.duration=-1`。I2V 使用 1 到 2 张首尾帧图片；Multi 将图片、视频、音频统一写入 `metadata.content`。

图片节点使用独立的 `/v1/image/generations` 端点。`model_family` 决定模型族，不连接参考图时提交 t2i，连接参考图时提交 i2i：

| `model_family` | 文生图 | 图像编辑 |
| --- | --- | --- |
| `seedream-v5-pro (domestic)` | `seedream-v5-pro-t2i` | `seedream-v5-pro-i2i` |
| `dola-seedream-5.0-pro (overseas)` | `dola-seedream-5.0-pro-t2i` | `dola-seedream-5.0-pro-i2i` |
| `seedream-v5-flash (domestic)` | `seedream-v5-flash-t2i` | `seedream-v5-flash-i2i` |
| `dola-seedream-5.0-flash (overseas)` | `dola-seedream-5.0-flash-t2i` | `dola-seedream-5.0-flash-i2i` |

Qwen Image 3.0 节点使用独立的 `/v1/image/generations` 图片端点：

| 线路与版本 | 文生图 | 图像编辑 |
| --- | --- | --- |
| 国内标准版 | `qwen-image-3.0-t2i` | `qwen-image-3.0-i2i` |
| 国内 Pro | `qwen-image-3.0-pro-t2i` | `qwen-image-3.0-pro-i2i` |
| 海外标准版 | `qwen-image-3.0-global-t2i` | `qwen-image-3.0-global-i2i` |
| 海外 Pro | `qwen-image-3.0-global-pro-t2i` | `qwen-image-3.0-global-pro-i2i` |

图像编辑模型必须连接 1 到 3 张参考图。`auto` 尺寸模式不发送尺寸；`ratio` 模式发送画幅与 `1k`/`2k`；`custom_size` 模式发送 `W*H` 自定义尺寸。

Zhenzhen Image G 节点使用独立的 `/v1/image/generations` 图片端点：

| 模型 | 用途 | 限制 |
| --- | --- | --- |
| `zhenzhen-image-g2-t2i` | 文生图 | `prompt` 必填；`resolution` 固定为 `1k`；可选 `ratio` |
| `zhenzhen-image-g2-i2i` | 图像编辑 | 需要 1 到 10 张参考图；`prompt` 必填；`resolution` 固定为 `1k`；可选 `ratio` |
| `zhenzhen-image-g-v2-lowprice` | 文生图 / 图像编辑 | 默认模型；`resolution` 为 `1k` / `2k` / `4k`；顶层 `size` 支持比例或 WxH；`n` 为 1 到 10；参考图最多 16 张 |

Zhenzhen Image G v2.5 使用两个独立节点和同一图片异步端点：

| 节点 / 模型 | 用途 | 限制 |
| --- | --- | --- |
| `Zhenzhen_Image_G25_Lowprice` / `zhenzhen-image-g-v2.5-lowprice` | 文生图 / 图像编辑 | 最多 15 张参考图；`n=1`；`resolution=1k|2k|4k`；`size` 使用文档固定比例；支持 `nsfw_check` |
| `Zhenzhen_Image_G25_Official` / `zhenzhen-image-g-v2.5-flare` | 文生图 / 图像编辑 | 最多 16 张参考图；`n=1..4`；支持质量、输出格式、背景、审核等级和精确像素尺寸 |
| `Zhenzhen_Image_G25_Official` / `zhenzhen-image-g-v2.5-sunburst` | 文生图 / 图像编辑 | 与 Flare 共用 Official 参数契约，侧重精细编辑 |

Official 自定义尺寸使用 `宽x高`：宽高均为 16 的倍数且不超过 3840，长短边比例不超过 3:1，总像素为 655360 到 8294400。PNG 不发送压缩值；透明背景仅适用于 PNG/WebP。

Zhenzhen Image GK v1.5 节点使用同一个 `/v1/image/generations` 图片端点：

| 模型 | 用途 | 参数 |
| --- | --- | --- |
| `zhenzhen-image-gk-v15` | 文生图 | `prompt` 必填；`size` 为 `1:1`、`16:9`、`9:16`、`3:2` 或 `2:3`；`n` 为 1 到 10 |
| `zhenzhen-image-gk-v15-edit` | 图像编辑 | `prompt` 必填；提交 1–5 张参考图；`size` 和 `n` 使用同上 |

Zhenzhen Image Nano Banana 节点使用同一个 `/v1/image/generations` 图片端点：

| 模型 | 分辨率 | 数量 | 参考图与比例 |
| --- | --- | --- | --- |
| `zhenzhen-image-nb-flash` | 固定 `1k` | 固定 `1` | 最多 14 张；支持 `auto` 与常用比例；提示词最多 1000 字符 |
| `zhenzhen-image-nb-2` | `0.5k` / `1k` / `2k` / `4k` | 固定 `1` | 最多 14 张；支持 `1:4`、`4:1`、`1:8`、`8:1` 等扩展比例 |
| `zhenzhen-image-nb-2-lite` | 固定 `1k` | `1` 到 `4` | 最多 14 张；支持扩展比例 |
| `zhenzhen-image-nb-pro` | `1k` / `2k` / `4k` | 固定 `1` | 最多 14 张；支持常用比例 |

Zhenzhen Video 节点使用 `/v1/videos` 视频端点：

| 节点 | 模型 | 素材 |
| --- | --- | --- |
| `Zhenzhen Video G Omni Flash` | `zhenzhen-video-g-omni-flash` | 可选 `image1` / `image2` |
| `Zhenzhen Video G Omni Flash Lowprice（4 模式）` | `zhenzhen-video-g-omni-flash-lowprice` | 文生无素材；首帧使用 `image1`；参考图使用 1 或 3 张连续图片；参考视频使用本地视频或公网直链 |
| `Zhenzhen Video G Omni 1.1 Flash Lowprice（4 模式）` | `zhenzhen-video-g-omni-1.1-flash-lowprice` | 文生无素材；首帧使用 `image1`；参考图使用 1 或 3 张连续图片；参考视频使用本地视频或公网直链 |
| `Zhenzhen Video GK v1.5` | `zhenzhen-video-gk-v15` | 可选 `image1` / `image2` |
| `Zhenzhen Video V3.1` | `zhenzhen-video-v31-fast` / `zhenzhen-video-v31-quality` / `zhenzhen-video-v31-lite` | Fast 最多 3 图；Quality 最多 2 图；Lite 禁止图片 |

Whisper 节点使用同步 `/v1/audio/transcriptions` 转写端点：

| 模型 | 输入 | 输出 |
| --- | --- | --- |
| `whisper-1` | ComfyUI `AUDIO`，节点转换为 wav multipart 文件 | `text` 和原始响应 |

Suno 节点使用独立的音乐接口：

- `suno-generation` 提交到 `POST /v1/music/generations`。
- 其余操作提交到显式的 `POST /v1/music/generations/{action}`。
- 异步任务通过 `GET /v1/music/tasks/{task_id}` 查询到最终状态。
- 请求体中的 `model` 固定为 `suno`，`operation` 只用于选择 action。
- 节点按操作执行字段白名单，隐藏字段不会进入请求。
- 真实接口确认 `suno-cover-song`、`suno-mashup`、`suno-sample`、`suno-add-vocals`、`suno-add-instrumental` 和 `suno-add-stem` 在默认模式下还需要 `prompt`。

HappyHorse 节点使用同一个 `/v1/videos` 视频端点：

| 模型 | 用途 | 限制 |
| --- | --- | --- |
| `happyhorse-1.1-t2v` | 文生视频 | `prompt` 必填，`seconds` 为 3 到 15 秒，不支持 `-1` |
| `happyhorse-1.1-i2v` | 图生视频 | 必须连接 `first_image`，只使用首张图；`prompt` 可选 |
| `happyhorse-1.1-r2v` | 参考图生视频 | `first_image` 作为图1，`reference_image2` 到 `reference_image9` 作为图2到图9；至少 1 张，最多 9 张；`prompt` 可写“图1/图2” |

HappyHorse 仅支持 `720p` 和 `1080p`，`ratio` 会作为 `metadata.ratio` 传入，由 API 映射到上游 `aspectRatio`。

Wan 2.7 Spicy 节点使用 `/v1/videos` 视频端点：

| 模型 | 用途 | 限制 |
| --- | --- | --- |
| `wan-2.7-spicy-i2v` | 图生视频 | `images[0]` 必填；`seconds` 为 2 到 15 秒；`resolution` 为 `720p` 或 `1080p`；可选 `prompt` / `audio_url` / `negative_prompt` / `prompt_extend` / `seed` |

Wan 3.0 节点使用 `/v1/videos` 视频端点：

| 模型 | 用途 | 素材 |
| --- | --- | --- |
| `wan-3.0-i2v` / `wan-3.0-global-i2v` | 标准版国内/海外图生视频 | `image1` 必填首帧，`image2` 可选尾帧 |
| `wan-3.0-r2v` / `wan-3.0-global-r2v` | 标准版国内/海外参考生视频 | 最多 10 张图、5 个视频、5 段音频；可选 `file_url` 或 `link_url`，二者不可同时使用 |
| `wan-3.0-prime-i2v` / `wan-3.0-global-prime-i2v` | Prime 国内/海外高速图生视频 | `image1` 必填首帧，`image2` 可选尾帧 |
| `wan-3.0-prime-r2v` / `wan-3.0-global-prime-r2v` | Prime 国内/海外高速参考生视频 | 最多 10 张图、5 个视频、5 段音频；可选 `file_url` 或 `link_url`，二者不可同时使用 |

八个模型均支持 2 到 30 秒或 `auto`、`480P` / `720P` / `1080P`、6 种画幅、生成音频开关及原生 seed。R2V 的 `prompt` 必填；仅标准海外模型显示 `enable_thinking`，标准海外 R2V 使用文件或网页参考时会自动开启，Prime 海外模型不发送该参数。节点按所选模式动态显示有效素材槽，并提供视频并发提交版本。

Kling 视频节点使用 `/v1/videos` 视频端点：

| 模型 | 用途 | 素材 |
| --- | --- | --- |
| `kling-v3.0-std-t2v` / `kling-v3.0-pro-t2v` / `kling-v3-turbo-std-t2v` / `kling-v3-turbo-pro-t2v` / `kling-v3-4k-t2v` / `kling-o3-std-t2v` / `kling-o3-pro-t2v` / `kling-o3-4k-t2v` | 文生视频 | `prompt` 必填 |
| `kling-v3.0-std-i2v` / `kling-v3.0-pro-i2v` / `kling-v3-turbo-std-i2v` / `kling-v3-turbo-pro-i2v` / `kling-v3-4k-i2v` / `kling-o3-std-i2v` / `kling-o3-pro-i2v` / `kling-o3-4k-i2v` | 图生视频 / 首尾帧 | `image1` 必填，可选 `image2` 作为尾帧 |
| `kling-o3-std-r2v` / `kling-o3-pro-r2v` / `kling-o3-4k-r2v` | O3 参考生视频 | `image1` 到 `image4`，按连接顺序提交；当前仅 `kling-o3-4k-r2v` 已真实跑通，std/pro 提交阶段上游返回 502 |
| `kling-o3-std-edit` / `kling-o3-pro-edit` | O3 视频编辑 | 使用独立编辑节点，视频直链写入 `metadata.content[].video_url` |

Kling 普通视频支持 5 或 10 秒；`ratio` 非 `adaptive` 时透传为 `metadata.ratio`。`kling-v3.0-std-motion` / `kling-v3.0-pro-motion` / `kling-v3.0-4k-motion`、`kling-elements-advanced` 和 lip-sync 系列需要特殊结构或多步流程，当前不暴露为可用节点。

Hailuo 2.3 节点使用 `/v1/videos` 视频端点：

| 模型 | 用途 | 素材 |
| --- | --- | --- |
| `hailuo-2.3-t2v-standard` / `hailuo-2.3-t2v-pro` | 文生视频 | `prompt` 必填 |
| `hailuo-2.3-i2v-standard` / `hailuo-2.3-i2v-pro` | 图生视频 | `first_image` 作为 `images[0]` |
| `hailuo-2.3-fast-i2v` / `hailuo-2.3-fast-pro-i2v` | fast 图生视频 | `first_image` 作为 `images[0]` |

Hailuo 2.3 支持 6 或 10 秒，`1080p` 仅支持 6 秒；图生视频首帧图短边需大于 300px，宽高比需在 2:5 到 5:2 之间。文生视频会把 `ratio` 透传为 `metadata.ratio`；图生视频跟随输入图片比例。

Hailuo H3 节点使用 `/v1/videos` 视频端点：

| 模型 | 用途 | 素材 |
| --- | --- | --- |
| `hailuo-h3-t2v` / `hailuo-h3-global-t2v` | 国内/海外文生视频 | `prompt` 必填，不使用参考素材 |
| `hailuo-h3-i2v` / `hailuo-h3-global-i2v` | 国内/海外图生视频 / 首尾帧 | `image1` 必填首帧，`image2` 可选尾帧 |
| `hailuo-h3-multi` / `hailuo-h3-global-multi` | 国内/海外多模态参考生视频 | 最多 9 张图、3 个视频、3 段音频，至少连接一种素材 |

Hailuo H3 分辨率支持 `768P` 或 `2K`，时长支持 5 到 15 秒。T2V 与 Multi 会提交 `metadata.ratio`；I2V 跟随输入帧，不提交比例。Multi 的三类本地素材会自动上传，并分别映射到图片、视频和音频参考字段。

独立的 Hailuo H3 Max 节点同样使用 `/v1/videos`：

| 模型 | 用途 | 参数与素材 |
| --- | --- | --- |
| `hailuo-h3-max-t2v` | 文生视频 | `prompt` 必填；5 到 15 秒；480P/768P；必须选择固定比例 |
| `hailuo-h3-max-i2v` | 首尾帧图生视频 | `prompt` 与 `image1` 必填，`image2` 可选；5 到 15 秒；480P/768P；不发送比例 |
| `hailuo-h3-max-turbo-t2v` | Turbo 文生视频 | `prompt` 必填；5 到 15 秒；480p/768p；必须选择固定比例 |
| `hailuo-h3-max-turbo-i2v` | Turbo 首尾帧图生视频 | `prompt` 与 `image1` 必填，`image2` 可选；5 到 15 秒；480p/768p；不发送比例 |

H3 Max 与 Max Turbo 的 T2V 比例均支持 `21:9`、`16:9`、`4:3`、`1:1`、`3:4`、`9:16`。切换模型时节点会自动匹配大写或小写分辨率值；节点支持标准随机种子缓存、`skip_error` 和可选 10 路视频并发提交。

独立的 MiniMax-H3 节点使用 MiniMax V2 协议：提交 `POST /v2/video_generation`，轮询 `GET /v2/query/video_generation/{task_id}`，成功后从 `task.content.url` 下载视频。模型名固定为区分大小写的 `MiniMax-H3`。

节点要求非空提示词并支持 480P/768P。普通生成支持 4 到 15 秒，连接独立 `drive_audio` 后支持 4 到 60 秒；可组合首帧、尾帧、最多 9 张参考图、3 个参考视频（每路可设起始秒）、3 条参考音频及 1 条驱动音频。纯文生必须使用固定比例；`adaptive`/`auto` 仅在关键帧请求中可用；`api_default` 用于让参考或关键帧请求省略比例。音频控制严格区分 `lock_source`、`remix_source`、`reference_only` 与 `native`。节点同时提供 `skip_error`、仅用于 ComfyUI 缓存的标准 seed，以及 10 路视频并发提交版本。

MiniMax H3 Context IR 节点只增强视频提示词，不生成视频。节点使用 `POST /v1/video/generations` 提交、`GET /v1/video/generations/{id}` 轮询，并从 `result_text` 输出增强结果：

| 模型 | 用途 | 素材与比例 |
| --- | --- | --- |
| `minmax-h3-context-ir-text` | 纯文本增强 | `prompt` 必填；必须选择 6 种固定比例之一 |
| `minmax-h3-context-ir-image` | 首尾帧上下文增强 | `image1` 必填，`image2` 可选；不发送比例 |
| `minmax-h3-context-ir-multimodal` | 多模态上下文增强 | 最多 9 图、3 视频、3 音频；比例可省略或设为 `adaptive` |

三个模型的 `prompt` 均为 1 到 7000 字符，`seconds` 为字符串 `4` 到 `15`。多模态图片发送到顶层 `images`，视频发送到 `metadata.video_urls`，音频发送到 `metadata.audio_url`。前端会隐藏当前模型不使用的素材和比例输入。

FLUX 3 Video 节点使用 `/v1/videos` 视频端点：

| 模型组 | 用途 | 素材 |
| --- | --- | --- |
| `flux-3-video-[global-]t2v` | 国内/海外文生视频 | `prompt` 必填 |
| `flux-3-video-[global-]i2v` | 国内/海外关键帧图生视频 | `image1` 必填，最多连接 `image1` 到 `image10` |
| `flux-3-video-[global-]v2v` | 国内/海外视频编辑 | `input_video` 或 `video_url` 二选一，`prompt` 必填 |
| `flux-3-video-[global-]draft-enhance` | 国内/海外草稿增强 | 连接同线路草稿任务输出的 `draft_cache` |

八个模型均支持 5 到 20 秒、`hd` / `fhd` 与 `auto`、`21:9`、`2:1`、`16:9`、`4:3`、`1:1`、`3:4`、`9:16` 比例。开启 `draft` 的普通生成会输出可直接连接 Draft Enhance 的 `draft_cache`；`audio_mode=api_default` 和 `safety_tolerance=api_default` 时不发送对应可选字段。

MiniMax H3 OW 节点使用 `/v1/videos` 视频端点：

| 模型 | 用途 | 素材 |
| --- | --- | --- |
| `minimax-h3-ow-t2v` | 文生视频 | `prompt` 必填，不使用图片 |
| `minimax-h3-ow-i2v` | 图生视频 | `image1` 必填，`prompt` 可选 |
| `minimax-h3-ow-r2v` | 参考图生视频 | `image1` 与 `prompt` 必填 |

三个模型均支持 5、10、15 秒，分辨率为 `480p` 或 `720p`；画幅支持 `1:1`、`2:3`、`3:2`、`3:4`、`4:3`、`9:16`、`16:9`、`21:9`。

MiniMax H3 OW Fast 使用独立五合一节点和相同的视频端点：

| 模型 | 用途 | 素材 |
| --- | --- | --- |
| `minimax-h3-ow-i2v-fast` | Fast 图生视频 | 必须且只能连接 `image1`，`prompt` 可选 |
| `minimax-h3-ow-r2v-fast` | Fast 参考生视频 | `prompt` 必填，支持 `image1` 到 `image9` |
| `minimax-h3-ow-fl2va-audio-drive-fast` | Fast 首帧音频驱动视频 | 必须且只能连接 `image1` 和一段 `audio`，`prompt` 可选 |
| `minimax-h3-ow-ref2va-audio-drive-fast` | Fast 参考图音频驱动视频 | 必须且只能连接 `image1` 和一段 `audio`，`prompt` 可选 |
| `minimax-h3-ow-t2v-fast` | Fast 文生视频 | `prompt` 必填，不使用图片或音频 |

五个 Fast 模型均支持 5、10、15 秒、`480p` / `720p` 与上述 8 种画幅。前端会按模式显示 0、1 或 9 个图片插槽，并只为两种 Audio Drive 显示单个音频输入；上传后的音频 URL 以单元素数组发送到 `metadata.audio_urls`。

Vidu Q3 节点使用 `/v1/videos` 视频端点：

| 模型 | 用途 | 素材 |
| --- | --- | --- |
| `vidu-q3-pro-t2v` / `vidu-q3-turbo-t2v` / `vidu-q3-pro-fast-t2v` | 文生视频 | 仅 `prompt` |
| `vidu-q3-pro-i2v` / `vidu-q3-turbo-i2v` / `vidu-q3-pro-fast-i2v` | 图生视频 | `image1` 作为首帧图 |
| `vidu-q3-pro-start-end` / `vidu-q3-turbo-start-end` / `vidu-q3-pro-fast-start-end` | 首尾帧视频 | `image1` + `image2` |
| `vidu-q3-r2v` / `vidu-q3-mix-r2v` / `vidu-q3-ad-r2v` / `vidu-q3-drama-r2v` | 参考生视频 | `image1` 到 `image9`，按连接顺序提交；当前实测提交阶段上游返回 502 |
| `vidu-q3-drama-short-play` / `vidu-q3-ad-short-play` | 短剧成片 | 使用独立短剧节点，`prompt` 为脚本内容，`script_name` 透传为 `metadata.script_name`，并通过 `asset_image1` 到 `asset_image14` 上传参考资产；当前实测提交阶段上游返回 502 |

Vidu 普通视频节点会把 `ratio` 透传为 `metadata.ratio`；`resolution=default` 时不提交分辨率字段，使用 API 默认值。

FlashVSR 节点使用兼容视频端点：

| 模型 | 用途 | 限制 |
| --- | --- | --- |
| `FlashVSR_video_upscale` | 单视频超分 | `metadata.video_url` 必填且只能有一条；源视频必须为 480P、3 到 15 秒；可连接本地 `VIDEO` 自动上传，也可填写公网直链 |

VOSR2 使用两个独立节点和文档指定的兼容端点：

| 模型 | 端点 | 用途与限制 |
| --- | --- | --- |
| `vosr2-image-upscale` | `POST /v1/image/generations` | `images` 必填且只能有一张；输出 4K 图片 |
| `vosr2-video-upscale` | `POST /v1/video/generations` | `metadata.video_url` 必填且只能有一条；输出 2K 视频 |

Zhenzhen Upscaler 节点使用 `/v1/videos` 视频端点：

| 模型 | 用途 | 限制 |
| --- | --- | --- |
| `zhenzhen-upscaler` | 视频超分 | `metadata.content` 恰好 1 条 `video_url`；`resolution` 为 `720p`、`1080p`、`2k` 或 `4k`；可连接本地 `VIDEO` 自动上传，也可直接填写公网 MP4 直链 |

Doubao Seed Audio 节点使用独立的 `/v1/audio/generations` 异步端点，不是 `/v1/audio/speech`。成功后从 `data.result_url` 或 `data.data.content.audio_url` 读取音频直链。

建议第一次测试先用短时长、低分辨率，确认连通和输出格式后再切换高规格模型。

## 随机种子与缓存

- 所有生成与处理节点都有 `seed` 及其运行后控制选项。新节点默认使用 `randomize`，每次运行后自动换种子并重新执行。
- 选择 `fixed` 后，只要节点全部输入和上游输入都没有变化，ComfyUI 会直接复用缓存结果，不会再次提交任务。
- `increment`、`decrement` 和 `randomize` 会在运行后改变种子，因此下一次运行会产生新的执行；手动修改任一其他参数也会使缓存失效。
- 模型原生支持种子时，节点继续按该模型既有规则传递种子；没有文档种子参数的模型仅把它作为本地缓存键，不会把额外字段加入请求。
- 清空 ComfyUI 缓存或重启后，之前的缓存结果可能不再可用。旧工作流没有保存运行后控制状态时会自动使用 `randomize`，原有参数和连线不变。

## 参数说明

| 参数 | 说明 |
| --- | --- |
| `model` | 当前任务类型下的 Seedance 模型 |
| `prompt` | 提示词，最多 20480 字符 |
| `seconds` | 视频时长，4 到 15 秒；`-1` 表示由模型决定 |
| `resolution` | `480p`、`720p`、`1080p`、`2k`、`4k`、`native1080p`、`native4k` |
| `ratio` | `adaptive`、`16:9`、`4:3`、`1:1`、`3:4`、`9:16`、`21:9` |
| `generate_audio` | 是否生成配音、音效或音频 |
| `seed` | 模型原生支持时按既有规则透传；其他节点仅用于 ComfyUI 缓存判断 |
| `api_config` | 可选，连接 `Seedance API Config` 节点 |
| `skip_error` | 开启后失败时返回占位结果，而不是中断整个工作流 |

`native1080p` 和 `native4k` 仅支持 Standard 档模型，插件会在提交前校验。

`1080p`、`2k`、`4k` 属于从 720p 超分的输出档位。

图片节点参数：

| 参数 | 说明 |
| --- | --- |
| `prompt` | 必填；Pro 为 5 到 2000 字符，Flash 为 5 到 5000 字符 |
| `resolution` | Pro 支持 `1k`、`2k`、`custom`；Flash 另支持 `1.5k`；选择预设时 API 会忽略宽高 |
| `width` / `height` | 仅 `custom` 时提交，范围 240 到 8192 |
| `output_format` | `png` 或 `jpeg` |
| `model_family` | 国内/海外的 V5 Pro 或 V5 Flash；Pro 仍为默认值 |
| `image1` ... `image10` | 可选参考图；未连接时文生图，连接后图像编辑；Flash 单张上传后不超过 30 MB |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |

Seedream 图层拆分节点参数与输出：

| 参数/输出 | 说明 |
| --- | --- |
| `image` | 必填，恰好 1 张待拆分图片；节点自动上传 |
| `prompt` | 可选拆分要求，0 到 2000 字符 |
| `resolution` | `auto`、`1k`、`1.5k` 或 `2k` |
| `output_format` | `png` 或 `jpeg`；需要透明图层时建议使用 PNG |
| `model` | 国内/海外 V5 Pro 或 V5 Flash 图层拆分模型；原国内 Pro 仍为默认值 |
| `images` / `masks` | 按 API 顺序输出的 ComfyUI 列表；第 1 项为底图，后续为全部图层及其透明 MASK |
| `image_urls` / `image_count` | 完整结果 URL 数组 JSON 与实际结果数量 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |

Qwen Image 3.0 参数：

| 参数 | 说明 |
| --- | --- |
| `model` | 8 个国内 / 海外标准版与 Pro T2I/I2I 模型 |
| `prompt` | 必填，5 到 2000 字符 |
| `negative_prompt` / `prompt_extend` | 可选负面提示词与提示词扩写开关 |
| `sizing_mode` | `auto`、`ratio` 或 `custom_size`；三种请求结构互斥 |
| `resolution` / `ratio` | 仅 `ratio` 模式发送；分辨率为 `1k` 或 `2k` |
| `custom_size` | 仅 `custom_size` 模式发送，例如 `1024*1024` |
| `n` / `seed` | 图片数量 1 到 6；`seed=-1` 时不发送 seed |
| `image1` ... `image3` | 仅 I2I 使用，至少 1 张、最多 3 张 |

Zhenzhen Image G 参数：

| 参数 | 说明 |
| --- | --- |
| `model` | 默认 `zhenzhen-image-g-v2-lowprice`；也可选择两个 G-2 模型 |
| `prompt` | 必填，最多 20000 字符 |
| `resolution` | G-2 固定 `1k`；Lowprice 支持 `1k` / `2k` / `4k` |
| `ratio` | 仅 G-2 使用；`adaptive` 时不提交 |
| `size` / `custom_size` | 仅 Lowprice 使用；常用比例下拉，选择 `custom` 后可填写比例或 `WxH` |
| `n` | 仅 Lowprice 使用；1 到 10 |
| `image1` ... `image16` | G-2 图像编辑使用前 10 张且至少 1 张；Lowprice 最多 16 张且可不连接 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |

Zhenzhen Image G v2.5 参数：

| 节点 | 参数 |
| --- | --- |
| LowPrice | `prompt`、`resolution`、`size`、`nsfw_check`、`image1` ... `image15` |
| Official | `model`、`prompt`、`size` / `custom_size`、`resolution`、`quality`、`n`、`output_format`、`output_compression`、`background`、`moderation`、`image1` ... `image16` |
| 两个节点 | 可选 `api_config`、`skip_error` 与仅用于 ComfyUI 缓存控制的 `seed` |

Zhenzhen Image GK v1.5 参数：

| 参数 | 说明 |
| --- | --- |
| `model` | `zhenzhen-image-gk-v15` 或 `zhenzhen-image-gk-v15-edit` |
| `prompt` | 必填，最多 20000 字符 |
| `size` | `1:1`、`16:9`、`9:16`、`3:2` 或 `2:3` |
| `n` | 1 到 10，节点下载网关返回的主结果 |
| `image1`–`image5` | 编辑模型需要 1–5 张参考图；文生图模型不使用 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |

Zhenzhen Image Nano Banana 参数：

| 参数 | 说明 |
| --- | --- |
| `model` | `zhenzhen-image-nb-flash`、`zhenzhen-image-nb-2`、`zhenzhen-image-nb-2-lite` 或 `zhenzhen-image-nb-pro` |
| `prompt` | 必填；`nb-flash` 最多 1000 字符 |
| `resolution` | 按模型动态限制为 `0.5k`、`1k`、`2k`、`4k` 的可用子集 |
| `size` | 按模型动态限制；NB 2 / NB 2 Lite 支持扩展比例 |
| `n` | 仅 NB 2 Lite 支持 1 到 4；其余模型固定为 1 |
| `image1` ... `image14` | 可选参考图；未连接时文生图，连接后按槽位顺序提交图像编辑 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |

独立 Nano Banana 2.1 节点使用 `zhenzhen-image-nb-2.1`：`prompt` 必须为 5–5000 字符，`resolution` 为 1k/2k/4k（默认 1k），`size` 支持常用标准比例及 `auto`（默认 1:1），可连接最多 14 张参考图。每次固定输出一张，不提供或发送 `output_format`。无参考图时文生图，有参考图时编辑；保留旧 NB 节点不变，支持 30 路并发提交、`skip_error` 和标准缓存种子。

Zhenzhen Video G / GK / V3.1 参数：

| 参数 | 说明 |
| --- | --- |
| `model` | 当前节点支持的 Zhenzhen 视频模型；V3.1 节点可在 fast / quality / lite 间切换 |
| `prompt` | 必填，最多 20480 字符 |
| `seconds` | 通用节点为 4 到 15 秒，GK v1.5 为 6 到 30 秒；V3.1 固定为 8 秒 |
| `resolution` | 通用节点为 `720p` / `1080p`；V3.1 另支持 `4k` |
| `ratio` | 通用节点支持可选画幅；V3.1 仅支持 `16:9` / `9:16` |
| `negative_prompt` | 可选反向提示词，透传为 `metadata.negative_prompt` |
| `seed` | `-1` 为随机种子；非负整数透传为 `metadata.seed` |
| `image1` / `image2` / `image3` | 通用节点最多 2 图；V3.1 Fast 最多 3 图，Quality 最多 2 图，Lite 禁止图片 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |

HappyHorse 节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | `happyhorse-1.1-t2v`、`happyhorse-1.1-i2v` 或 `happyhorse-1.1-r2v` |
| `prompt` | 文生视频必填，图生视频/参考图生视频可选；r2v 可用“图1/图2”引用参考图 |
| `seconds` | 3 到 15 秒，不支持 `-1` |
| `resolution` | `720p` 或 `1080p` |
| `ratio` | 画幅比例，透传为 `metadata.ratio` |
| `first_image` | `happyhorse-1.1-i2v` 必填；`happyhorse-1.1-r2v` 中作为图1 |
| `reference_image2` ... `reference_image9` | 仅 `happyhorse-1.1-r2v` 使用，可选参考图2到图9 |

Wan 2.7 Spicy 节点参数：

| 参数 | 说明 |
| --- | --- |
| `first_image` | 必填首帧图，作为 `images[0]` 提交 |
| `prompt` | 可选提示词，最多 20480 字符 |
| `seconds` | 2 到 15 秒 |
| `resolution` | `720p` 或 `1080p` |
| `negative_prompt` | 可选反向提示词，透传为 `metadata.negative_prompt` |
| `audio_url` | 可选公网音频 URL，透传为 `metadata.audio_url` |
| `prompt_extend` | 可选提示词扩展开关，透传为 `metadata.prompt_extend` |
| `seed` | `-1` 为随机种子；非负整数透传为 `metadata.seed` |

Wan 3.0 节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | 国内/海外标准版与 Prime `wan-3.0` I2V/R2V 八模型 |
| `prompt` | I2V 可选；R2V 必填，最多 20000 字符 |
| `seconds` | `auto` 或 2 到 30 秒 |
| `resolution` | `480P`、`720P` 或 `1080P` |
| `ratio` | `adaptive`、`16:9`、`4:3`、`1:1`、`3:4` 或 `9:16` |
| `generate_audio` | 是否生成音频 |
| `enable_thinking` | 仅标准海外模型使用；标准海外 R2V 使用文件/网页参考时自动开启，Prime 不发送该参数 |
| `image1` / `image2` | I2V 首帧必填、尾帧可选；R2V 中作为参考图1和图2 |
| `image3` ... `image10` | 仅 R2V 使用的其余参考图 |
| `video1` ... `video5` | 仅 R2V 使用的参考视频 |
| `audio1` ... `audio5` | 仅 R2V 使用的参考音频 |
| `file_url` / `link_url` | 仅 R2V 使用的可选文件或网页参考，二选一 |
| `seed` | 0 到 2147483647 的原生随机种子，支持 ComfyUI 生成后控制 |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |

Kling 视频节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | Kling 文生视频、图生视频/首尾帧或 O3 参考生视频模型 |
| `prompt` | 文生视频和参考生视频必填；图生视频可选 |
| `seconds` | 5 或 10 秒 |
| `ratio` | 画幅比例，非 `adaptive` 时透传为 `metadata.ratio` |
| `negative_prompt` | 可选反向提示词，透传为 `metadata.negative_prompt` |
| `image1` | 图生视频首帧；参考生视频图1 |
| `image2` | 图生视频可选尾帧；参考生视频图2 |
| `image3` ... `image4` | O3 参考生视频可选参考图 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |

Kling O3 视频编辑节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | `kling-o3-std-edit` 或 `kling-o3-pro-edit` |
| `video_url` | 可选公网 MP4 直链；连接 `input_video` 时可留空 |
| `input_video` | 可选 ComfyUI `VIDEO` 输入；节点会上传后写入 `metadata.content[0].video_url` |
| `prompt` | 必填编辑提示词 |
| `seconds` | 5 或 10 秒 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |

Hailuo 2.3 节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | Hailuo 2.3 文生视频、图生视频或 fast 图生视频模型 |
| `prompt` | 文生视频必填；图生视频可选，最多 2000 字符 |
| `seconds` | 6 或 10 秒 |
| `resolution` | `768p` 或 `1080p`；`1080p` 仅支持 6 秒 |
| `ratio` | 仅文生视频使用，非 `adaptive` 时透传为 `metadata.ratio` |
| `first_image` | 图生视频 / fast 图生视频必填首帧图，作为 `images[0]` 提交 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |

Seedance 2.5 Standard 节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | 六个 Seedance 2.5 Standard 国内/海外 T2V、I2V、Multi 模型 |
| `prompt` | T2V 与 Multi 必填；I2V 可选，最多 20480 字符 |
| `seconds` | 4 到 30 秒；`-1` 由模型智能选择时长 |
| `resolution` | `480p`、`720p`、`1080p`、`2k`、`4k`、`native1080p` |
| `ratio` | `adaptive`、`16:9`、`4:3`、`1:1`、`3:4`、`9:16`、`21:9` |
| `image1` / `image2` | I2V 的必填首帧和可选尾帧；Multi 的参考图片 1、2 |
| `image3` ... `image30` | Multi 可选参考图片 |
| `video1` ... `video10` | Multi 可选参考视频 |
| `audio1` ... `audio10` | Multi 可选参考音频 |
| `generate_audio` | 是否生成配音或音效 |
| `seed` | `-1` 为随机；非负整数作为固定 seed 提交 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API Key |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |

Hailuo H3 节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | Hailuo H3 国内/海外 T2V、I2V 或 Multi 六个模型 |
| `prompt` | T2V 与 Multi 必填；I2V 可选，最多 20480 字符 |
| `seconds` | 5 到 15 秒 |
| `resolution` | `768P` 或 `2K` |
| `ratio` | T2V 与 Multi 使用，支持 `adaptive`；I2V 不提交 |
| `image1` / `image2` | I2V 的必填首帧和可选尾帧；Multi 的参考图 1、2 |
| `image3` ... `image9` | Multi 可选参考图 |
| `video1` ... `video3` | Multi 可选参考视频 |
| `audio1` ... `audio3` | Multi 可选参考音频 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |

MiniMax H3 Context IR 节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | Text、Image 或 Multimodal 三个提示词增强模型 |
| `prompt` | 待增强的视频提示词，1 到 7000 字符 |
| `seconds` | 目标视频时长，`4` 到 `15` 秒 |
| `ratio` | Text 必须使用固定比例；Multimodal 可使用固定比例、`adaptive` 或 `api_default`；Image 不提交 |
| `image1` / `image2` | Image 的必填首帧和可选尾帧；Multimodal 的前两张参考图 |
| `image3` ... `image9` | 仅 Multimodal 使用的可选参考图 |
| `video1` ... `video3` | 仅 Multimodal 使用的可选参考视频 |
| `audio1` ... `audio3` | 仅 Multimodal 使用的可选参考音频 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回空提示词和错误响应，不中断工作流 |
| `seed` | 仅用于 ComfyUI 缓存控制，不发送给 Context IR API |

FLUX 3 Video 节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | FLUX 3 国内/海外 T2V、I2V、V2V 或 Draft Enhance 八个模型 |
| `prompt` | T2V、I2V、V2V 必填；Draft Enhance 不使用 |
| `seconds` | 5 到 20 秒 |
| `resolution` | `hd` 或 `fhd` |
| `ratio` | `auto`、`21:9`、`2:1`、`16:9`、`4:3`、`1:1`、`3:4`、`9:16` |
| `draft` | 普通生成开启后请求可复用草稿缓存 |
| `audio_mode` | 使用接口默认值、开启或关闭生成音频 |
| `safety_tolerance` | 使用接口默认值，或发送 0 到 4 |
| `image1` ... `image10` | I2V 关键帧，`image1` 必填，按插槽顺序提交 |
| `input_video` / `video_url` | V2V 本地视频或公网 MP4 直链 |
| `draft_cache` | Draft Enhance 必填，可直接连接前一个草稿节点的同名输出 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |

MiniMax H3 OW Fast 节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | 五个 MiniMax H3 OW Fast 文生、图生、参考生或音频驱动模型之一 |
| `prompt` | T2V/R2V Fast 必填；I2V 与 Audio Drive Fast 可选，最多 20480 字符 |
| `seconds` | `5`、`10` 或 `15` 秒 |
| `resolution` | `480p` 或 `720p` |
| `ratio` | `1:1`、`2:3`、`3:2`、`3:4`、`4:3`、`9:16`、`16:9`、`21:9` |
| `image1` | I2V 和两种 Audio Drive 必须且只能使用这一张图；R2V 的第 1 张参考图 |
| `image2` ... `image9` | 仅 R2V Fast 使用的可选参考图 |
| `audio` | 仅两种 Audio Drive Fast 使用且必填，只接受一段本地音频 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |

### 独立保存 GIF

在 `Seedance` 分类搜索 **保存 GIF / Save GIF**（注册名 `Seedance_Save_GIF`）。这是本地输出工具，不需要 API Key，也不发起生成请求；输出 `gif_path` 和实际保存的 `durations_json`。

- **原样另存**：把 G 2.6 的 `local_path` 接到保存节点的 `source_path`，`source_mode` 选 `auto` 或 `original`。可同时连接 `image` 到 `images`；自动模式优先原文件，直接复制字节，不重新编码，也不修改帧时长或循环信息。帧率和循环控件在此模式不生效。
- **帧编码**：连接 `IMAGE` 批次到 `images`，选择 `frames`，设置 `fps` 和 `loop`（0 为无限循环）。可选接入逐帧毫秒 `durations_json`，优先于帧率；支持普通数组和 G 2.6 的嵌套数组。GIF 时长按格式限制量化到 10ms。
- `filename_prefix` 为 ComfyUI 输出目录内的相对文件名前缀，默认 `seedance/saved_gif`；每次实际保存生成独立 `.gif`，不覆盖已有文件。节点下方可播放并下载结果。

G 2.6 原节点仍会自动保存；独立保存节点用于另存一份或编码处理后的帧。并发接收节点只输出 IMAGE 帧，因此并发示例的独立保存使用所选帧率重新编码，不声称自动继承原始时长；LowPrice 帧率可按实际结果调整。要完整保留原始 GIF，请使用原文件路径。

本地示例：[两张图片合并为动画帧，再保存 GIF](examples/保存GIF_本地图像帧.json)。此示例完全不需要 API 配置。

### Image G 2.6、Krea V3 与 Z-image

三个新节点均使用异步图像接口，保留 `skip_error`、Fixed/Randomize 种子控制和现有 30 路图片并发。G 2.6 的种子只控制本地缓存；Krea 与 Z-image 将非负种子传给 API，`-1` 省略上游种子。

| 型号 | 支持与限制 |
| --- | --- |
| `zhenzhen-image-g-v2.6-lowprice` | 静态图支持 0-16 张有序参考图、1k/2k/4k、PNG/JPEG/WebP、全部质量档位，一次一个结果；可选 `version=flare/sunburst`，`api_default` 省略。GIF 仅文生，发送 `output_format=gif`、`size=auto`，不发送帧参数；实际尺寸与帧数由上游决定。 |
| `zhenzhen-image-g-v2.6-flare` / `sunburst` | 静态图支持 0-16 图、1k/2k/4k、PNG/JPEG/WebP、1-4 个结果、质量与可选复杂度。蒙版 URL 与标注 URL 二选一，必须与第一张参考图对齐。GIF 仅文生，2-16 帧；单帧尺寸为 auto、预设像素或 custom，时长至少 20ms 且以 10ms 递增。节点校验文档规定的整张拼图边长、面积和比例限制。 |
| `krea-v3-t2i` / `i2i` | 文生图/1-8 图编辑；每张参考图不超过 30MB。常用比例预设或自定义宽高，每边 256-4096，总像素不超过 4,220,000。使用 `metadata.model_variant=berry/jam`、`reasoning_level=low/medium`，支持 PNG/JPEG、负面提示词和原生种子。 |
| `z-image-t2i` | 文生图，8 种画幅和原生种子；不传参考图、分辨率、输出格式或批量参数。 |

G 2.6 在 `filename_prefix` 指定的 ComfyUI 输出子目录自动保存下载的原始文件。GIF 不转成 PNG、不丢帧或修改时长；`image` 输出所有帧，`local_path`、`urls_json`、`paths_json`、`durations_json` 保留本地路径及每个结果的帧时长。三个 GIF 示例另接独立 `保存 GIF` 节点，通过原文件路径无损另存；不要用会将动画拆成静态帧的 `SaveImage` 代替。并发接收节点同样保留 GIF 预览。GIF 模式若收到静态结果会明确报错。当前节点提供静态图片与 GIF，不开放 SVG。

示例工作流：

| 型号 | 文生图 | 编辑 | GIF |
| --- | --- | --- | --- |
| G 2.6 LowPrice | [打开](examples/zhenzhen-image-g-v2.6-lowprice文生图.json) | [打开](examples/zhenzhen-image-g-v2.6-lowprice图像编辑.json) | [打开](examples/zhenzhen-image-g-v2.6-lowpriceGIF动画.json) |
| G 2.6 Flare | [打开](examples/zhenzhen-image-g-v2.6-flare文生图.json) | [打开](examples/zhenzhen-image-g-v2.6-flare图像编辑.json) | [打开](examples/zhenzhen-image-g-v2.6-flareGIF动画.json) |
| G 2.6 Sunburst | [打开](examples/zhenzhen-image-g-v2.6-sunburst文生图.json) | [打开](examples/zhenzhen-image-g-v2.6-sunburst图像编辑.json) | [打开](examples/zhenzhen-image-g-v2.6-sunburstGIF动画.json) |
| Krea V3 | [打开](examples/krea-v3-t2i文生图.json) | [打开](examples/krea-v3-i2i图像编辑.json) | 不支持 |
| Z-image | [打开](examples/z-image-t2i文生图.json) | 不支持 | 不支持 |

并发示例：[G 2.6 三模型 GIF 并发生成、保存与预览](examples/G26GIF三模型并发.json)。

LowPrice 高清示例：[2k / Flare](examples/zhenzhen-image-g-v2.6-lowprice2K文生图.json)、[4k / Sunburst](examples/zhenzhen-image-g-v2.6-lowprice4K文生图.json)。新版实际请求分别返回 2048×2048、2880×2880 PNG；新版自动画幅 GIF 返回 9 帧、439×388。档位不保证固定边长。

实际验证：LowPrice GIF 返回 9 帧、412×411、每帧 140ms；Flare 与 Sunburst 返回 2 帧、512×512、每帧 200ms，原始 GIF 均已下载并校验。三个静态双图编辑结果、两种 Krea 256×256 结果和 Z-image 1024×1024 结果也均已下载解码。以上是实际测试配置，不代表每个可选参数组合都已真实调用。

### Seedance 2.5 样片转成片

这不是普通视频超分：先在原 `Seedance_2_5_Video` 节点开启 `draft`，生成 480p 样片，再把第三个输出 `task_id` 接入新节点 `Seedance_2_5_Draft_To_Video` 的 `draft_task_id`。独立新节点包含 `seedance-2.5-standard-draft-to-video` 和 `seedance-2.5-global-standard-draft-to-video`，目标为接口规定的 `native1080p`，不提供无效的任意分辨率、时长和提示词控件。契约依据 [最新 API 文档](https://api.seedance.nz/docs/llms.txt)。

- 必须是自己账号下、同区域、7 天内已完成的样片。普通 480p 任务、视频 URL、本地视频路径不等于样片 ID。
- 原节点六个型号都可以开启样片模式，输出强制为 480p；开关关闭或旧工作流未保存该新控件时，保留原分辨率和请求行为。所有原插槽和控件序列前缀不变。
- 成片继承样片的提示词、素材、比例和时长。新节点只发送模型及 `metadata.draft_task_id/output_format/return_last_frame`；不发送 prompt、seconds、images、content 或缓存 seed。
- 支持 MP4/MOV 请求与对应本地扩展名、标准 Fixed/Randomize 缓存控件、默认关闭的 `skip_error`，以及独立并发提交版本。原有视频下载的默认 MP4 行为不变。
- 想先审片时，先只运行样片节点；确认后用该 ID 运行成片节点。连线示例则会在同一次执行中依次生成两步。

示例：[国内已有样片转高清](examples/seedance-2.5-standard-draft-to-video样片转高清.json)、[海外已有样片转高清](examples/seedance-2.5-global-standard-draft-to-video样片转高清.json)、[国内连续两步](examples/seedance-2.5-standard-draft-to-video样片成片连线.json)、[海外连续两步](examples/seedance-2.5-global-standard-draft-to-video样片成片连线.json)。独立示例需要填写真实样片 ID，文件中不保存真实任务信息。

实测与复核（2026-11-11）：海外 4 秒样片为 854×480、97 帧，转成片成功下载 MOV，1,833,024 字节，1920×1080、97 帧。国内重新创建一条使用默认生成音频、未发送固定原生种子的 4 秒样片，得到 854×480、97 帧、1,421,320 字节 MP4；通过原节点默认 `output_format=mp4`、`return_last_frame=false` 升级成功，得到 1920×1080、97 帧、1,696,104 字节 MP4，并完成全帧解码。ComfyUI 原生 SaveVideo 另存后的文件也完整解码为 1920×1080、97 帧，含一条音轨。节点没有为这次成功修改接口地址、任务 ID 类型或增加额外请求参数，国内型号并非不可用。

此前另一条关闭音频且 seed=17 的国内样片，多次升级及直接发送仅含 model、metadata.draft_task_id 的最小请求均返回 `1010 / Service unavailable`。已核实请求中的样片 ID、账号、区域、已完成状态和 draft 标记均正确。但新旧样片还存在音频、原生种子及任务本身等差异，不能据此断言静音不支持，亦不能仅凭 1010 确认服务故障。该失败个案保留，未在客户端擅自禁止静音或绕过区域校验；不自动重放不确定的创建请求。

### Seedream / Dola 5.5

两个新节点与旧版 Pro/Flash 生成、分层节点独立，旧工作流无需迁移。调用 `POST /v1/image/generations` 与 `GET /v1/image/generations/{task_id}`，国内和海外模型按各自原始名称提交。

| 节点 | 型号 | 示例 |
| --- | --- | --- |
| `Seedream_5_5_Image` | `seedream-v5.5-t2i` / `seedream-v5.5-i2i` | [文生图](examples/seedream-v5.5-t2i文生图.json)、[编辑](examples/seedream-v5.5-i2i图像编辑.json)、[透明 PNG](examples/Seedream55透明PNG.json) |
| 同上 | `dola-seedream-5.5-t2i` / `dola-seedream-5.5-i2i` | [文生图](examples/dola-seedream-5.5-t2i文生图.json)、[编辑](examples/dola-seedream-5.5-i2i图像编辑.json) |
| `Seedream_5_5_Layer_Decomposition` | `seedream-v5.5-layer-decomposition` / `dola-seedream-5.5-layer-decomposition` | [国内分层](examples/seedream-v5.5-layer-decomposition图像分层.json)、[海外分层](examples/dola-seedream-5.5-layer-decomposition图像分层.json) |

- 普通生成/编辑提示词 5-5000 字符；T2I 不接图片，I2I 接 1-10 张，每个插槽一张、编码后最多 30 MiB。输入和输出 PNG 的透明通道均保留，不会悄悄转成 RGB。
- 分辨率支持 1k/1.5k/2k；custom 仅发送宽高，范围 240-11520，总像素 921,600-8,294,400，比例 1:16-16:1。预设分辨率不会附带隐藏的宽高值。
- `background=auto/transparent/opaque` 仅用于生成/编辑；transparent 必须选 PNG。另有 watermark 和最多 64 字符的可选 safety_identifier。ComfyUI seed 仅控制缓存，不发送给接口。
- 分层只接一张源图，可选 0-2000 字符提示词，分辨率 auto/1k/1.5k/2k，支持 max_images=2-100 和 text_recognition。max_images 包含底图，是请求上限，不是固定返回数量。
- 分层输出 IMAGE/MASK 列表、全部 URL、实际数量、任务 ID、响应、本地路径列表和 layers_json。每层独立保存且不强行拼成同尺寸批次；示例通过 JoinImageWithAlpha 与 SaveImage 保存全部带透明通道的图层。可选元数据缺失时不虚构文字或定位框。
- 普通图像节点有并发提交版本，RGBA 能通过图片接收节点继续保存；分层节点有多个列表输出，不塞进只接收单个 IMAGE 的通用接收器。开启 skip_error 时保留完整类型与输出数量约定。

六个型号已真实验证：国内/海外文生 PNG 分别为 1248×832、1184×880，均含透明像素；编辑返回可解码 JPEG。两次分层各返回两张图，底图和透明图层的尺寸不同，完整图片、蒙版、文件及元数据均保留。2-100 边界及 100 项列表完整性另做离线测试，不等同于真实请求 100 张。

### Tripo 3D

六组节点位于 `Seedance/3D/Tripo`，使用 `POST /v1/3d/generations` 和 `GET /v1/3d/generations/{task_id}`，依据 [LLMS 文档](https://api.seedance.nz/docs/llms.txt)。

| 节点 | 模型与输入 | 示例 |
| --- | --- | --- |
| `Tripo_Generate` | H v3.1/v3.0/v2.5、P2/P1，各含文字、单图、多视图，共 15 个型号 | [文生](examples/tripo-p-p1-text-to-3d示例.json)、[单图](examples/tripo-h-v3.1-image-to-3d示例.json)、[多视图](examples/tripo-h-v3.1-multiview-to-3d示例.json) |
| `Tripo_Texture` | v3.0/v2.5 重新贴图，输入模型直链及文字、单图或四视图 | [文字](examples/tripo-texture-v3.0示例.json)、[单图](examples/Tripo贴图单图.json)、[四视图](examples/Tripo贴图四视图.json) |
| `Tripo_Retopology` | v2/v1 重拓扑；v1 必须填写大于 0 的面数，v2 可省略 | [v2](examples/tripo-retopology-v2示例.json)、[v1](examples/tripo-retopology-v1示例.json) |
| `Tripo_Mesh` | segment-v1/v2、smartsegment、complete | [分割](examples/tripo-mesh-segment-v1示例.json)、[图片智能分割](examples/tripo-mesh-smartsegment示例.json)、[模型智能分割](examples/Tripo智能分割模型输入.json)、[补全](examples/tripo-mesh-complete示例.json) |
| `Tripo_Convert` | GLTF/FBX/USDZ/OBJ/STL/3MF 转换 | [转换](examples/tripo-convert示例.json) |
| `Tripo_Splat` | 单图转 `.splat`，返回已保存的本地文件路径 | [Splat](examples/tripo-image-to-splat示例.json) |

- 多视图必须连续连接 2-4 张，顺序为 **正、左、后、右**，与 Hitem 的正、后、左、右不同。每路只能输入一张图，编码后不超过 20 MiB。多视图任务复用模式使用 `multiview_task_id`，不可同时连接图片。
- 工具节点的 `model_url` 使用公网模型文件直链，可连接前一节点的同名输出，不是任务 ID。源模型支持 GLB/GLTF/FBX/OBJ/STL，最多 150 MB；智能分割的模型模式仅接受 GLB。示例中的 `example.com` 是占位地址，使用前换成自己的直链；补全示例已连接分割节点，避免手动复制 ID。结果 URL 约 24 小时后可能失效，已保存的本地文件不会因此消失，但后续工具仍需有效公网直链。
- `task_id` 是平台任务 ID；`tripo_task_id` 是上游 Tripo ID。补全的 `tripo_segment_task_id` 必须连接分割的 `tripo_task_id`。参见[生成、分割、补全连续工作流](examples/Tripo生成分割补全连线.json)。
- `part_names_json` 从下载后 GLB 的 `nodes[].name` 提取，可接入工具的 `part_names`；也可填写 JSON 字符串数组或逗号分隔名称。名称区分大小写、不可重复或包含逗号，连接后最多 1024 字符；留空处理全部部件。选择不存在的名称会导致整个任务失败。
- `api_default` 表示不发送可选参数；`face_limit=0`、`texture_size=0` 和原生种子 `-1` 同样表示省略。`model_seed`/`texture_seed`/`image_seed` 是接口原生种子；独立的 `seed` 仅控制 ComfyUI 缓存，支持 Fixed/Randomize 等，不混入 API 请求。
- 输出按 `files[].name/type` 识别，不猜 URL 后缀；实测 `result_url` 可能使用不同的镜像地址，以 `modelUrl` 角色为准。主模型和附图均下载，原始格式及文件列表保留，ZIP 不会改名冒充 GLB。GLB 原生输出可连接新版 ComfyUI 的预览/保存节点；转换的其他格式和 Splat 应交给支持对应格式的工具，不能当 GLB 保存。
- `compress=geometry` 仅在文档支持的型号显示，默认关闭。输出仍是 GLB，但需要支持 Meshopt 的查看器；本次未创建压缩任务，也不宣称所有查看器可预览。`skip_error` 默认关闭，开启后采用现有错误跳过约定。

[全部 Tripo 示例及其他工作流](examples)。本轮只创建三个代表性真实任务：生成结果 1,762,028 字节/1 个网格；分割结果 2,790,512 字节/8 个网格；指定单部件补全结果 2,258,572 字节/8 个网格。其余型号按文档进行离线参数与工作流验证，不等同于全部型号实测。

### Hitem3D 与 Meshy 6

三个节点位于 `Seedance/3D`。接口均为 `POST /v1/3d/generations` 和 `GET /v1/3d/generations/{task_id}`；图生路径自动上传本地图片，不需要提示词，Meshy 文生路径使用提示词且不接图片。它们不复用混元的 `face_count`、`generate_type` 或多视图顺序。

| 节点 | 型号与参数 |
| --- | --- |
| `Hitem3D_V2` | `hitem3d-v2-image-to-3d`、`hitem3d-v2-multi-image-to-3d`；`request_type=mesh/both`；`resolution=1536/1536pro`；`face=100000..2000000`，默认 1000000。 |
| `Hitem3D_Portrait_V2_1` | `hitem3d-portrait-v2.1-image-to-3d`、`hitem3d-portrait-v2.1-multi-image-to-3d`；只支持 `1536pro`，其余参数同上。 |
| `Meshy_6_Global` | 默认 `meshy-6-global-image-to-3d`，恰好一张图片；另含 `meshy-6-global-text-to-3d`，提示词 1-600 字符、`art_style=realistic/sculpture`、`enable_prompt_expansion`。两者均支持拓扑、100-300000 目标多边形、对称、重网格、PBR、T 姿态；`should_texture` 仅用于图生。 |

单图型号必须且只能连接 `image1`。Hitem 多图型号必须连续连接 2-4 张，固定为 `image1` 正、`image2` 后、`image3` 左、`image4` 右；每路只能输入一张图片，不可把批次悄悄当作第一张。所有素材先完成数量、形状与编码检查，再开始上传。

Meshy 的 `api_default` 表示不发送相应可选参数；`target_polycount=0` 同样表示使用接口默认，不会把 0 发给上游。`true/false` 会转成 JSON 布尔值，显式 false 不会被遗漏。文生默认 realistic、关闭提示词扩写；切换型号仅显示适用控件，不删除已连接插槽，文生时若仍接图片会明确要求断开。

新节点返回原生 `FILE_3D`，需要支持该类型的新版 ComfyUI。可以连接 `Preview3D` 或 `SaveGLB`（界面显示“Save 3D Model”）；模型下载时优先选择 GLB，并检查文件头、长度和 JSON。ZIP 内的 GLB 会安全提取，不会把压缩包改个后缀冒充 GLB。源文件 URL、本地路径、任务 ID 和完整响应另有独立输出。种子仅用于 ComfyUI 缓存，不发送给这些 3D 模型；Fixed 在输入不变时复用缓存。

六份空密钥示例已连接原生 3D 预览与保存，图生示例另有图片加载：

- Hitem3D v2：[单图](examples/hitem3d-v2-image-to-3d图生3D.json)、[正后双图](examples/hitem3d-v2-multi-image-to-3d多图生3D.json)。
- Hitem3D Portrait v2.1：[单图](examples/hitem3d-portrait-v2.1-image-to-3d图生3D.json)、[正后双图](examples/hitem3d-portrait-v2.1-multi-image-to-3d多图生3D.json)。
- Meshy 6 Global：[图生 3D](examples/meshy-6-global-image-to-3d图生3D.json)、[文生 3D](examples/meshy-6-global-text-to-3d文生3D.json)。

实测记录（2026-11-05）：四个 Hitem 型号均使用 `face=100000`；单图测试 `mesh`，多图测试正后双图加 `both`。四份 GLB 均包含实际网格，多图结果分别包含两张纹理。Meshy 使用 100 的目标多边形数量、三角拓扑、重网格开启、纹理/PBR 关闭，下载得到有效 GLB。Hitem 带纹理多图任务本轮约 18-20 分钟，应等待接口终态，不要因长时间 processing 而重复提交。测试输出与真实任务信息未写入示例。

### HY Preview、Muse 与 FLUX 新型号

四类新节点独立注册，不替换旧节点。参考图直接连接 ComfyUI `LoadImage`，每路只能连接一张图片；未接图时 HY、Muse 使用文本生成。图片按插槽顺序上传，数量或编码大小超限时会在上传前报错，不会静默截断。

| 节点 | 支持范围 |
| --- | --- |
| `HY_Image_3_5_Preview` | `zhenzhen-image-hy-v3.5-preview`；0-5 图；`resolution=1K/2K/4K`；`size` 选常用比例或 `custom`；自定义每边 256-8192、总像素不超过 8,294,400。16 的倍数只是建议，不强制。 |
| `Muse_Image` | `zhenzhen-image-muse`；0-9 图、合计不超过 11 MiB；`auto`、1:1、16:9、9:16、4:3、3:4、3:2、2:3；图片分辨率和格式由模型决定。 |
| `Muse_Video` | `zhenzhen-video-muse`；0-9 图、合计不超过 11 MiB；画幅同 Muse Image。固定约 10 秒、720p、带音频。参考图是构图参考，不保证成为精确首帧。 |
| `Flux_3_Image_Variants` | `flux-3-image-t2i`、`flux-3-image-i2i`、`flux-3-image-klein-t2i`、`flux-3-image-klein-i2i`。T2I 不接受图片，I2I 必须连接 1-10 图，编码后单图不超过 10 MB。 |

HY 的 `custom` 会发送成对的 `width/height`；非自定义模式不发送隐藏的宽高值。HY 的 `seed=0` 表示上游随机。Muse 没有上游种子，节点中的种子仅用于 ComfyUI 缓存；Fixed 且输入不变时复用缓存。

FLUX 四型号支持 `768sq/1k/1.5k/2k/4k` 和原有 15 种比例加 `auto`。标准版显示 `grounding`，Klein 显示 `steps`、`output_format`；安全容忍度均为 0-4。`steps=0`、`output_format=api_default` 表示不发送该字段，使用接口默认。Klein 种子范围 0-2147483647；标准版种子仅控制缓存。四个新型号不发送 `n`，不套用旧 `flux-3-image` 的请求体。

新增工作流（API Key 均为空）：

- HY：[文生图](examples/HY35Preview文生图.json)、[双图编辑](examples/HY35Preview多图编辑.json)、[自定义尺寸](examples/HY35Preview自定义尺寸.json)。
- Muse 图像：[文本生成](examples/MuseImage文本生成.json)、[双图参考](examples/MuseImage多图参考.json)。
- Muse 视频：[文本生成](examples/MuseVideo文本生成.json)、[双图参考](examples/MuseVideo多图参考.json)。
- FLUX 标准：[文生图](examples/flux-3-image-t2i文生图.json)、[图像编辑](examples/flux-3-image-i2i图像编辑.json)。
- FLUX Klein：[文生图](examples/flux-3-image-klein-t2i文生图.json)、[图像编辑](examples/flux-3-image-klein-i2i图像编辑.json)。

真实验证（2026-11-01）：HY 文生图为 1024×1024，双图自定义尺寸为 1280×720；Muse 文生图为 1600×1600、双图参考为 1920×1280；四个 FLUX 型号均返回 768×768 图片。Muse 文本/双图视频均为 10 秒、1280×720、H.264/AAC，并完成全片解码。Motion 标准版为 15 秒、1280×720、H.264/AAC。没有把任务提交成功等同于下载成功。

下面的参数表仍描述兼容保留的旧 `Flux_3_Image` 节点：

| 参数 | 说明 |
| --- | --- |
| `prompt` | 必填；可直接填写或连接文本节点 |
| `image1` ... `image10` | 可选参考图片，每个插槽一张，按插槽顺序上传 |
| `resolution` | `768sq` / `1k` / `1.5k` / `2k` / `4k`，默认 `1k` |
| `aspect_ratio` | `auto` 或下拉框中的 15 种固定比例，默认 `auto` |
| `grounding` / `safety_tolerance` | grounding 默认开启；安全容忍度 0–4，默认 2 |

Vidu Q4 Preview 节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | 国内/海外 I2V 与 R2V 四种模型；不改变既有 Q3 节点 |
| `image1` ... `image15` | I2V 必须且只能连接 `image1`；R2V 接受 1–15 张图 |
| `prompt` | I2V 可留空；R2V 必填 |
| `audio1` ... `audio3` / `audio_url1` ... `audio_url3` | 仅 R2V；每路选择本地 AUDIO 或公网 MP3 直链之一，最多三段 |
| `seconds` / `resolution` | 3–16 秒，默认 5；540p/720p/1080p/2k/4k，默认 720p |
| `ratio` | 仅 R2V：16:9/9:16/1:1/4:3/3:4，默认 16:9 |
| `generate_audio` / `is_rec` / `watermark` | 音频与智能推荐默认开启；水印默认关闭 |

本地参考音频需安装 FFmpeg 或设置 `SEEDANCE_FFMPEG`，节点自动转换为 MP3。该节点按文档使用 `/v1/video/generations`，不复用 Q3 的提交格式。两个新节点的 seed 只控制 ComfyUI 缓存，不发送给 API。

Vidu Q3 视频节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | Vidu Q3 文生、图生、首尾帧或参考生视频模型 |
| `prompt` | 文生视频必填；其他模式可按模型需要填写 |
| `seconds` | 4 到 15 秒，按字符串提交 |
| `ratio` | 画幅比例，非 `adaptive` 时透传为 `metadata.ratio` |
| `resolution` | `default`、`720p` 或 `1080p`；`default` 不提交该字段 |
| `seed` | `-1` 为随机种子；非负整数透传为 `metadata.seed` |
| `image1` | 图生视频首帧；首尾帧起始帧；参考生视频图1 |
| `image2` | 首尾帧结束帧；参考生视频图2 |
| `image3` ... `image9` | 参考生视频可选参考图 |

Vidu Q3 短剧节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | `vidu-q3-drama-short-play` 或 `vidu-q3-ad-short-play` |
| `prompt` | 短剧 / 广告短片脚本内容 |
| `script_name` | 透传为 `metadata.script_name` |
| `resolution` | 固定为 `1080p` |
| `duration` | 8 到 12 秒 |
| `aspect_ratio` | `9:16` 或 `16:9` |
| `style` | 视频风格，最多 30 字符 |
| `asset_type` | 所有参考资产使用的类型：`character`、`scene` 或 `prop` |
| `asset_name_prefix` | 参考资产名称前缀，节点会生成 `前缀 1`、`前缀 2` |
| `asset_description` | 所有参考资产使用的描述 |
| `asset_image1` ... `asset_image14` | 参考资产图，至少连接 1 张；节点上传后写入 `metadata.assets[].image_uri` |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |

FlashVSR 节点参数：

| 参数 | 说明 |
| --- | --- |
| `video_url` | 可选公网视频直链；连接 `input_video` 时留空 |
| `input_video` | 可选 ComfyUI `VIDEO`；源视频必须为 480P、3 到 15 秒 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |
| `seed` | 仅用于 ComfyUI 缓存控制，不发送给 FlashVSR API |

VOSR2 节点参数：

| 节点 | 参数 | 说明 |
| --- | --- | --- |
| 图片超分 | `input_image` | 必填，单张 ComfyUI `IMAGE`；图片批次会被拒绝 |
| 视频超分 | `video_url` | 可选公网视频直链；连接 `input_video` 时留空 |
| 视频超分 | `input_video` | 可选 ComfyUI `VIDEO`；与 `video_url` 二选一 |
| 两个节点 | `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| 两个节点 | `skip_error` | 开启后失败时输出对应媒体占位结果，不中断整个工作流 |
| 两个节点 | `seed` | 仅用于 ComfyUI 缓存控制，不发送给 VOSR2 API |

### Kling 4.0

**新增 Flash 选项**：在现有 `Kling 4 Omni 全能参考视频` 的 `model` 里选择 `zhenzhen-video-kling-v4-flash`。原模型仍为默认，旧工作流无需重新搭建。Flash 走 `POST /v1/videos` 与对应查询，使用顶层 `resolution`、`aspect_ratio`；时长 3-20 秒，仅 720p，画幅 16:9、9:16、1:1、21:9。最多 10 张参考图或 5 条参考视频，不能混传；不支持原 Omni 的主体/音色 ID 或水印字段，也不套用原 Omni 的 30 秒参考视频总时长限制。

独立节点 `Zhenzhen Video G Omni 1.2 Flash Lowprice` 走相同视频端点，支持 3-15 秒、360p/720p/1080p/4k、16:9/9:16；最多 10 图或 1 视频，同样二选一。两者都要求非空提示词，使用本地素材自动上传或 `video_urls` 公网直链；传视频时仍发送所选时长，不沿用旧 Omni 1.1 省略时长的逻辑。

两个新模型的 `/v1/videos` 实际解析器要求 `seconds` 为字符串，节点已适配此文档示例差异。两者保留四个输出、`skip_error`、Fixed/Randomize 缓存种子和十路视频并发接收；不向 API 发送无文档支持的种子、声音或多镜头开关。

真实验证均请求最短 3 秒：Kling Flash 文生返回 1280×720、单图参考返回 960×960、本地视频参考返回 1280×720；Omni 1.2 三条路径均返回 640×360。全部 MP4 下载后完整解码。上游可能按参考素材选择比例和实际帧数，不把请求时长或比例冒充实测结果；最大素材数量通过离线边界验证，没有提交满额素材测试。

| 模型 | 文生视频 | 多图参考 | 本地视频 | URL 视频 |
| --- | --- | --- | --- | --- |
| Kling 4 Flash | [打开](examples/zhenzhen-video-kling-v4-flash文生视频.json) | [打开](examples/zhenzhen-video-kling-v4-flash多图参考.json) | [打开](examples/zhenzhen-video-kling-v4-flash本地视频参考.json) | [打开](examples/zhenzhen-video-kling-v4-flash网址视频参考.json) |
| Omni 1.2 Flash | [打开](examples/zhenzhen-video-g-omni-1.2-flash-lowprice文生视频.json) | [打开](examples/zhenzhen-video-g-omni-1.2-flash-lowprice多图参考.json) | [打开](examples/zhenzhen-video-g-omni-1.2-flash-lowprice本地视频参考.json) | [打开](examples/zhenzhen-video-g-omni-1.2-flash-lowprice网址视频参考.json) |

以下说明适用于原来的五个 Kling 4 模型，不适用于 Flash：

5 个节点使用各自固定的模型 ID，统一通过 `/v1/video/generations` 创建任务并查询同一路径。三个视频节点输出标准 `VIDEO / video_url / task_id / response`，可连接原生 Save Video。

- 视频时长为 3-30 的整数秒；分辨率 `720p|1080p`。文生视频画幅 `21:9|16:9|1:1|9:16`，Omni 额外支持 `adaptive`；I2V 不发送比例。提示词限制是英文字符数/26000 + 非英文字符数/11000 ≤1。未提供原生 seed、声音或多镜头开关，不发送这些字段。
- I2V 必须连接 `image1`，`image2` 可选，依次表示首尾帧。Omni 图片最多10张；视频最多5段、每段最多300MB、总时长最多30秒。本地视频使用原生 VIDEO，公网 URL 可按行或 JSON 数组填写，顺序为本地视频在前、URL 在后。
- Omni 的 `image_element_ids` 与 `video_element_ids` 分开填写，发送时按图片主体在前、视频主体在后合并为 `metadata.elementIds`。主体最多7个，其中视频主体最多3个；图片+视频+主体合计最多15项，视频+视频主体合计最多5项。`voice_ids` 最多3个。ID 支持每行一个或 JSON 字符串数组，也可以从创建节点直接连线。
- 图片主体需要1张正面图和1-3张不同参考图；每张最多10MB，最短边至少300px，画幅介于1:2.5与2.5:1。主体视频为 MP4/MOV、3-8秒、1080p、16:9或9:16，公网素材最多200MB。可关联 `element_voice_id` 和文档列出的 `o_101` 至 `o_108` 标签。
- 音色创建使用自己的清晰语音，最多10MB，或填入有效的上游 `videoId`；它不是通用 API 任务ID。两种来源互斥。`voice_id` 可直接连接 Omni，API 返回试听时自动下载为 AUDIO；未返回试听时 `trial_url` 为空、试听输出为1秒静音。缺少 ID 的成功响应会报错，不伪造 ID。
- 通用上传接口上限为50MB，因此更大的视频请使用公网直链。本地视频在节点侧检查可解码性、时长及主体规格；公网素材的时长和大小由 API 校验。每个 IMAGE 插槽只接收一张图片，不会悄悄截取批量图片中的第一张。
- `seed` 仅控制 ComfyUI 缓存，不发送给 API。主体和音色创建建议使用 `fixed`；全部示例已设为 fixed。跳错时视频返回占位视频、音色返回静音及空 ID、主体返回空 ID。三个视频并发提交节点可混用现有10路视频接收节点。

示例：[文生视频](examples/kling-v4-t2v文生视频.json)、[首帧](examples/kling-v4-i2v首帧.json)、[首尾帧](examples/kling-v4-i2v首尾帧.json)、[图片视频参考](examples/kling-v4-omni图片视频参考.json)、[主体音色自动连线](examples/kling-v4-omni主体音色连线.json)、[图片主体](examples/kling-v4-custom-element图片主体.json)、[本地视频主体](examples/kling-v4-custom-element本地视频主体.json)、[网址视频主体](examples/kling-v4-custom-element网址视频主体.json)、[本地音频创建音色](examples/kling-v4-custom-voice本地音频.json)、[网址音频](examples/kling-v4-custom-voice网址音频.json)、[上游视频ID](examples/kling-v4-custom-voice视频ID来源.json)。加载后填写密钥、选择自己的素材，URL 示例需要替换示意网址；视频ID示例需要填入自己的有效上游ID。

### Motion Video 动效视频

`Zhenzhen_Motion_Video` 用于 Canvas 2D 动效、片头、动态排版和数据故事，不是实拍视频模型。`model` 切换 Standard/Pro，`operation` 选择 `generate` 或 `revise`。

- `duration`：15、30、45、60 秒；`ratio`：16:9、9:16、1:1；`resolution`：720p、1080p。
- `template_id`：`api_default` 或文档列出的 10 个模板。标题、副标题、关键词、落款、语言和自动配乐分别设置；留空或 `api_default` 的可选字段不提交。
- `keywords`：每行一个关键词，或 JSON 字符串数组。`assets`：每行一个持久 HTTP(S) 图片直链，或 JSON 字符串数组，最多 4 个；不接受本地文件或临时上传链接。
- 修订时填写自己的已完成任务 ID `revise_from` 和修改说明 `revision_instruction`。可以把前一节点的 `task_id` 直接连接到修订节点；明确指出要修改的场景。非修订模式不会提交残留的修订字段。
- 轮询到最终成功后才下载 `content.video_url`；`preview_ready` 不是成功终态。`video` 连接原生 Save Video。其他可选输出未返回时为空字符串，分镜和降级场景输出为 JSON 文本。上游返回降级场景时会保留成片并在日志中警告；任务成功不保证每张参考图都被实际采用。
- `seed` 仅控制 ComfyUI 缓存，不发送给 API；固定且其他输入不变时复用缓存。并发提交节点可连接现有 `并发接收视频（10 路）`，失败处理遵循 `skip_error`。

示例：[Standard 生成](examples/MotionVideoStandard动效生成.json)、[Pro 生成](examples/MotionVideoPro动效生成.json)、[Standard 连线修订](examples/MotionVideoStandard成片修订.json)、[Pro 连线修订](examples/MotionVideoPro成片修订.json)。修订示例预接任务 ID，密钥与运行结果保持空白。

实测限制：明确指定分镜场景后，修订文字已生效；但本轮参考图片被渲染为几何占位。服务端 `request_data.motion.assets` 确认收到全部 4 个 URL，分镜也包含图片指令，因此这里只确认参数传递和视频生成成功，不将参考图渲染标为通过；仍需 API 侧检查素材读取或渲染环节。修改默认片尾也未完全按指令生效，建议修订时明确指定正文场景。

Moss Image 节点参数：

- `Moss_Image` 默认使用 `moss-image`；提示词必填，无参考图时文生图，连接 `image1` 时进行单张参考图编辑。本地图片自动上传为 PNG，不会悄悄截取批量图片的第一张。也可选择 `moss-image-jc`，它仅支持文生图，请断开 `image1`。
- `ratio` 提供 1:1、2:3、3:2、3:4、4:3、9:16、16:9、21:9；请求使用 `metadata.ratio`，切换模型时保留已选比例。仅 JC 显示分辨率下拉项，并通过 `metadata.resolution` 发送。两个模型都不发送 API 种子、输出格式或批量张数。
- 沿用标准 IMAGE、图片 URL、任务 ID 和响应四个输出，以及已有的可靠图片下载、固定种子缓存和 `skip_error`。并发使用 `并发提交 | Moss Image 图像生成/编辑` 连接 `并发接收图片（30 路）`。

示例：[Moss 文生图](examples/moss-image文生图.json)、[Moss 单图编辑](examples/moss-image图像编辑.json)、[Moss Image JC 文生图](examples/moss-image-jc.json)。示例密钥保持为空；编辑示例连接原生 Load Image，所有示例均连接 Save Image。

MAI Image 2.6 / Flash 节点参数：

| 参数 | 说明 |
| --- | --- |
| `model` | `mai-image-2-6` 或 `mai-image-2-6-flash` |
| `prompt` | 必填描述或编辑指令；上游限制约 32000 Token，不是字符数 |
| `image1..image5` | 可选参考图，每路一张；按连接槽位顺序上传 PNG，不接图时为文生图 |
| `resolution` | 文生图 1k / 2k，默认 1k |
| `size` | 常用比例或 `auto`；`custom_ratio` 手填比例，`custom_pixels` 设置精确宽高 |
| `custom_ratio` | 正整数宽高比，范围 1:4 至 4:1，例如 5:3 |
| `width` / `height` | 每边至少 768，总像素不超过 2359296；向下对齐到 32 的倍数，优先于预设尺寸 |
| `auto_aspect_ratio` | 默认关闭；开启后由模型选择文生图画幅 |
| `web_grounding` | 默认关闭；开启后通过 Bing 检索当前信息 |
| `skip_error` / `seed` | 跳错占位和标准缓存种子；seed 不发送给 API |

连接参考图时尺寸由上游按参考图决定，节点隐藏并省略 `size`、`resolution`、`width`、`height` 与自动画幅控件。每次固定一张 PNG，不提供蒙版或输出格式设置。并发提交版本连接 `并发接收图片（30 路）`。

示例工作流：[标准文生图](examples/mai-image-2-6文生图.json)、[标准编辑](examples/mai-image-2-6图像编辑.json)、[标准合成](examples/mai-image-2-6多图合成.json)、[Flash 文生图](examples/mai-image-2-6-flash文生图.json)、[Flash 编辑](examples/mai-image-2-6-flash图像编辑.json)、[Flash 合成](examples/mai-image-2-6-flash多图合成.json)。

NB Pro / 2.1 Lowprice 节点参数：

- `Zhenzhen_Image_NB_Lowprice` 包含 `zhenzhen-image-nb-pro-lowprice` 与 `zhenzhen-image-nb-2.1-lowprice`，提示词 1-5000 字符，每次固定一张图。`image1..image14` 每路一张，按槽位顺序上传；无参考图为文生图，有参考图为编辑。
- 分辨率支持 1k/2k/4k；画幅为常用比例及 `auto`，仅 2.1 额外支持 1:4、4:1、1:8、8:1。逐步展开参考插槽，不改变保存的连线。不提供或发送 `output_format`；种子仅参与缓存。

示例：[Pro 文生图](examples/zhenzhen-image-nb-pro-lowprice文生图.json)、[Pro 编辑](examples/zhenzhen-image-nb-pro-lowprice图像编辑.json)、[Pro 多图合成](examples/zhenzhen-image-nb-pro-lowprice多图合成.json)、[2.1 文生图](examples/zhenzhen-image-nb-2.1-lowprice文生图.json)、[2.1 编辑](examples/zhenzhen-image-nb-2.1-lowprice图像编辑.json)、[2.1 多图合成](examples/zhenzhen-image-nb-2.1-lowprice多图合成.json)。并发提交版本连接现有 30 路图片接收节点。

Doubao 音色克隆 / ICL 节点参数：

1. 选择 `doubao-voice-clone`，连接一段清晰本地 `reference_audio`，或填写 `audio_url`，二选一。本地音频编码为 WAV 后须在 10 MB 内；网址素材由上游检查，裸 PCM 必须为 24 kHz 单声道。试听文本为 4-300 字符。
2. `custom_speaker_id` 可留空，填写时须为 8-256 字符且英文字母开头；`reference_text` 最多 2000 字符。`language` 必须匹配样本，0 为中文、1 为英语；`api_default` 省略代码，不代表自动识别语种。高级 `training_speaker_id` 映射到上游 `metadata.speaker_id`，不是自定义音色 ID。
3. 节点下载试听音频，并从训练结果 `data.result_text` 返回 `speaker`。连接到另一个相同节点的 `speaker` 输入，选择 `doubao-seed-icl-2.0`；两个节点使用同一账号。单独合成示例须填写已有训练音色 ID。
4. 合成文本为 1-10000 字符；支持 standard/expressive 或 `api_default`，mp3/wav/pcm/ogg_opus、七种采样率及语速/音量/音高。指定 `voice_model` 时不提交 `context_texts`；未指定模型时可传最多 500 字符音色指令。
5. `advanced_mode` 展开码率、字幕、文本过滤、静音、LaTeX、音色保真及 AIGC 元数据，只控制显示。可选开关 `api_default` 省略字段，`enabled`/`disabled` 分别发送 true/false；LaTeX v2 必须开启 Markdown 过滤。`bit_rate=0` 省略，手动范围 16000-160000。

示例：[音色训练](examples/doubao-voice-clone音色训练.json)、[已有音色合成](examples/doubao-seed-icl-2.0语音合成.json)、[训练到合成完整工作流](examples/doubao音色训练到ICL语音合成.json)。原生 Save Audio 保存和预览结果；种子只控制缓存，开启跳错后失败返回一秒静音及空运行结果字段。

Topaz 节点参数：

| 参数 | 说明 |
| --- | --- |
| `video_url` | 公网 MP4 直链；连接 `input_video` 时留空 |
| `input_video` | 单条本地 MP4，与 `video_url` 二选一；本地上传最多 50 MB |
| `resolution` | `720p / 1080p / 2K / 4K`，默认 `1080p`，大小写按文档保留 |
| `model` | 修复模型 `Ultra / Max / High / Medium / Low`，默认 `Max`，提交为 `metadata.quality` |
| `api_config` | 复用 `Seedance API Config` 的地址与 API Key |
| `skip_error` | 默认关闭；开启后失败返回占位视频，不中断其他任务 |
| `seed` | 仅用于 ComfyUI 缓存，不发送给 API；支持 fixed、randomize、increment、decrement |

提交和查询使用 `/v1/video/generations`；请求的 `metadata.video_url` 为只有一条地址的数组。不发送提示词、时长或画幅参数，输出按总像素预算保持原始宽高比。

示例：[本地 MP4](examples/Topaz视频高清修复本地素材.json)、[公网直链](examples/Topaz视频高清修复网址素材.json)。并发使用 `并发提交 | Topaz 视频高清修复` 连接 `并发接收视频（10 路）`。

Zhenzhen Upscaler 节点参数：

| 参数 | 说明 |
| --- | --- |
| `video_url` | 可选公网 MP4 直链；连接 `input_video` 时可留空 |
| `resolution` | 目标分辨率：`720p`、`1080p`、`2k` 或 `4k` |
| `input_video` | 可选 ComfyUI `VIDEO` 输入；节点会上传后作为 `metadata.content[0].video_url` 提交 |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回占位视频，而不是中断整个工作流 |

Doubao Seed Audio 参数：

| 参数 | 说明 |
| --- | --- |
| `prompt` | 必填，5 到 2048 字符 |
| `speaker` | 可选音色 ID；与参考图、参考音频互斥 |
| `output_format` | `wav`、`mp3`、`pcm`、`ogg_opus`，默认 `wav` |
| `sample_rate` | `8000`、`16000`、`24000`、`32000`、`44100` |
| `speech_rate` | 语速，`-50` 到 `100` |
| `loudness_rate` | 音量，`-50` 到 `100` |
| `pitch_rate` | 音高，`-12` 到 `12` |
| `reference_image` | 可选参考图，取首张；与 `speaker` / 参考音频互斥 |
| `reference_audio1` ... `reference_audio3` | 可选参考音频，最多 3 段；与 `speaker` / 参考图互斥 |

Whisper 1 语音转写参数：

| 参数 | 说明 |
| --- | --- |
| `audio` | 必填，ComfyUI `AUDIO` 输入 |
| `model` | 固定为 `whisper-1` |
| `response_format` | `json`、`verbose_json`、`srt`、`text` 或 `vtt`，默认 `json` |
| `api_config` | 可选，复用 `Seedance API Config` 的地址与 API key |
| `skip_error` | 开启后失败时返回空转写和错误 JSON，而不是中断整个工作流 |

Suno 音乐节点参数：

| 参数 | 说明 |
| --- | --- |
| `operation` | 35 项官方操作；选择后动态显示相关控件 |
| `prompt` | 音乐生成、歌词、音效、翻唱、双曲混合、采样和三项添加动作使用；支持前置字符串节点 |
| `version` | 新 V6 操作支持 `v6`、`v6.1`、`v6.1-wild`、`v6-wild`、`v6-mini`；使用 `custom_model_id` 时自动省略 |
| `custom` / `instrumental` / `title` / `style` / `vocal_gender` | 音乐生成专用设置 |
| `formats` | 仅用于 `suno-download`，可单选或组合下载 MP3、M4A、WAV |
| `task_id` / `task_id_2` / `audio_index` | 引用前置 Suno 任务；`audio_index` 从 1 开始 |
| `audio1` ... `audio24` | 本地音频；创建自定义模型使用 6 到 24 段，其他单音频操作只使用第 1 槽，参考生成最多使用 4 槽 |
| `audio_url1` ... `audio_url24` | 公网音频 URL，不能与同槽本地音频同时使用；本地素材会自动上传 |
| `custom_model_id` | `suno-create-model` 返回的模型 UUID；与 `persona_id` 互斥，并可直接连接新增的 `model_id` 输出 |
| `gpt_description` / `negative_tags` / `style_weight` / `weirdness` / `audio_weight` | V6 上传翻唱或续写的描述、排除风格与权重参数 |
| `auto_lyrics` / `persona_id` / `target_duration_s` | V6 歌词处理、Persona 与 10 到 360 秒目标时长 |
| `variety` / `max_mode` / `audio_format` | V6 风格变化、Max 模式与 `mp3` / `m4a` / `wav` 输出格式 |
| `continue_at` / `start_s` / `end_s` / `duration_s` / `speed` | 续写与编辑操作的时间或速度参数 |
| `api_config` / `skip_error` | 可选配置节点与批处理错误策略 |

Flow Music 节点参数：

| 参数 | 说明 |
| --- | --- |
| `operation` | 9 项文档操作；选择后动态显示相关控件 |
| `version` | `default` 或 `lyria-3.5`，仅生成、续写、替换和 Cover 时发送 |
| `sound_prompt` / `lyrics` / `title` / `bpm` / `length` | 音乐生成参数；风格提示词和歌词至少填写一个，时长 1 到 240 秒 |
| `prompt` | 歌词生成提示词，最多 3000 字符 |
| `audio` / `audio_url` | 上传外部音频，二者只能使用一个 |
| `clip_id` | 前置 Flow Music 产物标识，可直接通过节点连线传递 |
| `extend_from_s` / `extend_s` | 续写起点与时长；续写时长最多 164 秒 |
| `start_s` / `end_s` / `instruction` | 片段替换范围和编辑指令 |
| `strength` | Cover 编辑强度，范围 0 到 1 |
| `format` / `preset` | 音频导出格式 `mp3` / `wav`；视频模板 `simple` / `modern` / `player` |
| `seed` / `api_config` / `skip_error` | 原生随机种子、可选配置节点与批处理错误策略 |

Midjourney 节点参数：

| 参数 | 说明 |
| --- | --- |
| `operation` | 16 项官方操作；action ID 后附中文用途，选择后动态显示相关控件 |
| `prompt` | Imagine / Edits 必填；Modal、Video 和 Remix 按当前操作选填；支持前置字符串节点 |
| `image1` ... `image4` | 本地图片输入；同槽不能再填写 `image_url1` ... `image_url4` |
| `task_id` / `custom_id` | 连接父任务，或使用服务端按钮提供的 custom ID |
| `index` | 图片二次操作使用 1 到 4；任务复用视频使用 0 到 3；`-1` 表示不发送 |
| `speed` / `dimensions` / `version` | 默认 `relax` / `SQUARE` / `8.2`；当前操作支持时才会发送 |
| `size` / `custom_size` | 常用比例下拉，默认 `1:1`；选择 `custom` 后可手填正整数 `w:h` 比例 |
| `seed` / `quality` / `stylize` / `chaos` / `weird` | Imagine / Edits 的结构化生成参数 |
| `direction` / `zoom_ratio` | Pan 方向和 Zoom 比例 |
| `modal_mode` / `mask` / `mask_url` | Modal 的局部重绘或外扩设置；本地 MASK 会自动转换并上传 |
| `video_type` / `animate_mode` / `motion` / `batch_size` | 图生视频类型、衍生模式、运动幅度和结果数量 |
| `end_image` / `end_url` | 可选结束帧；设置后自动使用首尾帧视频类型 |
| `metadata_json` | 可选 JSON 对象，仅当前操作支持时发送 |
| `api_config` / `skip_error` | 可选配置节点与批处理错误策略 |

## 多模态提示词

Seedance 2.0 与 Hailuo 等多模态节点支持：

- 最多 9 张图片
- 最多 3 个视频
- 最多 3 段音频

Seedance 2.5 Multi 支持：

- 最多 30 张图片
- 最多 10 个视频
- 最多 10 段音频
- 所有类型合计最多 50 个参考素材
- 单段参考视频或音频为 2 到 30 秒，参考音视频总时长不超过 30 秒

至少需要连接 1 个参考素材。

在提示词中使用下面的写法引用素材：

- `@Image 1`
- `@Video 1`
- `@Audio 1`

素材编号按连接的输入槽位顺序生成。如果连接了 `image1` 和 `image3`，但跳过 `image2`，插件会自动压缩编号为 `@Image 1`、`@Image 2`，并在控制台输出提示。

参考视频建议使用 MP4，单个文件不超过 50 MB。音频参考也建议控制在 50 MB 以内。

## 环境变量

| 变量 | 默认值 | 说明 |
| --- | --- | --- |
| `SEEDANCE_API_KEY` | 空 | 未连接配置节点时使用的 API 令牌 |
| `SEEDANCE_BASE_URL` | `https://api.seedance.nz` | API 网关地址 |
| `SEEDANCE_POLL_INTERVAL` | `4` | 轮询间隔，单位秒 |
| `SEEDANCE_MAX_POLL_TIME` | `1800` | 最大轮询时间，单位秒 |
| `SEEDANCE_TIMEOUT` | `60` | 提交任务请求超时，单位秒 |
| `SEEDANCE_UPLOAD_TIMEOUT` | `180` | 上传素材请求超时，单位秒 |
| `SEEDANCE_CA_BUNDLE` | 空 | 可选，自定义 CA 证书包路径，用于证书链排障 |
| `SEEDANCE_FFMPEG` | 自动查找 | 可选，指定 FFmpeg 可执行文件；未设置时检查 PATH 和整合包内置路径 |
| `SEEDANCE_CURL` | 自动查找 | 可选，指定系统 `curl` 可执行文件；生成媒体直连失败时自动启用独立下载通道 |
| `SEEDANCE_SSL_VERIFY` | `1` | 设为 `0` 可关闭 SSL 校验，仅建议临时排障使用 |
| `SEEDANCE_IMAGE_CONCURRENCY` | `30` | 图片并发工作线程数，可设置 1 到 30；不会改变接收节点的 30 个插槽 |
| `SEEDANCE_VIDEO_CONCURRENCY` | `10` | 视频并发工作线程数，可设置 1 到 10；不会改变接收节点的 10 个插槽 |

## 稳定性策略

- 提交任务时，网络错误、HTTP 429、HTTP 5xx 会自动重试。
- 参数错误、鉴权失败等业务错误会立即失败，不会重复提交生成请求。
- 轮询任务时，会容忍短暂网络错误、非 200 响应和 JSON 解析失败。
- 上传素材遇到 API 限流时，会等待后继续重试。
- 视频结果使用 8 秒连接、60 秒读取和单次 180 秒总时限；首次网络或完整性错误会立即切换系统下载通道，失败后再通过全新 Python Session 短间隔重试。
- 图片任务使用独立状态规则轮询：`SUCCESS` 成功、`FAILURE` 失败，并自动下载临时结果直链。
- 下载图片使用流式读取、8 秒连接超时、60 秒读取超时和单次 60 秒总时限。首次网络错误会立即重建线程连接并切换系统下载通道；若仍失败，再以 1 秒、2 秒短间隔使用全新 Python Session 重试，成功后返回标准 ComfyUI `IMAGE` 张量。
- 音频任务使用 `/v1/audio/generations` 独立状态规则轮询；结果下载使用 60 秒读取超时、300 秒总时限、原子落盘与双通道恢复，成功解码后才返回 ComfyUI `AUDIO`。
- Whisper 转写使用同步 `/v1/audio/transcriptions` multipart 请求，不进行任务轮询。
- Suno 任务查询兼容运行阶段的 `data[]` 和完成阶段的 `data` 对象响应。
- Suno 会分类并转存识别出的音频、视频和通用文件结果，同时保留全部 URL 和本地路径。
- Suno 多产物动作若个别直链失效，会保留原 URL 顺序、用空路径占位并在响应中加入脱敏警告；只有全部产物都无法下载时才中止。
- Midjourney 提交使用显式 action 路径；任务查询会在文档登记的三条路径间兼容回退，并在首次成功后固定查询路径。
- Midjourney 的 `MODAL` 是等待补充参数的合法中间状态；Inpaint 节点会在该状态正常返回任务 ID。
- Midjourney 图像和视频结果支持多产物下载；单个产物失败时保留 URL 与空路径，全部下载失败时才中止。
- Midjourney 结果只从 `data` / `result` / `task` / `output` 任务信封提取，不会把回显请求或自定义 metadata 中的素材 URL 误认成生成结果。
- 每个执行线程使用独立 HTTP Session，同一线程内复用连接，多任务并发时不会共享可变 Session 状态。
- 图片与视频使用独立的延迟线程池；并发子任务不直接争用 ComfyUI 进度条，接收节点统一汇总各任务的上传、轮询和下载进度。
- 并发接收器按 Future 完成通知收集结果，再恢复输入槽位顺序；用户中断时会通知本地轮询停止并取消尚未开始的任务。
- `raw`、`draft`、`hd`、`stop` 与 Niji 的版本组合按官方约束在提交前校验。
- Video 与两种 Remix 不发送文档未登记的 metadata；`CANCEL` 会作为失败终态立即结束查询；Midjourney 的 `skip_error` 同时提供图片和视频占位。
- Seed Audio 已实测可在没有 `torchaudio` 时通过 SciPy 回退解码 24 kHz 双声道 WAV。
- 音乐音频优先使用 `torchaudio` 解码；不可用时自动使用 `SEEDANCE_FFMPEG`、PATH 或整合包内的 FFmpeg。
- 视频节点 `skip_error=True` 时会生成一个错误占位视频；音频节点会返回 1 秒静音，方便批量流程继续往下跑。

## 常见问题

### 节点没有出现

确认插件路径是：

```text
ComfyUI/custom_nodes/ComfyUI_Seedance
```

安装依赖后需要重启 ComfyUI。

### 提示缺少 API key

请连接 `Seedance API Config`，或设置 `SEEDANCE_API_KEY`，或创建 `config/.env`。

### SSL 证书错误

Windows 默认使用 Requests 的 CA 证书包和系统信任库，无需额外安装 `truststore`。

如果仍遇到证书错误，先尝试在 ComfyUI 使用的 Python 环境中更新基础网络依赖：

```bash
python -m pip install -U requests certifi
```

如使用企业代理，可将 `SEEDANCE_CA_BUNDLE` 指向管理员提供的可信 CA 证书包，重启 ComfyUI 后重试。不要通过关闭证书校验来解决连接问题。

### `native1080p` 或 `native4k` 被拒绝

Seedance 2.0 需使用 Standard 档才能选择 `native1080p` 或 `native4k`；Seedance 2.5 Standard 仅支持 `native1080p`，不支持 `native4k`。其他情况请改用 `480p`、`720p`、`1080p`、`2k` 或 `4k`。

### 多模态上传很慢

API 可能对单个令牌的上传频率限流。插件会自动等待和重试，大素材或多素材工作流开始生成前会更慢一些。

### Seed Audio WAV 显示的时长异常

上游可能返回使用 `0xFFFFFFFF` 流式长度标记的 WAV。部分严格按 RIFF 头读取的软件会显示错误时长或给出长度警告，但插件会按实际数据解码并返回正确的 ComfyUI `AUDIO`。如需在外部软件使用，可先通过 ComfyUI 音频保存节点重新保存。

## 注意事项

- 本插件会把提示词和连接的参考素材发送到配置的 Seedance API endpoint。
- 结果直链可能有有效期，重要结果请及时保存。
- 不要把 API key 写进公开工作流或提交到仓库。
