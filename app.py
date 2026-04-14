import os
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path

import customtkinter as ctk
from PIL import Image, ImageTk

from config import AppConfig, load_config, save_config, MAX_IMAGES, SCALE_OPTIONS
from combiner import combine_images, save_combined, batch_combine, SUPPORTED_SAVE_FORMATS

THUMBNAIL_SIZE = (80, 80)
PREVIEW_MAX = (600, 500)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class ImageCombineApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("画像結合ツール")
        self.geometry("1100x700")
        self.minsize(900, 600)

        self.config = load_config()
        self.image_paths: list[str] = []
        self._preview_image_ref = None  # GC防止
        self._thumbnail_refs: list[ctk.CTkImage] = []  # サムネイルGC防止

        self._build_layout()
        self._restore_config()

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------ layout

    def _build_layout(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_left_panel()
        self._build_right_panel()

    def _build_left_panel(self):
        left = ctk.CTkFrame(self, width=280, corner_radius=0)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 0))
        left.grid_propagate(False)
        left.grid_rowconfigure(3, weight=1)

        # タイトル
        ctk.CTkLabel(left, text="画像結合ツール", font=ctk.CTkFont(size=18, weight="bold")).grid(
            row=0, column=0, padx=16, pady=(20, 4), sticky="w"
        )
        ctk.CTkLabel(left, text="最大12枚の画像をグリッドに結合", font=ctk.CTkFont(size=12),
                     text_color="gray").grid(row=1, column=0, padx=16, pady=(0, 12), sticky="w")

        # グリッド設定
        grid_frame = ctk.CTkFrame(left, fg_color="transparent")
        grid_frame.grid(row=2, column=0, padx=16, pady=0, sticky="ew")
        grid_frame.grid_columnconfigure((0, 1, 2, 3), weight=1)

        ctk.CTkLabel(grid_frame, text="グリッド設定", font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, columnspan=4, sticky="w", pady=(0, 6)
        )
        ctk.CTkLabel(grid_frame, text="横").grid(row=1, column=0, sticky="e", padx=(0, 4))
        self.cols_spin = ctk.CTkOptionMenu(
            grid_frame, values=[str(i) for i in range(1, 7)],
            variable=tk.StringVar(value=str(self.config.cols)),
            command=self._on_grid_change, width=60
        )
        self.cols_spin.grid(row=1, column=1, sticky="w")

        ctk.CTkLabel(grid_frame, text="縦").grid(row=1, column=2, sticky="e", padx=(8, 4))
        self.rows_spin = ctk.CTkOptionMenu(
            grid_frame, values=[str(i) for i in range(1, 7)],
            variable=tk.StringVar(value=str(self.config.rows)),
            command=self._on_grid_change, width=60
        )
        self.rows_spin.grid(row=1, column=3, sticky="w")

        self.grid_info_label = ctk.CTkLabel(grid_frame, text="", font=ctk.CTkFont(size=11),
                                            text_color="gray")
        self.grid_info_label.grid(row=2, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self._update_grid_info()

        # 画像リスト
        list_frame = ctk.CTkFrame(left, fg_color="transparent")
        list_frame.grid(row=3, column=0, padx=16, pady=(16, 0), sticky="nsew")
        list_frame.grid_rowconfigure(1, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(list_frame, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew")
        header.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(header, text="画像リスト", font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, sticky="w"
        )
        self.count_label = ctk.CTkLabel(header, text="0枚", font=ctk.CTkFont(size=11),
                                        text_color="gray")
        self.count_label.grid(row=0, column=1, sticky="e")

        self.list_scroll = ctk.CTkScrollableFrame(list_frame, fg_color=("gray90", "gray20"))
        self.list_scroll.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        self.list_scroll.grid_columnconfigure(0, weight=1)
        self.list_items: list[ctk.CTkFrame] = []

        # 画像操作ボタン
        btn_frame = ctk.CTkFrame(left, fg_color="transparent")
        btn_frame.grid(row=4, column=0, padx=16, pady=8, sticky="ew")
        btn_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(btn_frame, text="+ 画像を追加", command=self._add_images).grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        ctk.CTkButton(btn_frame, text="全て削除", fg_color="transparent",
                      border_width=1, command=self._clear_images).grid(
            row=0, column=1, sticky="ew", padx=(4, 0)
        )

        # 出力設定
        out_frame = ctk.CTkFrame(left, fg_color="transparent")
        out_frame.grid(row=5, column=0, padx=16, pady=(0, 8), sticky="ew")

        ctk.CTkLabel(out_frame, text="保存形式", font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, columnspan=3, sticky="w", pady=(0, 6)
        )
        self.format_var = tk.StringVar(value=self.config.output_format)
        for i, fmt in enumerate(SUPPORTED_SAVE_FORMATS.keys()):
            ctk.CTkRadioButton(out_frame, text=fmt, variable=self.format_var, value=fmt).grid(
                row=1, column=i, sticky="w", padx=(0, 8)
            )

        ctk.CTkLabel(out_frame, text="縮小率", font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=2, column=0, columnspan=3, sticky="w", pady=(10, 6)
        )
        self.scale_var = tk.IntVar(value=self.config.output_scale)
        for i, scale in enumerate(SCALE_OPTIONS):
            ctk.CTkRadioButton(
                out_frame, text=f"{scale}%", variable=self.scale_var, value=scale
            ).grid(row=3, column=i, sticky="w", padx=(0, 8))

        # 保存ボタン
        save_frame = ctk.CTkFrame(left, fg_color="transparent")
        save_frame.grid(row=6, column=0, padx=16, pady=(0, 20), sticky="ew")
        save_frame.grid_columnconfigure((0, 1), weight=1)

        ctk.CTkButton(save_frame, text="保存する", height=44,
                      font=ctk.CTkFont(size=14, weight="bold"),
                      command=self._save_image).grid(
            row=0, column=0, sticky="ew", padx=(0, 4)
        )
        ctk.CTkButton(save_frame, text="一括保存", height=44,
                      font=ctk.CTkFont(size=14, weight="bold"),
                      fg_color="#1a7a4a", hover_color="#145f39",
                      command=self._batch_save).grid(
            row=0, column=1, sticky="ew", padx=(4, 0)
        )

    def _build_right_panel(self):
        right = ctk.CTkFrame(self, corner_radius=0, fg_color=("gray85", "gray17"))
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_rowconfigure(1, weight=1)
        right.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(right, text="プレビュー", font=ctk.CTkFont(size=13, weight="bold")).grid(
            row=0, column=0, padx=16, pady=(16, 0), sticky="w"
        )

        self.preview_label = ctk.CTkLabel(right, text="画像を追加してください",
                                          font=ctk.CTkFont(size=14), text_color="gray")
        self.preview_label.grid(row=1, column=0, sticky="nsew", padx=16, pady=16)

        ctk.CTkButton(right, text="プレビューを更新", command=self._update_preview,
                      fg_color="transparent", border_width=1).grid(
            row=2, column=0, padx=16, pady=(0, 16)
        )

    # ------------------------------------------------------------------ config

    def _restore_config(self):
        self.cols_spin.set(str(self.config.cols))
        self.rows_spin.set(str(self.config.rows))
        self.format_var.set(self.config.output_format)
        self.scale_var.set(self.config.output_scale)

    def _on_close(self):
        self._save_config()
        self.destroy()

    def _save_config(self):
        self.config.cols = int(self.cols_spin.get())
        self.config.rows = int(self.rows_spin.get())
        self.config.output_format = self.format_var.get()
        self.config.output_scale = self.scale_var.get()
        save_config(self.config)

    # ------------------------------------------------------------------ grid

    def _on_grid_change(self, _=None):
        self._update_grid_info()
        self._enforce_max_images()
        self._update_preview()

    def _update_grid_info(self):
        cols = int(self.cols_spin.get())
        rows = int(self.rows_spin.get())
        total = cols * rows
        clamped = min(total, MAX_IMAGES)
        self.grid_info_label.configure(text=f"最大 {clamped} 枚")

    def _max_slots(self) -> int:
        cols = int(self.cols_spin.get())
        rows = int(self.rows_spin.get())
        return min(cols * rows, MAX_IMAGES)

    def _enforce_max_images(self):
        limit = self._max_slots()
        if len(self.image_paths) > limit:
            self.image_paths = self.image_paths[:limit]
            self._refresh_list()

    # ------------------------------------------------------------------ images

    def _add_images(self):
        limit = self._max_slots()
        remaining = limit - len(self.image_paths)
        if remaining <= 0:
            messagebox.showwarning("上限に達しました", f"最大 {limit} 枚まで追加できます。")
            return

        paths = filedialog.askopenfilenames(
            title="画像を選択",
            filetypes=[("画像ファイル", "*.jpg *.jpeg *.png *.gif *.bmp *.webp")]
        )
        if not paths:
            return

        added = list(paths)[: remaining]
        self.image_paths.extend(added)
        self._refresh_list()
        self._update_preview()

    def _clear_images(self):
        self.image_paths.clear()
        self._refresh_list()
        self._update_preview()

    def _remove_image(self, index: int):
        self.image_paths.pop(index)
        self._refresh_list()
        self._update_preview()

    def _move_up(self, index: int):
        if index == 0:
            return
        self.image_paths[index - 1], self.image_paths[index] = (
            self.image_paths[index],
            self.image_paths[index - 1],
        )
        self._refresh_list()
        self._update_preview()

    def _move_down(self, index: int):
        if index >= len(self.image_paths) - 1:
            return
        self.image_paths[index], self.image_paths[index + 1] = (
            self.image_paths[index + 1],
            self.image_paths[index],
        )
        self._refresh_list()
        self._update_preview()

    def _refresh_list(self):
        for item in self.list_items:
            item.destroy()
        self.list_items.clear()
        self._thumbnail_refs.clear()

        for i, path in enumerate(self.image_paths):
            self._add_list_item(i, path)

        self.count_label.configure(text=f"{len(self.image_paths)}枚")

    def _add_list_item(self, index: int, path: str):
        row_frame = ctk.CTkFrame(self.list_scroll, fg_color=("gray80", "gray25"),
                                 corner_radius=6)
        row_frame.grid(row=index, column=0, sticky="ew", pady=(0, 4))
        row_frame.grid_columnconfigure(1, weight=1)
        self.list_items.append(row_frame)

        # サムネイル
        try:
            thumb = Image.open(path)
            thumb.thumbnail(THUMBNAIL_SIZE)
            ctk_thumb = ctk.CTkImage(light_image=thumb, dark_image=thumb,
                                     size=(thumb.width, thumb.height))
            self._thumbnail_refs.append(ctk_thumb)
            ctk.CTkLabel(row_frame, image=ctk_thumb, text="").grid(
                row=0, column=0, rowspan=2, padx=(8, 4), pady=4
            )
        except Exception:
            ctk.CTkLabel(row_frame, text="?", width=80).grid(row=0, column=0, rowspan=2, padx=8)

        # ファイル名
        name = Path(path).name
        ctk.CTkLabel(row_frame, text=name, font=ctk.CTkFont(size=11),
                     anchor="w").grid(row=0, column=1, sticky="ew", padx=4, pady=(6, 0))
        ctk.CTkLabel(row_frame, text=f"#{index + 1}", font=ctk.CTkFont(size=10),
                     text_color="gray", anchor="w").grid(row=1, column=1, sticky="w", padx=4)

        # 操作ボタン
        btn_col = ctk.CTkFrame(row_frame, fg_color="transparent")
        btn_col.grid(row=0, column=2, rowspan=2, padx=(0, 4), pady=4)

        ctk.CTkButton(btn_col, text="↑", width=28, height=24,
                      command=lambda i=index: self._move_up(i)).grid(row=0, column=0, pady=(0, 2))
        ctk.CTkButton(btn_col, text="↓", width=28, height=24,
                      command=lambda i=index: self._move_down(i)).grid(row=1, column=0)
        ctk.CTkButton(btn_col, text="×", width=28, height=24,
                      fg_color="#c0392b", hover_color="#922b21",
                      command=lambda i=index: self._remove_image(i)).grid(
            row=0, column=1, rowspan=2, padx=(2, 0)
        )

    # ------------------------------------------------------------------ preview

    def _update_preview(self):
        if not self.image_paths:
            self.preview_label.configure(image=None, text="画像を追加してください")
            self._preview_image_ref = None
            return

        cols = int(self.cols_spin.get())
        rows = int(self.rows_spin.get())

        try:
            combined = combine_images(self.image_paths, cols, rows)
            combined.thumbnail(PREVIEW_MAX, Image.LANCZOS)
            ctk_img = ctk.CTkImage(light_image=combined, dark_image=combined,
                                   size=(combined.width, combined.height))
            self._preview_image_ref = ctk_img
            self.preview_label.configure(image=ctk_img, text="")
        except Exception as e:
            self.preview_label.configure(image=None, text=f"エラー: {e}")

    # ------------------------------------------------------------------ save

    def _save_image(self):
        if not self.image_paths:
            messagebox.showwarning("画像なし", "結合する画像を追加してください。")
            return

        fmt = self.format_var.get()
        ext = SUPPORTED_SAVE_FORMATS[fmt]["ext"]
        init_dir = self.config.output_dir if os.path.isdir(self.config.output_dir) else ""

        out_path = filedialog.asksaveasfilename(
            title="保存先を選択",
            initialdir=init_dir,
            defaultextension=ext,
            filetypes=[(fmt, f"*{ext}")]
        )
        if not out_path:
            return

        cols = int(self.cols_spin.get())
        rows = int(self.rows_spin.get())
        scale = self.scale_var.get()

        try:
            combined = combine_images(self.image_paths, cols, rows)
            save_combined(combined, out_path, fmt, scale)
            self.config.output_dir = str(Path(out_path).parent)
            self._save_config()
            messagebox.showinfo("保存完了", f"保存しました:\n{out_path}")
        except Exception as e:
            messagebox.showerror("保存エラー", str(e))

    def _batch_save(self):
        if not self.image_paths:
            messagebox.showwarning("画像なし", "結合する画像を追加してください。")
            return

        fmt = self.format_var.get()
        init_dir = self.config.output_dir if os.path.isdir(self.config.output_dir) else ""

        out_dir = filedialog.askdirectory(title="保存フォルダを選択", initialdir=init_dir)
        if not out_dir:
            return

        cols = int(self.cols_spin.get())
        rows = int(self.rows_spin.get())
        scale = self.scale_var.get()

        try:
            saved = batch_combine(self.image_paths, cols, rows, out_dir, fmt, scale)
            self.config.output_dir = out_dir
            self._save_config()
            names = "\n".join(Path(p).name for p in saved)
            messagebox.showinfo("一括保存完了", f"{len(saved)}ファイルを保存しました:\n{names}")
        except Exception as e:
            messagebox.showerror("保存エラー", str(e))
