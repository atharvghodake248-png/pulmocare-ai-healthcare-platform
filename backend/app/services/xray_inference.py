"""ConvNeXtV2-Tiny Chest X-Ray AI Inference Module.

Matches the training configuration in 02_create_dataloader.py and 03_train_convnextv2.py:
- Architecture: timm ConvNeXtV2-Tiny (15-class multi-label head, sigmoid probabilities)
- Preprocessing: RGB -> Resize((224, 224)) -> ToTensor -> ImageNet Normalize
- Checkpoint path is configurable via XRAY_MODEL_PATH environment variable.
- Never fabricates predictions if the model file is missing or cannot be loaded.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from PIL import Image

from app.config import get_settings


def _download_model_if_needed(local_path: str, model_url: str, default_filename: str) -> Optional[Path]:
    """Returns a local Path if file exists, or downloads from model_url into STORAGE_ROOT/models_cache."""
    if local_path.strip():
        p = Path(local_path.strip())
        if p.is_file() or (p.is_dir() and (p / "data.pkl").is_file()):
            return p

    url = model_url.strip()
    if not url:
        return Path(local_path.strip()) if local_path.strip() else None

    cache_dir = get_settings().storage_path / "models_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / default_filename
    if target.is_file():
        return target

    import httpx
    tmp = cache_dir / f"{default_filename}.part"
    with httpx.stream("GET", url, follow_redirects=True, timeout=300.0) as resp:
        resp.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in resp.iter_bytes(chunk_size=1024 * 1024):
                f.write(chunk)
    tmp.replace(target)
    return target

XRAY_LABELS: List[str] = [
    "Atelectasis",
    "Cardiomegaly",
    "Effusion",
    "Infiltration",
    "Mass",
    "Nodule",
    "Pneumonia",
    "Pneumothorax",
    "Consolidation",
    "Edema",
    "Emphysema",
    "Fibrosis",
    "Pleural_Thickening",
    "Hernia",
    "No Finding",
]

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

PRELIMINARY_NOTICE = "AI trained model prediction."

LIMITATIONS_EXPLANATION = ""


@dataclass
class XrayInferenceResult:
    status: str  # "completed" | "model_unavailable" | "failed"
    model_name: str
    model_version: str
    labels: List[str]
    scores: Optional[Dict[str, float]]
    top_finding: Optional[str]
    analyzed_at: datetime
    limitations_notice: str
    error_message: Optional[str] = None


class ConvNeXtV2XrayService:
    """Lazy-loading, thread-safe-friendly wrapper for ConvNeXtV2-Tiny chest X-ray inference."""

    def __init__(self) -> None:
        self._model = None
        self._loaded_path: Optional[str] = None
        self._device = None
        self._model_version: str = "unloaded"
        self._model_name: str = get_settings().XRAY_MODEL_NAME

    def _resolve_device(self, torch_mod):
        pref = get_settings().XRAY_DEVICE.lower().strip()
        if pref == "cuda" and torch_mod.cuda.is_available():
            return torch_mod.device("cuda")
        if pref == "cpu":
            return torch_mod.device("cpu")
        return torch_mod.device("cuda" if torch_mod.cuda.is_available() else "cpu")

    def get_status(self) -> Dict[str, Any]:
        settings = get_settings()
        model_path_str = settings.XRAY_MODEL_PATH.strip()
        model_url_str = settings.XRAY_MODEL_URL.strip()
        if not model_path_str and not model_url_str:
            return {
                "configured": False,
                "model_exists": False,
                "model_path": None,
                "model_name": settings.XRAY_MODEL_NAME,
                "labels": XRAY_LABELS,
                "message": "XRAY_MODEL_PATH and XRAY_MODEL_URL are not configured.",
            }
        cache_file = settings.storage_path / "models_cache" / "best_convnextv2.pth"
        p = Path(model_path_str) if model_path_str else cache_file
        local_exists = p.is_file()
        return {
            "configured": True,
            "model_exists": local_exists or bool(model_url_str),
            "cached_locally": local_exists,
            "model_path": str(p) if local_exists else model_url_str,
            "model_name": settings.XRAY_MODEL_NAME,
            "loaded": self._model is not None and self._loaded_path == str(p),
            "model_version": self._model_version,
            "labels": XRAY_LABELS,
        }

    def _ensure_loaded(self) -> Optional[str]:
        """Loads the PyTorch checkpoint if configured. Returns an error string if unavailable."""
        settings = get_settings()
        model_path_str = settings.XRAY_MODEL_PATH.strip()
        model_url_str = settings.XRAY_MODEL_URL.strip()
        if not model_path_str and not model_url_str:
            return (
                "X-ray AI model path is not configured (XRAY_MODEL_PATH and XRAY_MODEL_URL are empty). "
                "Please place your .pth checkpoint and set XRAY_MODEL_PATH or XRAY_MODEL_URL in .env."
            )

        try:
            ckpt_path = _download_model_if_needed(model_path_str, model_url_str, "best_convnextv2.pth")
        except Exception as exc:
            return f"Failed to download ConvNeXtV2 checkpoint from XRAY_MODEL_URL: {exc}"

        if ckpt_path is None or not ckpt_path.is_file():
            return (
                f"Configured X-ray model checkpoint was not found at '{ckpt_path}'. "
                "Verify XRAY_MODEL_PATH or XRAY_MODEL_URL."
            )

        if self._model is not None and self._loaded_path == str(ckpt_path):
            return None

        try:
            import timm
            import torch
        except ImportError as exc:
            return f"Required ML dependencies (torch, timm) are not installed: {exc}"

        try:
            device = self._resolve_device(torch)
            ckpt = torch.load(str(ckpt_path), map_location=device, weights_only=False)

            if isinstance(ckpt, dict) and "model_state_dict" in ckpt:
                state_dict = ckpt["model_state_dict"]
                ckpt_labels = ckpt.get("label_names")
                if ckpt_labels is not None and list(ckpt_labels) != XRAY_LABELS:
                    return (
                        "Checkpoint label_names do not match expected 15 chest X-ray labels. "
                        f"Found: {ckpt_labels}"
                    )
                model_name = ckpt.get("model_name") or settings.XRAY_MODEL_NAME
                epoch = ckpt.get("epoch", "unknown")
                best_auc = ckpt.get("best_val_auc")
                auc_str = f", val_auc={best_auc:.4f}" if isinstance(best_auc, (int, float)) else ""
                version = f"{ckpt_path.name} (epoch={epoch}{auc_str})"
            elif isinstance(ckpt, dict):
                state_dict = ckpt
                model_name = settings.XRAY_MODEL_NAME
                version = ckpt_path.name
            else:
                return "Unsupported checkpoint format: expected a state_dict dictionary."

            model = timm.create_model(model_name, pretrained=False, num_classes=len(XRAY_LABELS))
            model.load_state_dict(state_dict, strict=True)
            model.to(device)
            model.eval()

            self._model = model
            self._device = device
            self._loaded_path = str(ckpt_path)
            self._model_name = model_name
            self._model_version = version
            return None
        except Exception as exc:
            self._model = None
            self._loaded_path = None
            return f"Failed to load ConvNeXtV2 checkpoint: {exc}"

    def analyze_image(self, image_path: Path) -> XrayInferenceResult:
        now = datetime.now(timezone.utc)
        load_error = self._ensure_loaded()
        if load_error:
            return XrayInferenceResult(
                status="model_unavailable",
                model_name=get_settings().XRAY_MODEL_NAME,
                model_version="unavailable",
                labels=XRAY_LABELS,
                scores=None,
                top_finding=None,
                analyzed_at=now,
                limitations_notice=PRELIMINARY_NOTICE,
                error_message=load_error,
            )

        try:
            import torch
            from torchvision import transforms

            image_size = get_settings().XRAY_IMAGE_SIZE
            transform = transforms.Compose(
                [
                    transforms.Resize((image_size, image_size)),
                    transforms.ToTensor(),
                    transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
                ]
            )

            with Image.open(image_path) as img:
                rgb_img = img.convert("RGB")
                tensor = transform(rgb_img).unsqueeze(0).to(self._device)

            with torch.no_grad():
                logits = self._model(tensor)
                probs = torch.sigmoid(logits).squeeze(0).float().cpu().tolist()

            scores = {label: round(float(prob), 4) for label, prob in zip(XRAY_LABELS, probs)}
            sorted_items = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            top_finding = sorted_items[0][0] if sorted_items else None

            return XrayInferenceResult(
                status="completed",
                model_name=self._model_name,
                model_version=self._model_version,
                labels=XRAY_LABELS,
                scores=scores,
                top_finding=top_finding,
                analyzed_at=now,
                limitations_notice=PRELIMINARY_NOTICE,
            )
        except Exception as exc:
            return XrayInferenceResult(
                status="failed",
                model_name=self._model_name,
                model_version=self._model_version,
                labels=XRAY_LABELS,
                scores=None,
                top_finding=None,
                analyzed_at=now,
                limitations_notice=PRELIMINARY_NOTICE,
                error_message=f"Inference error: {exc}",
            )


xray_service = ConvNeXtV2XrayService()


DENSENET_14_LABELS: List[str] = XRAY_LABELS[:14]


class DenseNet121XrayService:
    """Lazy-loading wrapper for DenseNet121 14-class chest X-ray inference (supports .pth or unzipped PyTorch dir)."""

    def __init__(self) -> None:
        self._model = None
        self._loaded_path: Optional[str] = None
        self._device = None
        self._model_version: str = "unloaded"
        self._model_name: str = get_settings().DENSENET_MODEL_NAME

    def _resolve_device(self, torch_mod):
        pref = get_settings().XRAY_DEVICE.lower().strip()
        if pref == "cuda" and torch_mod.cuda.is_available():
            return torch_mod.device("cuda")
        if pref == "cpu":
            return torch_mod.device("cpu")
        return torch_mod.device("cuda" if torch_mod.cuda.is_available() else "cpu")

    def get_status(self) -> Dict[str, Any]:
        settings = get_settings()
        path_str = settings.DENSENET_MODEL_PATH.strip()
        url_str = settings.DENSENET_MODEL_URL.strip()
        if not path_str and not url_str:
            return {
                "configured": False,
                "model_exists": False,
                "model_path": None,
                "model_name": settings.DENSENET_MODEL_NAME,
                "labels": DENSENET_14_LABELS,
                "message": "DENSENET_MODEL_PATH and DENSENET_MODEL_URL are not configured.",
            }
        cache_file = settings.storage_path / "models_cache" / "best_model_densenet.pth"
        p = Path(path_str) if path_str else cache_file
        local_exists = p.is_file() or (p.is_dir() and (p / "data.pkl").is_file())
        return {
            "configured": True,
            "model_exists": local_exists or bool(url_str),
            "cached_locally": local_exists,
            "model_path": str(p) if local_exists else url_str,
            "model_name": settings.DENSENET_MODEL_NAME,
            "loaded": self._model is not None and self._loaded_path == str(p),
            "model_version": self._model_version,
            "labels": DENSENET_14_LABELS,
        }

    def _ensure_loaded(self) -> Optional[str]:
        settings = get_settings()
        path_str = settings.DENSENET_MODEL_PATH.strip()
        url_str = settings.DENSENET_MODEL_URL.strip()
        if not path_str and not url_str:
            return "DENSENET_MODEL_PATH and DENSENET_MODEL_URL are empty in .env."
        try:
            ckpt_path = _download_model_if_needed(path_str, url_str, "best_model_densenet.pth")
        except Exception as exc:
            return f"Failed to download DenseNet121 checkpoint from DENSENET_MODEL_URL: {exc}"
        is_unzipped = ckpt_path is not None and ckpt_path.is_dir() and (ckpt_path / "data.pkl").is_file()
        if ckpt_path is None or (not ckpt_path.is_file() and not is_unzipped):
            return f"DenseNet121 checkpoint not found at '{ckpt_path}'."
        if self._model is not None and self._loaded_path == str(ckpt_path):
            return None

        try:
            import io
            import zipfile
            import torch
            import torch.nn as nn
            from torchvision import models
        except ImportError as exc:
            return f"Required ML dependencies not installed: {exc}"

        try:
            device = self._resolve_device(torch)
            if is_unzipped:
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w") as zf:
                    for f in ckpt_path.rglob("*"):
                        if f.is_file():
                            zf.write(f, f"archive/{f.relative_to(ckpt_path).as_posix()}")
                buf.seek(0)
                sd = torch.load(buf, map_location=device, weights_only=True)
            else:
                ckpt = torch.load(str(ckpt_path), map_location=device, weights_only=True)
                sd = ckpt.get("model_state_dict", ckpt) if isinstance(ckpt, dict) else ckpt

            clean_sd = {k.removeprefix("densenet."): v for k, v in sd.items()}
            model = models.densenet121(weights=None)
            model.classifier = nn.Sequential(
                nn.Dropout(0.3),
                nn.Linear(1024, 512),
                nn.BatchNorm1d(512),
                nn.ReLU(),
                nn.Dropout(0.3),
                nn.Linear(512, len(DENSENET_14_LABELS)),
            )
            model.load_state_dict(clean_sd, strict=True)
            model.to(device)
            model.eval()

            self._model = model
            self._device = device
            self._loaded_path = str(ckpt_path)
            self._model_name = settings.DENSENET_MODEL_NAME
            self._model_version = f"{ckpt_path.name} (14-class)"
            return None
        except Exception as exc:
            self._model = None
            self._loaded_path = None
            return f"Failed to load DenseNet121 checkpoint: {exc}"

    def analyze_image(self, image_path: Path) -> XrayInferenceResult:
        now = datetime.now(timezone.utc)
        load_error = self._ensure_loaded()
        if load_error:
            return XrayInferenceResult(
                status="model_unavailable",
                model_name=get_settings().DENSENET_MODEL_NAME,
                model_version="unavailable",
                labels=DENSENET_14_LABELS,
                scores=None,
                top_finding=None,
                analyzed_at=now,
                limitations_notice=PRELIMINARY_NOTICE,
                error_message=load_error,
            )

        try:
            import torch
            from torchvision import transforms

            image_size = get_settings().XRAY_IMAGE_SIZE
            transform = transforms.Compose(
                [
                    transforms.Resize((image_size, image_size)),
                    transforms.ToTensor(),
                    transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
                ]
            )
            with Image.open(image_path) as img:
                rgb_img = img.convert("RGB")
                tensor = transform(rgb_img).unsqueeze(0).to(self._device)

            with torch.no_grad():
                logits = self._model(tensor)
                probs = torch.sigmoid(logits).squeeze(0).float().cpu().tolist()

            scores = {label: round(float(prob), 4) for label, prob in zip(DENSENET_14_LABELS, probs)}
            sorted_items = sorted(scores.items(), key=lambda x: x[1], reverse=True)
            top_finding = sorted_items[0][0] if sorted_items else None

            return XrayInferenceResult(
                status="completed",
                model_name=self._model_name,
                model_version=self._model_version,
                labels=DENSENET_14_LABELS,
                scores=scores,
                top_finding=top_finding,
                analyzed_at=now,
                limitations_notice=PRELIMINARY_NOTICE,
            )
        except Exception as exc:
            return XrayInferenceResult(
                status="failed",
                model_name=self._model_name,
                model_version=self._model_version,
                labels=DENSENET_14_LABELS,
                scores=None,
                top_finding=None,
                analyzed_at=now,
                limitations_notice=PRELIMINARY_NOTICE,
                error_message=f"Inference error: {exc}",
            )


densenet_service = DenseNet121XrayService()


def analyze_with_model(image_path: Path, model_choice: str = "convnextv2") -> XrayInferenceResult:
    if model_choice == "densenet121":
        return densenet_service.analyze_image(image_path)
    return xray_service.analyze_image(image_path)

