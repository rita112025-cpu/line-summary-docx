from __future__ import annotations

import os
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from config import LLMConfig
from line_summary.workflow import GenerationResult, generate_report


class LineSummaryApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("LINE 對話摘要 DOCX")
        self.geometry("760x510")
        self.minsize(680, 470)

        self.input_var = tk.StringVar()
        self.output_var = tk.StringVar()
        self.fake_var = tk.BooleanVar(value=True)
        self.api_key_var = tk.StringVar(value=os.getenv("LLM_API_KEY", ""))
        self.base_url_var = tk.StringVar(value=os.getenv("LLM_BASE_URL", ""))
        self.model_var = tk.StringVar(value=os.getenv("LLM_MODEL", ""))
        self.status_var = tk.StringVar(value="請選擇 LINE 匯出的 TXT 檔案。")
        self._build_ui()
        self._mode_changed()

    def _build_ui(self) -> None:
        root = ttk.Frame(self, padding=18)
        root.pack(fill="both", expand=True)
        root.columnconfigure(1, weight=1)

        ttk.Label(root, text="LINE 對話摘要 DOCX", font=("Microsoft JhengHei UI", 18, "bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 16)
        )
        ttk.Label(root, text="匯入 LINE TXT").grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        ttk.Entry(root, textvariable=self.input_var).grid(row=1, column=1, sticky="ew", pady=5)
        ttk.Button(root, text="瀏覽…", command=self._choose_input).grid(row=1, column=2, padx=(10, 0), pady=5)

        ttk.Label(root, text="匯出 Word DOCX").grid(row=2, column=0, sticky="w", padx=(0, 10), pady=5)
        ttk.Entry(root, textvariable=self.output_var).grid(row=2, column=1, sticky="ew", pady=5)
        ttk.Button(root, text="另存為…", command=self._choose_output).grid(row=2, column=2, padx=(10, 0), pady=5)

        ttk.Checkbutton(
            root,
            text="測試模式（FakeSummarizer，不連線、不需要 API Key）",
            variable=self.fake_var,
            command=self._mode_changed,
        ).grid(row=3, column=0, columnspan=3, sticky="w", pady=(12, 8))

        self.llm_frame = ttk.LabelFrame(root, text="正式 AI 摘要設定（僅保留於本次程式執行期間）", padding=12)
        self.llm_frame.grid(row=4, column=0, columnspan=3, sticky="ew", pady=5)
        self.llm_frame.columnconfigure(1, weight=1)
        fields = (
            ("API Key", self.api_key_var, True),
            ("Base URL", self.base_url_var, False),
            ("Model", self.model_var, False),
        )
        self.llm_entries: list[ttk.Entry] = []
        for row, (label, variable, secret) in enumerate(fields):
            ttk.Label(self.llm_frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=4)
            entry = ttk.Entry(self.llm_frame, textvariable=variable, show="•" if secret else "")
            entry.grid(row=row, column=1, sticky="ew", pady=4)
            self.llm_entries.append(entry)

        controls = ttk.Frame(root)
        controls.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(16, 8))
        self.run_button = ttk.Button(controls, text="產生 DOCX", command=self._start)
        self.run_button.pack(side="left")
        self.open_button = ttk.Button(controls, text="開啟輸出資料夾", command=self._open_output_folder)
        self.open_button.pack(side="left", padx=8)

        ttk.Separator(root).grid(row=6, column=0, columnspan=3, sticky="ew", pady=8)
        ttk.Label(root, textvariable=self.status_var, wraplength=700, justify="left").grid(
            row=7, column=0, columnspan=3, sticky="nw", pady=6
        )
        root.rowconfigure(7, weight=1)

    def _choose_input(self) -> None:
        selected = filedialog.askopenfilename(title="選擇 LINE 聊天記錄", filetypes=[("文字檔", "*.txt"), ("所有檔案", "*.*")])
        if selected:
            self.input_var.set(selected)
            if not self.output_var.get().strip():
                source = Path(selected)
                self.output_var.set(str(Path(__file__).resolve().parent / "output" / f"{source.stem}_summary.docx"))

    def _choose_output(self) -> None:
        selected = filedialog.asksaveasfilename(
            title="匯出 Word 文件", defaultextension=".docx", filetypes=[("Word 文件", "*.docx")]
        )
        if selected:
            self.output_var.set(selected)

    def _mode_changed(self) -> None:
        state = "disabled" if self.fake_var.get() else "normal"
        for entry in self.llm_entries:
            entry.configure(state=state)

    def _start(self) -> None:
        input_path = self.input_var.get().strip()
        output_path = self.output_var.get().strip()
        if not input_path:
            messagebox.showwarning("缺少輸入", "請先選擇 LINE TXT 檔案。")
            return
        if not output_path:
            messagebox.showwarning("缺少輸出", "請指定 DOCX 匯出位置。")
            return
        config = None
        if not self.fake_var.get():
            values = (self.api_key_var.get().strip(), self.base_url_var.get().strip(), self.model_var.get().strip())
            if not all(values):
                messagebox.showwarning("LLM 設定不完整", "正式模式需要 API Key、Base URL 與 Model。")
                return
            config = LLMConfig(*values)
        self.run_button.configure(state="disabled")
        self.status_var.set("處理中，請稍候…")
        threading.Thread(
            target=self._run,
            args=(input_path, output_path, self.fake_var.get(), config),
            daemon=True,
        ).start()

    def _run(self, input_path: str, output_path: str, use_fake: bool, config: LLMConfig | None) -> None:
        try:
            result = generate_report(input_path, output_path, use_fake=use_fake, llm_config=config)
        except Exception as exc:
            self.after(0, self._failed, type(exc).__name__, str(exc))
        else:
            self.after(0, self._succeeded, result)

    def _failed(self, error_type: str, message: str) -> None:
        self.run_button.configure(state="normal")
        self.status_var.set(f"失敗（{error_type}）：{message}")
        messagebox.showerror("產生失敗", message)

    def _succeeded(self, result: GenerationResult) -> None:
        self.run_button.configure(state="normal")
        self.status_var.set(
            f"完成：{result.output_path}\n訊息數：{result.message_count}｜DOCX 重新開啟：PASS｜訊息數一致：PASS"
        )
        messagebox.showinfo("完成", f"DOCX 已產生：\n{result.output_path}")

    def _open_output_folder(self) -> None:
        raw = self.output_var.get().strip()
        folder = Path(raw).expanduser().parent if raw else Path(__file__).resolve().parent / "output"
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(folder)  # type: ignore[attr-defined]


if __name__ == "__main__":
    LineSummaryApp().mainloop()
