# EasyLoraStack

EasyLoraStack 是一套以 ComfyUI 原生控件为主的 LoRA 工作流节点，提供可链式 LoRA
组合、独立权重、Stability Matrix/Civitai 元数据、别名与类型、命名预设。

当前版本：`0.1.0`。使用 ComfyUI V3 节点 API，并已在本机 Stability Matrix 的
ComfyUI `v0.33.1` 上完成导入和 Schema 验证。

## 设计特点

- 工作流关键数据全部使用 Python 和 ComfyUI 原生控件处理。
- 每个 Stack 节点提供 6 个 LoRA 槽位，每个 LoRA 有独立权重。
- Stack 节点可以串联，所以 LoRA 总数没有固定上限。
- 单一权重同时作用于 MODEL 和 CLIP；数据结构已预留独立 MODEL/CLIP 权重。
- 元数据弹窗只是可选增强，JavaScript 失效不影响加载、预设和工作流序列化。
- 不在启动阶段访问 Civitai；只有明确选择 `Fetch from Civitai` 才发起网络请求。

## 安装

把整个 `ComfyUI-EasyLoraStack` 文件夹放入：

```text
ComfyUI/custom_nodes/ComfyUI-EasyLoraStack
```

或者在 Windows 使用目录联接，将当前开发目录链接到 `custom_nodes`。重启 ComfyUI
后，在节点搜索中输入 `Easy LoRA`。

无需安装额外 Python 依赖。

## 节点

### Easy LoRA Stack

选择最多 6 个 LoRA，并为每个 LoRA 设置独立权重。`None` 表示该行禁用。
把另一个 Stack 接入 `Previous stack` 可以继续追加。

输出：

- `LoRA stack`：连接到 Apply、Preset Save 或下一个 Stack。
- `Summary`：可选的人类可读组合摘要。

### Easy LoRA Apply

输入 MODEL、CLIP 和 LoRA stack，按照列表顺序加载全部启用的 LoRA，输出应用后的
MODEL 和 CLIP。

### Easy LoRA Preset Save / Load / Delete

- Save：输入 Stack 和名称，保存组合；默认保护已有同名预设。
- Load：从下拉框载入预设；新建预设后点击刷新按钮。
- Delete：需要显式开启确认开关。

预设保存相对 LoRA 路径、权重、顺序、启用状态，以及当时的别名和类型快照。

### Easy LoRA Info

元数据模式：

- `Local only`：只读取本地文件，不访问网络。
- `Auto (local + cache)`：本地数据加已有 Civitai 缓存，不访问网络。
- `Fetch from Civitai`：使用 SHA256 按需查询 Civitai，并写入本地缓存。

该节点原生输出 Markdown 文本和格式化 JSON。右键节点或点击节点底部按钮可打开轻量
信息弹窗。

### Easy LoRA Alias & Type

为 LoRA 保存自定义别名、类型和备注。内置 Character、Style、Concept、Clothing、
Pose、Enhancement、Slider、Other，并支持自定义类型。

目录项优先使用 SHA256 识别，因此 LoRA 改名或移动后仍可匹配；缺少 SHA256 时使用
ComfyUI 相对路径。

## Stability Matrix 元数据

当前直接支持 Stability Matrix 下载器生成的同名文件：

```text
example.safetensors
example.cm-info.json
example.preview.jpeg
```

支持的主要字段包括 ModelId、ModelName、VersionId、VersionName、BaseModel、作者、
描述、标签、触发词、哈希、来源链接和缩略图。还会读取已有的
`.safetensors.rgthree-info.json` 作为本地补充。

在开发所用的本地目录中已验证：230 个 `.safetensors` 中，221 个对应
`.cm-info.json` 均成功解析，错误数为 0。

## 用户数据位置

数据默认写入：

```text
ComfyUI/user/easy_lora_stack/
├── catalog.json
├── presets/
└── civitai_cache/
```

可通过 `EASY_LORA_STACK_DATA_DIR` 环境变量覆盖。所有 JSON 使用 UTF-8 和原子替换写入，
以降低异常退出导致文件损坏的风险。

## 开发验证

```powershell
python -m unittest discover -s tests -v
python -m compileall -q .
```

详细人工测试步骤见 [docs/testing.md](docs/testing.md)，内部结构见
[docs/architecture.md](docs/architecture.md)。

## 已知边界

- 第一版每个 LoRA 使用一个权重，同时作用于 MODEL 和 CLIP。
- Civitai 私有或受限模型可能需要登录/API Token；第一版只支持公开的按哈希查询。
- 在线查询失败不会破坏本地元数据；错误会显示在节点或弹窗中。
- 插件不会修改 LoRA 文件和 Stability Matrix 原始 sidecar。

## License

MIT

