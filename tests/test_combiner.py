import os
import time
import pytest
from pathlib import Path
from PIL import Image

from combiner import combine_images, save_combined, batch_combine, newest_path


@pytest.fixture
def tmp_images(tmp_path):
    """100x100 の単色画像を3枚作成して返す"""
    colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255)]
    paths = []
    for i, color in enumerate(colors):
        p = tmp_path / f"img_{i}.png"
        Image.new("RGB", (100, 100), color).save(str(p))
        paths.append(str(p))
    return paths


class TestCombineImages:
    def test_single_image(self, tmp_images):
        result = combine_images(tmp_images[:1], cols=1, rows=1)
        assert result.size == (100, 100)

    def test_2x1_grid(self, tmp_images):
        result = combine_images(tmp_images[:2], cols=2, rows=1)
        assert result.size == (200, 100)

    def test_2x2_grid(self, tmp_images):
        # 4スロットに3枚 → 残り1スロットは空白
        result = combine_images(tmp_images, cols=2, rows=2)
        assert result.size == (200, 200)

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            combine_images([], cols=1, rows=1)

    def test_excess_images_are_ignored(self, tmp_images):
        # rows=1 なので3枚目は無視される
        result = combine_images(tmp_images, cols=2, rows=1)
        assert result.size == (200, 100)


class TestSaveCombined:
    def test_save_png(self, tmp_path, tmp_images):
        combined = combine_images(tmp_images[:2], cols=2, rows=1)
        out = str(tmp_path / "out.png")
        save_combined(combined, out, "PNG")
        assert Path(out).exists()

    def test_save_jpeg(self, tmp_path, tmp_images):
        combined = combine_images(tmp_images[:2], cols=2, rows=1)
        out = str(tmp_path / "out.jpg")
        save_combined(combined, out, "JPEG")
        assert Path(out).exists()

    def test_save_gif(self, tmp_path, tmp_images):
        combined = combine_images(tmp_images[:2], cols=2, rows=1)
        out = str(tmp_path / "out.gif")
        save_combined(combined, out, "GIF")
        assert Path(out).exists()

    def test_extension_corrected(self, tmp_path, tmp_images):
        """拡張子が違っても保存形式に合わせて補正される"""
        combined = combine_images(tmp_images[:1], cols=1, rows=1)
        out = str(tmp_path / "out.wrong")
        save_combined(combined, out, "PNG")
        assert Path(tmp_path / "out.png").exists()

    def test_scale_50_halves_dimensions(self, tmp_path, tmp_images):
        """50%縮小で幅・高さが半分になる"""
        combined = combine_images(tmp_images[:2], cols=2, rows=1)
        original_w, original_h = combined.size
        out = str(tmp_path / "out.png")
        save_combined(combined, out, "PNG", scale=50)
        saved = Image.open(out)
        assert saved.width == original_w // 2
        assert saved.height == original_h // 2

    def test_scale_100_keeps_dimensions(self, tmp_path, tmp_images):
        """100%では寸法が変わらない"""
        combined = combine_images(tmp_images[:2], cols=2, rows=1)
        original_size = combined.size
        out = str(tmp_path / "out.png")
        save_combined(combined, out, "PNG", scale=100)
        saved = Image.open(out)
        assert saved.size == original_size


class TestNewestPath:
    def test_returns_newest_file(self, tmp_path):
        old = tmp_path / "old.png"
        new = tmp_path / "new.png"
        Image.new("RGB", (10, 10)).save(str(old))
        time.sleep(0.05)
        Image.new("RGB", (10, 10)).save(str(new))

        result = newest_path([str(old), str(new)])
        assert result == str(new)


class TestBatchCombine:
    def test_creates_multiple_files(self, tmp_path, tmp_images):
        saved = batch_combine(tmp_images, cols=2, rows=1, output_dir=str(tmp_path), fmt="PNG")
        # 3枚を2枚ずつ → 2ファイル
        assert len(saved) == 2

    def test_filenames_use_newest_stem(self, tmp_path, tmp_images):
        saved = batch_combine(tmp_images, cols=2, rows=1, output_dir=str(tmp_path), fmt="PNG")
        stems = [Path(p).stem for p in saved]
        # 末尾が _0, _1 の連番
        assert stems[0].endswith("_0")
        assert stems[1].endswith("_1")

    def test_all_files_exist(self, tmp_path, tmp_images):
        saved = batch_combine(tmp_images, cols=2, rows=1, output_dir=str(tmp_path), fmt="PNG")
        for p in saved:
            assert Path(p).exists()
