# EasyLoraStack

EasyLoraStack 是一套面向 ComfyUI 的 LoRA 资产管理器和动态加载节点。它把浏览、元数据、
分类、预设和组合操作集中到 WebUI 内嵌的 **LoRA Library**，工作流节点只负责保存组合、
连接和应用 LoRA。

当前版本：`0.2.0`。使用 ComfyUI V3 节点 API，并针对 Stability Matrix 的 ComfyUI
`v0.33.1` 进行验证。

## 主要功能

- WebUI 右下角轻量悬浮入口，以及节点内自动绑定目标的 LoRA Library 按钮。
- 卡片预览、搜索、文件夹/类型/Base Model/标签筛选。
- 读取 Stability Matrix `.cm-info.json`、本地预览和 rgthree sidecar。
- 按需通过 SHA256 获取 Civitai 元数据；启动和普通浏览不会访问网络。
- 用户别名、类型、标签、备注、收藏和默认 MODEL/CLIP 权重。
- 以 Dynamic Stack/Loader 节点为编辑会话，管理器与明确选定的节点双向同步。
- 在管理器中保存、查看、替换、追加、更新、重命名和删除预设。
- 当前节点 Stack 支持启用、双权重、删除和拖动排序。
- 可从管理器显式创建新节点，但添加 LoRA 时不会猜测目标或静默创建节点。
- 动态 Stack/Loader 节点使用紧凑单行布局，LoRA 数量不受固定槽位限制。
- Preset Reference 和 Merge Stacks 支持在工作流中组合多个预设。
- v0.1.0 节点和预设保持兼容，不会破坏已有工作流。

## 安装

将整个 `ComfyUI-EasyLoraStack` 文件夹放入：

```text
ComfyUI/custom_nodes/ComfyUI-EasyLoraStack
```

也可以在 Windows 使用目录联接指向本开发目录。重启 ComfyUI 后，左侧边栏将出现
**LoRA Library**，节点搜索中可输入 `Easy LoRA`。

无需安装额外 Python 依赖。升级时请覆盖整个插件目录，并在浏览器执行一次强制刷新。

## LoRA Library

推荐先在画布放置 Dynamic Stack 或 Dynamic Loader，再从节点内的 `LoRA Library` 按钮
打开管理器。管理器顶部会显示当前绑定节点，也可以从下拉框明确切换目标。需要从画布
直接进入时，可点击 WebUI 右下角的 `EL LoRA` 悬浮球。

基本流程：

1. 放置 Dynamic Stack/Loader，并从节点打开 LoRA Library。
2. 确认顶部目标节点；需要时可显式切换或创建节点。
3. 搜索或筛选 LoRA，点击卡片在叠加层中查看、编辑元数据。
4. 使用卡片右下角的 `+` 加入当前节点；选中后再次点击 `−` 即可移除。随后在右栏或节点内
   调整顺序、启用状态与双权重。
5. 将当前节点组合另存为预设，或用预设替换/追加到当前节点。

搜索输入使用 400ms 去抖，并取消过期请求；更新结果时不会重建搜索框。LoRA 详情不再固定
占据右栏，而是点击卡片后打开独立叠加层。Civitai 请求会在叠加层中持续显示进行中、成功
或失败状态。

素材筛选和预设管理使用独立折叠区；右侧 Stack 采用紧凑宽度，优先为中间 LoRA 卡片列表
保留空间。选中卡片会显示高亮边框和移除按钮，并与目标节点实时同步。

每个预设都有清晰的查看、替换、追加、重命名和删除按钮；删除前会再次确认。同名“另存”
不会静默覆盖，已关联预设应使用右栏的“更新预设”。

## 推荐节点

### Easy LoRA Stack (Dynamic)

输出任意数量的 `EASY_LORA_STACK`。节点中的每个 LoRA 使用一行，支持：

- 启用/禁用
- MODEL 和 CLIP 独立权重
- 上移、下移、拖动排序
- 删除和清空
- 打开绑定到该节点的 LoRA Library

节点组合会作为版本化 JSON 随工作流保存，不依赖当前全局预设。

### Easy LoRA Loader (Dynamic)

输入 MODEL 和 CLIP，在一个节点中编辑并应用动态 LoRA 组合，同时输出最终 Stack，适合
不需要单独 Apply 节点的工作流。

### Easy LoRA Apply

输入 MODEL、CLIP 和 LoRA Stack，按照列表顺序应用所有启用的 LoRA。

### Easy LoRA Preset Reference

在工作流中引用预设的最新版本。它适合构建全局可更新的组合；如果工作流需要完全固定，
请从 Library 将预设载入动态节点，使其成为工作流快照。

### Easy LoRA Merge Stacks

提供最多 100 个自动增长的 Stack 连接口，重复 LoRA 支持：

- Keep all
- Keep first
- Keep last
- Sum weights

## Legacy 节点

v0.1.0 的固定六槽 Stack、Preset Save/Load/Delete、Info 和 Alias & Type 节点仍会注册，
但已标记为 deprecated 并移动到 `EasyLoraStack/Legacy`。已有工作流可以继续执行；新工作流
建议使用 LoRA Library 和动态节点。

## Stability Matrix 元数据

直接支持以下同名文件：

```text
example.safetensors
example.cm-info.json
example.preview.jpeg
```

支持 ModelId、ModelName、VersionId、VersionName、BaseModel、作者、描述、标签、触发词、
SHA256、来源链接和缩略图，也会读取 `.safetensors.rgthree-info.json` 作为本地补充。

实际环境只读验证结果：230 个 LoRA 全部成功进入索引，索引错误为 0；其中 223 个具有
本地元数据，221 个具有本地预览。

## 用户数据

默认位置：

```text
ComfyUI/user/easy_lora_stack/
├── catalog.json
├── presets/
└── civitai_cache/
```

可通过 `EASY_LORA_STACK_DATA_DIR` 环境变量覆盖。v0.1.0 的 catalog 和 preset JSON 会被
兼容读取；插件不会修改 LoRA 文件或 Stability Matrix 原始 sidecar。

## 开发验证

```powershell
python -m unittest discover -s tests -v
python -m compileall -q .
Get-ChildItem js -Filter *.js | ForEach-Object { node --check $_.FullName }
```

详细步骤见 [docs/testing.md](docs/testing.md)，内部结构见
[docs/architecture.md](docs/architecture.md)。

## 已知边界

- Civitai 私有或受限模型尚不支持登录/API Token。
- 动态节点依赖轻量 DOM 控件显示紧凑行；即使前端扩展加载失败，底层 JSON 输入仍保留，
  后端执行和已保存工作流不会被静默修改。
- Preset Reference 是链接模式，预设后续变化会影响它；动态节点中的预设内容是快照。

## License

MIT
