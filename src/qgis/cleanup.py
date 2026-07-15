"""文件清理 — 失败时自动回滚删除中间文件。"""

from __future__ import annotations

from pathlib import Path

from src.core.logging import get_logger

logger = get_logger("qgis.cleanup")


class FileCleanup:
    """文件清理管理器。"""

    def __init__(self) -> None:
        self._tracked_files: list[Path] = []
        self._tracked_dirs: list[Path] = []

    def track_file(self, path: str | Path) -> None:
        """跟踪文件。"""
        p = Path(path)
        self._tracked_files.append(p)
        logger.debug("跟踪文件: %s", p)

    def track_dir(self, path: str | Path) -> None:
        """跟踪目录。"""
        p = Path(path)
        self._tracked_dirs.append(p)
        logger.debug("跟踪目录: %s", p)

    def track_dataset(self, path: str | Path) -> None:
        """Track a generated dataset and common sidecar files.

        This is intentionally non-recursive. Callers must only register outputs
        created by the current execution.
        """
        dataset = Path(path)
        candidates = [dataset]
        if dataset.suffix.lower() == ".shp":
            candidates.extend(
                dataset.with_suffix(suffix) for suffix in (".shx", ".dbf", ".prj", ".cpg", ".qpj")
            )
        for candidate in candidates:
            if candidate not in self._tracked_files:
                self.track_file(candidate)

    def cleanup(self) -> int:
        """清理所有跟踪的文件和目录。返回删除的文件数。"""
        removed = 0

        for f in self._tracked_files:
            try:
                if f.exists():
                    f.unlink()
                    removed += 1
                    logger.info("已删除文件: %s", f)
            except OSError as e:
                logger.warning("删除文件失败: %s — %s", f, e)

        for d in reversed(self._tracked_dirs):
            try:
                if d.exists():
                    # 只删除空目录
                    d.rmdir()
                    removed += 1
                    logger.info("已删除目录: %s", d)
            except OSError as e:
                logger.warning("删除目录失败: %s — %s", d, e)

        self._tracked_files.clear()
        self._tracked_dirs.clear()
        return removed

    def commit(self) -> None:
        """提交（取消跟踪，保留文件）。"""
        self._tracked_files.clear()
        self._tracked_dirs.clear()
        logger.debug("已提交，取消跟踪")
