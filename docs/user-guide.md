# GeoFabric 用户手册

## 1. 产品简介

GeoFabric 是一个面向 Windows/QGIS 的自然语言空间分析桌面应用。用户可以在聊天面板中描述 GIS 任务，由 Agent 完成意图识别、QGIS Processing 算法映射、参数组织和工具调用；工具输出会自动回载到地图与图层面板。

当前版本：**0.2.0**。开发与真实冒烟验证环境为 **QGIS 3.44.11 LTR**。

## 2. 安装与配置

### 2.1 前置条件

- Windows 10/11（64 位）
- QGIS 3.28 或更高版本，推荐 QGIS LTR
- Python 3.11–3.12
- 可用的 OpenAI-compatible LLM 服务，或本地 Ollama

### 2.2 环境文件

复制模板：

```powershell
Copy-Item .env.example .env
```

最小配置示例：

```dotenv
QGIS_DIR=D:\QGIS3.44.11
GEOFABRIC_LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=your-key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
GEOFABRIC_LLM_TEMPERATURE=0.4
```

支持的 Provider：`deepseek`、`mimo`、`openai`、`ollama`。所有推理链共用统一配置，温度默认及推荐值均为 **0.4**，合法范围为 0–2。

> `.env` 和 `settings.json` 可能包含密钥，不应提交到版本库或随作业公开分发。

### 2.3 安装依赖与启动

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python main.py
```

入口会检测 QGIS 安装目录，配置 Qt/GDAL/Processing 环境，并在普通 Python 无法直接加载 QGIS 时切换到 QGIS 自带解释器。

## 3. 界面说明

GeoFabric 采用三栏布局：

1. **左栏：图层面板**——查看、切换和管理当前项目图层。
2. **中栏：地图画布**——平移、缩放、选择、测量并查看处理结果。
3. **右栏：Chat / Toolbox**——通过自然语言调用 Agent，或直接从 Toolbox 运行已注册的 QGIS Processing 算法。

底部状态栏显示坐标、比例尺、任务状态等信息。

## 4. 典型工作流

### 4.1 使用 Chat

1. 先将输入数据复制到 `workspace/data/`，或在 QGIS 项目中加载图层。
2. 在 Chat 中输入明确任务，例如：
   - “对 roads.gpkg 做 100 米缓冲，融合相邻结果。”
   - “计算 dem.tif 的坡度并保存为 slope.tif。”
   - “按 districts.gpkg 分区统计 population.tif 的平均值。”
3. Agent 会显示推理/工具进度和最终结果。
4. 成功产生的矢量或栅格文件会在 Qt 主线程中自动加载到地图。

建议在指令中明确输入文件、距离单位、字段名、坐标系和期望输出格式。

### 4.2 使用 Toolbox

1. 切换到 Toolbox 标签页。
2. 展开算法分类并双击工具。
3. 在动态参数对话框中选择图层、字段、枚举和输出路径。
4. 点击 Run。成功输出会自动回载。

Toolbox 仅显示当前 QGIS Processing 注册表中真实可用的算法，避免调用未安装 Provider 的工具。

### 4.3 会话与历史

- “新会话”会清空当前聊天上下文，但不会删除地图图层。
- 对话自动写入 `workspace/chat_history.db`。
- 保存历史操作用于提示用户记录已自动保存，不需要另存数据库。

## 5. 文件与输出规则

- 默认工作空间：`workspace/`
- 输入数据目录：`workspace/data/`
- 强制输出目录：`workspace/output/`
- 对话数据库：`workspace/chat_history.db`
- 日志目录：`logs/`

Agent 或 Toolbox 提供的文件输出路径若位于 `workspace/output/` 之外，会被重定向到该目录，以降低误覆盖系统或用户文件的风险。

## 6. 安全与执行限制

GeoFabric 对生成代码执行以下防护：

- AST 静态审计；
- RestrictedPython 语言级受限执行；
- 仅允许 `processing` 与有限的 `qgis.core` 导入；
- 输出路径白名单；
- 执行状态机、协作式取消、超时观察和失败输出清理。

**重要限制：RestrictedPython 不是操作系统级沙箱。** QThread/Timer 也不能安全地强制终止正在运行的 QGIS Processing 算法。当前超时属于“检测并在算法返回后回滚已跟踪结果”；若要执行不可信代码或实现硬超时，必须改用独立子进程、低权限账户、容器或虚拟机。

## 7. 常见问题

### QGIS 未检测到

检查 `.env` 中的 `QGIS_DIR` 是否指向安装根目录，例如 `D:\QGIS3.44.11`，并确认目录下存在 `apps/qgis-ltr/bin/qgis_core.dll` 或兼容布局。

### Processing 注册表为空

通常是 QGIS Python、插件路径或 Prefix 配置不正确。优先使用 QGIS LTR 自带的启动脚本/解释器，并查看日志中的 Processing 初始化信息。

### 算法提示 unavailable

算法可能属于未安装的 Provider，或版本中的算法 ID 已变化。Toolbox 会隐藏多数不可用算法；Agent 工具会返回结构化错误而不是静默失败。

### 输出没有加载

确认返回值包含受支持的矢量/栅格文件扩展名，并检查文件是否确实生成在 `workspace/output/`。查看日志和 Chat 工具结果中的结构化 JSON。

### 中文图表字体警告

测试环境若没有可用中文字体，Matplotlib 可能提示缺少 CJK glyph；这不影响分析结果，可在系统中安装并配置中文字体解决。

## 8. 测试与打包

```powershell
$env:QT_QPA_PLATFORM='offscreen'
python -m pytest -q
python -m ruff check src main.py tests
```

打包：

```powershell
.\scripts\build.ps1 -QgisDir D:\QGIS3.44.11
```

构建必须使用 QGIS bundled Python 派生环境；脚本会自动准备该环境并禁止读取用户级
site-packages。产物位于 `dist/GeoFabric/`。当前 onedir 包仍依赖目标机器上兼容的
QGIS 运行时；冻结版本启用 native、qgis、gdal 三个稳定 Provider（本机 QGIS 3.44.11
验证为 422 个算法），不加载会在冻结运行时触发原生崩溃的 Script Provider。
