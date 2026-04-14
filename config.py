import json
import os
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

# exe化時は実行ファイルの隣、通常実行時はスクリプトの隣に保存
if getattr(sys, "frozen", False):
    _BASE_DIR = Path(sys.executable).parent
else:
    _BASE_DIR = Path(__file__).parent

SETTINGS_FILE = str(_BASE_DIR / "settings.json")

DEFAULT_COLS = 2
DEFAULT_ROWS = 2
DEFAULT_FORMAT = "PNG"
DEFAULT_SCALE = 50
MAX_IMAGES = 12
SCALE_OPTIONS = [100, 50, 25]


@dataclass
class AppConfig:
    cols: int = DEFAULT_COLS
    rows: int = DEFAULT_ROWS
    output_format: str = DEFAULT_FORMAT
    output_scale: int = DEFAULT_SCALE
    output_dir: str = ""

    @property
    def max_images(self) -> int:
        return self.cols * self.rows


def load_config() -> AppConfig:
    if not os.path.exists(SETTINGS_FILE):
        return AppConfig()
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return AppConfig(
            cols=int(data.get("cols", DEFAULT_COLS)),
            rows=int(data.get("rows", DEFAULT_ROWS)),
            output_format=data.get("output_format", DEFAULT_FORMAT),
            output_scale=int(data.get("output_scale", DEFAULT_SCALE)),
            output_dir=data.get("output_dir", ""),
        )
    except (json.JSONDecodeError, ValueError):
        return AppConfig()


def save_config(config: AppConfig) -> None:
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(asdict(config), f, ensure_ascii=False, indent=2)
