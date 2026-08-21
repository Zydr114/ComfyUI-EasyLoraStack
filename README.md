# EasyLoraStack

EasyLoraStack 是一套面向 ComfyUI 的 LoRA 资产管理器和动态加载节点。它把浏览、元数据、
分类、预设和组合操作集中到 WebUI 内嵌的 **LoRA Library**，工作流节点只负责保存组合、
连接和应用 LoRA。

当前版本：`0.2.0`。使用 ComfyUI V3 节点 API，并针对 Stability Matrix 的 ComfyUI
`v0.33.1` 进行验证。

## 主要功能

- ComfyUI 原生 Sidebar Tab，以及可展开的完整 LoRA 管理器。
- 卡片预览、搜索、文件夹/类型/Base Model/标签筛选。
- 读取 Stability Matrix `.cm-info.json`、本地预览和 rgthree sidecar。
- 按需通过 SHA256 获取 Civitai 元数据；启动和普通浏览不会访问网络。
- 用户别名、类型、标签、备注、收藏和默认 MODEL/CLIP 权重。
- 在管理器中保存、加载、追加、覆盖、重命名和删除预设。
- 组合托盘支持启用、双权重、删除和拖动排序。
- 将组合发送到选中的动态节点，或自动在画布中创建新节点。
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

侧栏适合快速搜索和选取；右上角展开按钮会打开更宽的完整管理器。

基本流程：

1. 搜索或筛选 LoRA。
2. 点击卡片查看预览、触发词、作者、版本和说明。
3. 编辑别名、类型、用户标签、备注及默认权重。
4. 使用 `+` 将 LoRA 加入当前组合。
5. 在组合区调整顺序、启用状态及 MODEL/CLIP 权重。
6. 保存为预设，或发送到 Dynamic Stack/Loader 节点。

预设名称按钮会替换当前组合，旁边的 `+` 会追加预设。重命名和删除都有独立按钮；
删除前会再次确认。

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
