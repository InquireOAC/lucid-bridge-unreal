"""Import report: collected while the plan executes, shown as an editor dialog
and written to ImportReport.md next to the mapping file."""

from __future__ import annotations

import os
from datetime import datetime, timezone

import unreal


class ImportReport:
    def __init__(self, game_title: str) -> None:
        self.game_title = game_title
        self.lines: list = []
        self.errors: list = []

    def add(self, line: str) -> None:
        self.lines.append(line)
        unreal.log(f"[LucidBridge] {line}")

    def error(self, line: str) -> None:
        self.errors.append(line)
        unreal.log_error(f"[LucidBridge] {line}")

    def write(self, directory: str) -> str:
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, "ImportReport.md")
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(f"# LucidBridge import report — {self.game_title}\n\n")
            fh.write(f"Imported: {stamp}\n\n")
            if self.errors:
                fh.write("## Errors\n\n")
                for line in self.errors:
                    fh.write(f"- {line}\n")
                fh.write("\n")
            fh.write("## Actions\n\n")
            for line in self.lines:
                fh.write(f"- {line}\n")
        return path

    def show(self) -> None:
        summary = f"{self.game_title}: {len(self.lines)} actions"
        if self.errors:
            summary += f", {len(self.errors)} errors"
        body = "\n".join(self.errors[:6] + self.lines[:18])
        if len(self.lines) > 18:
            body += "\n… full report in ImportReport.md"
        try:
            unreal.EditorDialog.show_message(
                "Lucid Bridge — import complete",
                f"{summary}\n\n{body}",
                unreal.AppMsgType.OK,
            )
        except Exception:  # pragma: no cover - editor-version variance
            unreal.log(f"[LucidBridge] {summary}\n{body}")
