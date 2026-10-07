import timm
import torch
import torch.nn as nn
from torchvision import models
from torchvision.models import MobileNet_V3_Small_Weights
from config import NUM_CLASSES, DEVICE, PRETRAINED, FREEZE_BACKBONE

# Construct EfficientNet-Lite0 framework combined with modified linear classification tracking layers.
# torchvision does not ship the TFLite-oriented "Lite" variant (it removes squeeze-and-excite and
# swaps Swish for ReLU6 so post-training INT8 quantization behaves well on-device), so this uses
# timm's "tf_efficientnet_lite0", which is a direct port of Google's original Lite0 weights.
def _build_efficientnet_lite0() -> nn.Module:
    model = timm.create_model("tf_efficientnet_lite0", pretrained=PRETRAINED)

    if FREEZE_BACKBONE:
        for param in model.parameters():
            param.requires_grad = False

    in_features = model.classifier.in_features
    model.classifier = nn.Sequential(
        nn.Linear(in_features, 256),
        nn.ReLU6(inplace=True),
        nn.Dropout(p=0.3),
        nn.Linear(256, NUM_CLASSES)
    )
    for param in model.classifier.parameters():
        param.requires_grad = True
    return model

# Construct MobileNetV3-Small architecture combined with high-speed lightweight output heads
def _build_mobilenet() -> nn.Module:
    if PRETRAINED:
        model = models.mobilenet_v3_small(weights=MobileNet_V3_Small_Weights.IMAGENET1K_V1)
    else:
        model = models.mobilenet_v3_small(weights=None)
        
    if FREEZE_BACKBONE:
        for param in model.parameters():
            param.requires_grad = False
            
    in_features = model.classifier[0].in_features
    model.classifier = nn.Sequential(
        nn.Linear(in_features, 256),
        nn.Hardswish(inplace=True),
        nn.Dropout(p=0.3),
        nn.Linear(256, NUM_CLASSES)
    )
    for param in model.classifier.parameters():
        param.requires_grad = True
    return model

# Internal mapping registry connecting keys to internal construction targets
_BUILDERS = {
    "mobilenet": _build_mobilenet,
    "efficientnet_lite0": _build_efficientnet_lite0,
}

# Sequential module layout tracking to map deep backbone fine-tuning execution checkpoints.
# timm's tf_efficientnet_lite0 exposes its 7 MBConv stages as model.blocks[0..6]; the last
# four are opened progressively, mirroring the mobilenet schedule below.
UNFREEZE_SCHEDULE = {
    "mobilenet": ["features.12", "features.11", "features.10", "features.9"],
    "efficientnet_lite0": ["blocks.6", "blocks.5", "blocks.4", "blocks.3"],
}

# Global factory controller orchestrating structural allocation of target deep model states
def build_model(model_name: str) -> nn.Module:
    if model_name not in _BUILDERS:
        raise ValueError(f"Invalid model_name: {model_name}")
    model = _BUILDERS[model_name]()
    model = model.to(DEVICE)
    return model

# Unfreeze target layer blocks by enabling gradient updates matching sub-module substrings
def unfreeze_layer(model: nn.Module, layer_name: str):
    for name, param in model.named_parameters():
        if layer_name in name:
            param.requires_grad = True

# Retrieve unfreezing target list sequences assigned for structural model configurations
def get_unfreeze_schedule(model_name: str) -> list:
    return UNFREEZE_SCHEDULE.get(model_name, [])

# Summarize tracking parameters, checking relative weight counts and file memory footprints
def get_model_summary(model: nn.Module) -> dict:
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    non_trainable = total_params - trainable_params
    memory_mb = (total_params * 4) / (1024 ** 2)
    return {
        "total_params": total_params,
        "trainable_params": trainable_params,
        "non_trainable": non_trainable,
        "memory_mb": round(memory_mb, 2),
    }