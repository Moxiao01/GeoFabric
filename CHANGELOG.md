# Changelog

本项目遵循语义化版本思路记录主要变更。

## [0.2.0] - 2026-07-15

### Added

- 三栏式 QGIS 桌面界面、Chat/Toolbox、地图选择与测量基础交互。
- 基于 LangChain AgentExecutor 的自然语言 GIS 工具调用、会话 Memory 与 Qt Callback。
- Tier 1 常用工具、按 Processing 注册表发现的 Tier 2 工具。
- 统一 LLM 工厂与 DeepSeek、MiMo、OpenAI、Ollama 配置；默认温度统一为 0.4。
- Jinja2 PyQGIS 代码模板、结构化输出标记和结果自动回载。
- AST 审计、RestrictedPython 导入白名单、输出路径约束。
- 执行状态机、资源超时观察、协作式取消与失败文件回滚。
- SQLite 对话历史、图表组件、设置对话框、README 与用户手册。
- PyInstaller onedir 构建配置与基于 QGIS bundled Python 的可复现构建脚本。

### Changed

- 修正 QGIS 3.44 Processing 算法 ID，包括 raster calculator、raster clip、intersection、split、TPI 和 virtual raster。
- 修正空间谓词、分区统计、字段计算器、坡度/坡向、栅格化和 nearest-hub 参数映射。
- 所有文件输出强制位于 `workspace/output/`。
- QGIS 启动流程兼容安装目录中的 `bin/python.exe` 与 `apps/Python3*/python.exe`，并保持模块导入无启动副作用。
- 冻结版本从外部 QGIS 加载 ABI 匹配的 PyQt/QGIS/GDAL 栈，并稳定启用 native、qgis、gdal Provider。
- Processing 工具结果统一为结构化 JSON。

### Fixed

- 修复 Toolbox 动态参数信号缺失导致的运行时错误。
- 修复快速连续创建聊天会话时的排序冲突。
- 修复代码生成中的 Windows 路径、引号转义和算法 ID 回退问题。
- 修复沙箱对 RestrictedPython 8.x guards 的使用。

### Verification

- 113 个自动化测试通过。
- QGIS 3.44.11 注册表检测到 440 个算法。
- buffer、clip、field calculator、rasterize、slope、aspect、zonal statistics、nearest hub、join by location 共 9 个真实算法冒烟通过，输出均可重新加载。
- Offscreen 环境下主窗口可成功构造并关闭。
- PyInstaller 调试版启动冒烟持续运行 15 秒；冻结运行时注册 422 个稳定算法。

## [0.1.0] - 2026-06-17

- 初始课程项目骨架、基础 UI、QGIS 工具与 Agent 原型。
