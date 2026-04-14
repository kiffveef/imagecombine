from pathlib import Path
from PIL import Image

SUPPORTED_SAVE_FORMATS = {
    "JPEG": {"ext": ".jpg", "mode": "RGB"},
    "PNG": {"ext": ".png", "mode": "RGBA"},
    "GIF": {"ext": ".gif", "mode": "P"},
}


def newest_path(image_paths: list[str]) -> str:
    """最終更新日時が最新のファイルパスを返す"""
    return max(image_paths, key=lambda p: Path(p).stat().st_mtime)


def batch_combine(
    image_paths: list[str], cols: int, rows: int, output_dir: str, fmt: str, scale: int = 100
) -> list[str]:
    """
    画像を cols×rows 枚ずつグループに分けて結合し、一括保存する。
    ファイル名: {最新ファイルのstem}_0.ext, _1.ext, ...
    保存したファイルパスのリストを返す。
    """
    slot = cols * rows
    groups = [image_paths[i : i + slot] for i in range(0, len(image_paths), slot)]

    base_stem = Path(newest_path(image_paths)).stem
    ext = SUPPORTED_SAVE_FORMATS[fmt]["ext"]
    saved: list[str] = []

    for idx, group in enumerate(groups):
        combined = combine_images(group, cols, rows)
        out_path = str(Path(output_dir) / f"{base_stem}_{idx}{ext}")
        save_combined(combined, out_path, fmt, scale)
        saved.append(out_path)

    return saved


def combine_images(image_paths: list[str], cols: int, rows: int) -> Image.Image:
    """
    グリッド状に画像を結合する。
    各セルのサイズは最初の画像の解像度に合わせる。
    """
    if not image_paths:
        raise ValueError("画像が選択されていません")

    # セルサイズ確定のため先頭1枚だけ先読み
    with Image.open(image_paths[0]) as first:
        cell_w, cell_h = first.size

    canvas = Image.new("RGBA", (cell_w * cols, cell_h * rows), (255, 255, 255, 255))

    for idx, path in enumerate(image_paths):
        row = idx // cols
        if row >= rows:
            break
        col = idx % cols
        # 1枚ずつ開いて処理後すぐ閉じることでメモリ常駐を1枚分に抑える
        with Image.open(path) as img:
            fitted = _fit_to_cell(img, cell_w, cell_h)
        canvas.paste(fitted, (col * cell_w, row * cell_h))

    return canvas


def save_combined(image: Image.Image, output_path: str, fmt: str, scale: int = 100) -> None:
    fmt_info = SUPPORTED_SAVE_FORMATS[fmt]
    path = Path(output_path)

    # 拡張子が違う場合は補正
    if path.suffix.lower() != fmt_info["ext"]:
        path = path.with_suffix(fmt_info["ext"])

    if scale != 100:
        new_w = image.width * scale // 100
        new_h = image.height * scale // 100
        # 整数比縮小はLANCZOSよりBOXフィルタの方がモアレを抑えやすい
        image = image.resize((new_w, new_h), Image.BOX)

    converted = image.convert(fmt_info["mode"])
    converted.save(str(path), format=fmt)


def _fit_to_cell(img: Image.Image, cell_w: int, cell_h: int) -> Image.Image:
    """アスペクト比を保ちながらセルに収め、余白を白で埋める"""
    img.thumbnail((cell_w, cell_h), Image.LANCZOS)
    cell = Image.new("RGBA", (cell_w, cell_h), (255, 255, 255, 255))
    offset_x = (cell_w - img.width) // 2
    offset_y = (cell_h - img.height) // 2
    # RGBA以外の画像はRGBAに変換してからペースト
    if img.mode != "RGBA":
        img = img.convert("RGBA")
    cell.paste(img, (offset_x, offset_y), img)
    return cell
