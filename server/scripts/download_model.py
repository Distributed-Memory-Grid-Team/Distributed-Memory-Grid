import os
import argparse
from pathlib import Path

from huggingface_hub import snapshot_download


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL_DIR = PROJECT_ROOT / "models" / "downloaded"


def download_model(
    model_id: str,
    destination: Path,
    revision: str | None = None,
    token: str | None = None,
):
    destination.mkdir(parents=True, exist_ok=True)

    print("=" * 55)
    print("DISTRIBUTED MEMORY GRID - MODEL DOWNLOADER")
    print("=" * 55)
    print(f"Model: {model_id}")
    print(f"Destination: {destination}")
    print("Downloading model files...")
    print("=" * 55)

    downloaded_path = snapshot_download(
        repo_id=model_id,
        local_dir=str(destination),
        revision=revision,
        token=token,
    )

    print("\nModel downloaded successfully.")
    print(f"Local path: {downloaded_path}")
    print("=" * 55)

    return downloaded_path


def main():
    parser = argparse.ArgumentParser(
        description="Download a Hugging Face model"
    )

    parser.add_argument(
        "--model",
        default="sshleifer/tiny-gpt2",
        help="Hugging Face model repository ID.",
    )

    parser.add_argument(
        "--output",
        default=str(DEFAULT_MODEL_DIR),
        help="Local destination directory.",
    )

    parser.add_argument(
        "--revision",
        default=None,
        help="Optional model revision or commit.",
    )

    args = parser.parse_args()

    token = os.getenv("HF_TOKEN")

    download_model(
        model_id=args.model,
        destination=Path(args.output),
        revision=args.revision,
        token=token,
    )


if __name__ == "__main__":
    main()