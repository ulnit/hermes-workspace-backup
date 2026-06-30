# Vision Model Configuration for Image Verification

## Current Setup

On this Pi, the vision model is configured in `~/.hermes/config.yaml`:

```yaml
auxiliary:
  vision:
    provider: custom:Dashscope-Qwen3.7
    model: qwen-max
```

## Model Compatibility

| Model | Vision Support | Chinese OCR | Latin OCR | Status |
|-------|---------------|-------------|-----------|--------|
| qwen-max | ✅ | ✅ | ✅ | ACTIVE |
| qwen3.7-plus | ✅ | ✅ | ⚠️ weak | Fallback |
| qwen-vl-max | ❌ blocked | - | - | API key denied |
| qwen-vl-plus | ❌ blocked | - | - | API key denied |

- `qwen-max` is used for vision_analyze calls
- `qwen-vl-*` models return "Model access denied" on this DashScope API key
- `qwen3.7-plus` also supports multimodal but has weaker Latin text OCR

## Config Change

```bash
hermes config set auxiliary.vision.model qwen-max
```

Changes take effect after gateway restart. The gateway cannot restart itself from within — run `hermes gateway restart` from a separate terminal.