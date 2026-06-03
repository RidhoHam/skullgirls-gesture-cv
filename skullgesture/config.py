from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "default_mapping.json"
RUNTIME_CONFIG_PATH = PROJECT_ROOT / "config" / "runtime_config.json"


@dataclass
class AppConfig:
    data: dict[str, Any]

    @property
    def game_exe_path(self) -> str:
        return self.data["game"].get("exe_path", "")

    @property
    def character(self) -> str:
        return self.data["runtime"].get("character", "Filia")

    @property
    def keys(self) -> dict[str, str]:
        return self.data["keys"]

    def key(self, logical_name: str) -> str:
        return self.keys.get(logical_name, logical_name)

    def save(self, path: Path = RUNTIME_CONFIG_PATH) -> None:
        path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")


def _deep_update(base: dict[str, Any], updates: dict[str, Any]) -> dict[str, Any]:
    for key, value in updates.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_update(base[key], value)
        else:
            base[key] = value
    return base


def load_config() -> AppConfig:
    default_data = json.loads(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))
    if RUNTIME_CONFIG_PATH.exists():
        runtime_data = json.loads(RUNTIME_CONFIG_PATH.read_text(encoding="utf-8"))
        default_data = _deep_update(default_data, runtime_data)
    return AppConfig(default_data)


def ask_and_save_runtime_config(config: AppConfig) -> AppConfig:
    exe_path = config.game_exe_path.strip()
    if not exe_path:
        print("\nMasukkan lokasi EXE Skullgirls 2nd Encore.")
        print("Contoh Steam: C:\\Program Files (x86)\\Steam\\steamapps\\common\\Skullgirls\\Skullgirls.exe")
        exe_path = input("Path EXE game: ").strip().strip('"')
        config.data["game"]["exe_path"] = exe_path

    character = config.character.strip() or "Filia"
    new_character = input(f"Pilih character profile [{character}]: ").strip()
    if new_character:
        config.data["runtime"]["character"] = new_character

    enable_input = input("Aktifkan input keyboard ke game? [y/N]: ").strip().lower() == "y"
    config.data["runtime"]["input_enabled"] = enable_input
    config.save()
    return config
