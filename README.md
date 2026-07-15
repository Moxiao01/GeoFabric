<div align="center">
  <img src="resources/icons/geofabric.svg" alt="GeoFabric Logo" width="112" />

# GeoFabric

**用自然语言驱动 QGIS 空间分析的桌面智能体**

从中文 GIS 指令出发，自动选择 QGIS Processing 算法、校验参数、执行任务，并将结果加载回地图画布。

![Python](https://img.shields.io/badge/Python-3.11--3.12-3776AB?logo=python&logoColor=white)
![QGIS](https://img.shields.io/badge/QGIS-3.28%2B-589632?logo=qgis&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows%2010%2F11-0078D6?logo=windows&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-113%20passed-brightgreen)
![License](https://img.shields.io/badge/License-MIT-blue)

[快速开始](#快速开始) · [功能概览](#功能概览) · [配置说明](#配置说明) · [打包发布](#打包发布) · [用户手册](docs/user-guide.md)
</div>

---

## 项目简介

GeoFabric 是一个基于 **QGIS + PyQt5 + LangChain** 的自然语言空间分析桌面应用。它将聊天式交互、传统 GIS 工具箱和地图画布整合到同一个界面中，让用户既可以输入“给道路创建 500 米缓冲区”之类的自然语言指令，也可以直接从 Toolbox 中选择算法并填写参数。

项目当前处于 **0.2.0 Desktop MVP** 阶段，重点覆盖：

- 自然语言到 QGIS Processing 工具调用；
- 常用矢量、栅格、地形和空间统计分析；
- 算法参数校验、执行状态管理和结果自动回载；
- 生成代码审计、受限执行和输出目录约束；
- Windows 下 QGIS 运行时引导与 PyInstaller 打包。

> 当前主要开发和验证环境为 **Windows 11、QGIS 3.44.11 LTR**。代码目标兼容 QGIS 3.28+，但不同 QGIS 版本的算法 ID、参数和 Provider 数量可能存在差异。

## 功能概览

| 模块 | 能力 |
| --- | --- |
| Chat Agent | 中文 GIS 意图识别、多步骤 ReAct 推理、流式状态反馈 |
| Agent 工具 | 25 个 Tier 1 分析工具，以及图层列表、图层信息工具 |
| 动态 Toolbox | 从本机 QGIS Processing 注册表发现 Tier 2 算法并动态生成参数表单 |
| 矢量分析 | 缓冲区、裁剪、融合、差集、相交、联合、质心、凸包、空间连接等 |
| 栅格与地形 | 栅格化、重投影、坡度、坡向、山体阴影、分区统计等 |
| 地图交互 | 图层加载、结果回载、选择、测量、属性表和图表展示 |
| 对话存储 | 使用 SQLite 保存聊天会话和历史消息 |
| 安全执行 | AST 审计、RestrictedPython、导入白名单、输出路径限制 |
| 桌面发布 | 基于 QGIS bundled Python 的 PyInstaller onedir 构建 |

### Processing 覆盖情况

在 QGIS 3.44.11 LTR 验证环境中：

- 源码模式检测到 **440 个** Processing 算法；
- PyInstaller 冻结模式稳定注册 **422 个**算法；
- 已真实执行验证 buffer、clip、field calculator、rasterize、slope、aspect、zonal statistics、nearest hub 和 join by location 等 9 类典型算法。

算法数量取决于本机 QGIS 版本、已安装插件和可用 Provider，因此其他环境中的数量可能不同。

## 界面与工作流

GeoFabric 使用三栏式桌面布局：

1. **左侧图层面板**：管理当前地图中的矢量和栅格图层；
2. **中央地图画布**：浏览、缩放、选择、测量并查看分析结果；
3. **右侧 Chat / Toolbox**：使用自然语言发起任务，或直接调用 Processing 工具。

典型工作流：

```text
加载数据 → 输入自然语言任务或选择 Toolbox 算法
        → 参数映射与校验
        → QGIS Processing 执行
        → 输出写入 workspace/output
        → 结果自动加载到地图
```

## 系统架构

```mermaid
flowchart LR
    U[用户] -->|自然语言| C[Chat Agent]
    U -->|手动选择算法| T[Toolbox]
    C --> I[意图识别与参数映射]
    I --> A[Tier 1 Agent Tools]
    T --> B[Toolbox Bridge]
    A --> P[QGIS Processing Registry]
    B --> P
    P --> E[Execution Worker]
    E --> S[AST / RestrictedPython / 输出策略]
    S --> O[workspace/output]
    O --> M[QGIS 地图画布与结果面板]
    H[(SQLite Chat History)] <--> C
```

## 目录结构

```text
GeoFabric/
├─ main.py                    # 应用入口、QGIS/Qt/DLL 运行时引导
├─ build.spec                 # PyInstaller 构建配置
├─ pyproject.toml             # Python 包与开发工具配置
├─ scripts/
│  └─ build.ps1               # Windows 可复现构建脚本
├─ src/
│  ├─ agent/                  # Agent、Chain、Prompt、模板与工具
│  ├─ core/                   # 配置、日志和错误类型
│  ├─ qgis/                   # Processing、沙箱、安全策略和执行状态
│  ├─ storage/                # SQLite 对话历史
│  └─ ui/                     # PyQt5 桌面界面
├─ resources/
│  └─ icons/                  # 应用图标
├─ tests/                     # 单元测试与回归测试
├─ docs/
│  └─ user-guide.md           # 用户手册
├─ workspace/                 # 本地运行数据，默认不会提交到 Git
├─ .env.example               # 环境变量示例
├─ LICENSE                    # MIT 许可证
└─ CHANGELOG.md               # 版本变更记录
```

## 快速开始

### 1. 前置条件

- Windows 10/11 64 位；
- QGIS 3.28 或更高版本，推荐 QGIS LTR；
- Python 3.11–3.12；
- 一个 OpenAI-compatible LLM 服务，或本地 Ollama。

### 2. 获取项目并创建配置

```powershell
# 下载或克隆仓库后进入项目目录
cd GeoFabric
Copy-Item .env.example .env
```

编辑 `.env`，至少设置 QGIS 安装根目录和一个 LLM Provider：

```dotenv
QGIS_DIR=D:\QGIS3.44.11

GEOFABRIC_LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=your-api-key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

GEOFABRIC_LLM_TEMPERATURE=0.4
```

> `QGIS_DIR` 应指向包含 `apps`、`bin` 等目录的 QGIS/OSGeo4W 安装根目录，而不是 `apps/qgis-ltr` 子目录。

### 3. 安装依赖

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

### 4. 启动应用

```powershell
python main.py
```

`main.py` 会在导入 PyQt5 和 QGIS 之前读取 `.env`，配置 DLL、Qt、GDAL、Processing 和 Python 路径；必要时会使用 QGIS 自带的 Python 重新启动应用。

如果重新启动后提示 QGIS Python 中缺少第三方包，可以使用 QGIS bundled Python 安装项目依赖：

```powershell
$qgisPythonDir = Get-ChildItem 'D:\QGIS3.44.11\apps' -Directory -Filter 'Python3*' |
    Sort-Object Name -Descending |
    Select-Object -First 1
$qgisPython = Join-Path $qgisPythonDir.FullName 'python.exe'

& $qgisPython -m pip install --user -e .
& $qgisPython .\main.py
```

## 配置说明

GeoFabric 的所有推理链共用同一份 LLM 配置，默认温度为 **0.4**，允许范围为 `0.0–2.0`。

### 支持的 Provider

| Provider | `GEOFABRIC_LLM_PROVIDER` | 主要环境变量 |
| --- | --- | --- |
| DeepSeek | `deepseek` | `DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`DEEPSEEK_MODEL` |
| Xiaomi MiMo | `mimo` | `MIMO_API_KEY`、`MIMO_BASE_URL`、`MIMO_MODEL` |
| OpenAI | `openai` | `OPENAI_API_KEY`、`OPENAI_BASE_URL`、`OPENAI_MODEL` |
| Ollama | `ollama` | `OLLAMA_BASE_URL`、`OLLAMA_MODEL` |

通用生成配置：

```dotenv
GEOFABRIC_LLM_TEMPERATURE=0.4
GEOFABRIC_LLM_TIMEOUT=60
GEOFABRIC_LLM_MAX_TOKENS=4096
GEOFABRIC_LLM_MAX_ITERATIONS=15
GEOFABRIC_LLM_STREAMING=true
```

应用设置窗口也可以修改这些选项。修改后请确认 `.env` 与本机设置没有被提交到公开仓库。

## 使用示例

可以在 Chat 中尝试：

```text
给当前道路图层创建 500 米缓冲区，并融合相交区域。
```

```text
用行政区边界裁剪土地利用图层，将结果保存为 GeoPackage。
```

```text
根据 DEM 计算坡度和坡向，并将输出加载到地图。
```

```text
统计每个街道范围内栅格像元的平均值。
```

对于生产数据，建议先在 Toolbox 中确认输入图层、字段、坐标参考系、单位和输出路径，再执行任务。

## 测试

安装测试依赖：

```powershell
python -m pip install pytest pytest-cov ruff
```

运行自动化测试：

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest -q
python -m compileall -q main.py src tests
```

当前回归结果：

```text
113 passed
```

部分 QGIS Processing 集成验证需要本机安装 QGIS；项目不会在测试期间调用真实 LLM API，以免消耗 API 额度。

## 打包发布

不要混用 Anaconda、系统 Python 和 QGIS Python 来直接执行 PyInstaller，否则容易出现 Qt、NumPy、GDAL、GEOS 或 OpenBLAS DLL 冲突。

项目提供基于 QGIS bundled Python 的构建脚本：

```powershell
.\scripts\build.ps1 -QgisDir D:\QGIS3.44.11
```

生成带控制台的调试版本：

```powershell
.\scripts\build.ps1 -QgisDir D:\QGIS3.44.11 -DebugConsole
```

默认产物：

```text
dist/GeoFabric/GeoFabric.exe
```

当前采用轻量 onedir 启动器，目标机器仍需安装兼容的 QGIS，并通过应用目录中的 `.env` 或系统环境变量设置 `QGIS_DIR`。

### 冻结版 Provider 限制

源码模式使用完整的 `Processing.initialize()`。冻结模式为了避免 QGIS Script Provider 在 PyInstaller 环境触发原生崩溃，只加载已经验证稳定的 Provider：

- `native`
- `qgis`
- `gdal`

这不会影响常用原生、QGIS 和 GDAL 分析工具，但冻结版的可用算法数量会少于源码模式。

## 安全边界

GeoFabric 对 LLM 生成代码设置了多层防护：

- 执行前进行 AST 审计；
- RestrictedPython 受限执行；
- 仅允许白名单内的 QGIS/Processing 导入；
- Agent 和 Toolbox 文件输出限制在 `workspace/output/`；
- 失败任务回滚本次创建的输出文件；
- API Key 不写入应用日志。

这些机制不能替代操作系统级沙箱。RestrictedPython 属于语言级防护，不应把完全不可信的代码直接视为安全代码。对高风险数据或公开服务，建议进一步使用独立进程、低权限账户、容器或虚拟机隔离。

## 已知限制

- 当前重点支持 Windows，尚未完成 Linux/macOS 的完整适配；
- QThread 中运行的 QGIS 原生算法不能安全强制终止，取消和超时采用协作式检测；
- QGIS GUI 对象必须在 Qt 主线程中创建和更新；
- 大型栅格任务受本机内存、磁盘空间和具体算法实现限制；
- LLM 可能生成不完整或不合适的参数，执行前仍应检查字段、单位、CRS 和输出位置；
- 冻结版不加载 Script Provider，详见上方说明。

## 文档

- [用户手册](docs/user-guide.md)
- [变更记录](CHANGELOG.md)
- [环境变量模板](.env.example)

## 参与贡献

欢迎提交 Issue 和 Pull Request。建议流程：

1. Fork 仓库并创建功能分支；
2. 保持 QGIS/Qt 相关导入的启动顺序；
3. 为修复或新功能增加回归测试；
4. 运行测试后再提交 Pull Request；
5. 不要提交 `.env`、`settings.json`、`workspace/`、`build/` 或 `dist/`。

## License

项目采用 [MIT License](LICENSE)，允许在保留版权和许可声明的前提下使用、修改和分发。

---

<div align="center">
  <sub>GeoFabric · Natural-language spatial analysis for QGIS</sub>
</div>





