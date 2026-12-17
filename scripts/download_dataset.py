
import json
from pathlib import Path

from huggingface_hub import snapshot_download

ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT_DIR / "config" / "dataset.json"


def load_config() -> dict:
    with CONFIG_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def download_dataset() -> None:
    config = load_config()

    destination = ROOT_DIR / config["local_dir"]

    snapshot_download(
        repo_id=config["repo_id"],
        repo_type=config["repo_type"],
        # null en config/dataset.json = descargar la revisión por defecto (main).
        # Pon un SHA completo si quieres fijar una versión concreta del dataset.
        revision=config.get("revision"),
        local_dir=destination,
    )

    print(f"Dataset downloaded to: {destination}")


if __name__ == "__main__":
    download_dataset()
