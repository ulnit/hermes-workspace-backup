---
name: bailian-image-gen
description: Use for Bailian/DashScope text-to-image and vision review.
version: 1.0.0
author: sean
license: MIT
tags: [dashscope, bailian, image-generation, wan, text-to-image, vision]
triggers:
  - 百炼生图
  - dashscope 图片生成
  - wan2.7 文生图
  - 文生图
  - AI生图
  - 生成封面图
metadata:
  hermes:
    tags: [dashscope, bailian, image-generation, vision]
    related_skills: [xhs-daily-poster]
---

# 阿里云百炼 文生图（DashScope）

## When to Use

- 需要调用百炼/DashScope 生成图片时（封面图、产品图、配图）
- 需要用视觉模型审图/描述图片时
- 遇到 "url error" 或 404 报错时（端点用错了）

> 2026-08-09 实测验证。API key: 存放于 `~/.hermes/dashscope_api_key.txt`（勿硬编码进脚本）

## ⚠️ 最关键：正确端点

图片生成**必须**用 multimodal-generation 端点，其他端点全部失败：

| 端点 | 结果 |
|------|------|
| ✅ `https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation` | **正确** |
| ❌ `/api/v1/services/aigc/text2image/image-synthesis` | url error (400) |
| ❌ `/compatible-mode/v1/images/generations` | 404 |
| ❌ `/compatible-mode/v1/chat/completions` + image模型 | 429/不支持 |

## 调用模板（复制即用）

```bash
curl -s --max-time 90 "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation" \
  -H "Authorization: Bearer $(cat ~/.hermes/dashscope_api_key.txt)" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "wan2.7-image-pro",
    "input": {"messages": [{"role": "user", "content": [{"text": "提示词写在这里"}]}]},
    "parameters": {"size": "1024*1024"}
  }'
```

返回结构：`output.choices[0].message.content[0].image` = OSS 临时 URL。

**⚠️ OSS URL 有效期约 24 小时，生成后立即下载：**

```bash
python3 -c "
import json, subprocess
d = json.load(open('/tmp/gen_result.json'))
url = d['output']['choices'][0]['message']['content'][0]['image']
subprocess.run(['curl', '-s', '-o', '/path/to/output.png', url], timeout=60)
print('saved')
"
```

## 可用模型（2026-08-09 实测）

### 图片生成
| 模型 | 状态 | 说明 |
|------|------|------|
| `wan2.7-image-pro` | ✅ **首选** | 锐度最高(619)，光影/细节最好 |
| `wan2.7-image` | ✅ | 标准版，稍快 |
| `qwen-image-2.0-pro` | ✅ | 偏柔和(锐度367)，适合插画风 |
| `qwen-image-2.0` | ✅ | 标准版 |
| `qwen-image-3.0-pro` | ⛔ AccessDenied | 需控制台开通 |
| `qwen-image-max` | ⛔ AccessDenied | 需控制台开通 |
| `z-image-turbo` | ⛔ AccessDenied | 需控制台开通 |

### 视觉理解（审图/描述图片）
| 模型 | 状态 | 说明 |
|------|------|------|
| `qwen3-vl-flash` | ✅ | 快速审图，首选 |
| `qwen3-vl-plus` | ✅ | 更细致分析 |
| `qwen-vl-max` / `qwen-vl-plus` | ⛔ | AccessDenied，需开通 |

视觉调用（OpenAI兼容端点）：
```bash
curl -s "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions" \
  -H "Authorization: Bearer $(cat ~/.hermes/dashscope_api_key.txt)" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3-vl-flash",
    "messages": [{"role": "user", "content": [
      {"type": "image_url", "image_url": {"url": "https://图片URL或data:image/jpeg;base64,..."}},
      {"type": "text", "text": "描述这张图/检查质量问题"}
    ]}]
  }'
```

## 不存在的模型（勿用，不在百炼）

- `wan2.6-t2i` — 百炼只有 wan2.7
- `kling/*` — 可灵是快手产品，不在百炼
- `vidu/*` — Vidu 是生数科技产品，不在百炼

## Pitfalls

1. **速率限制**：连续调用易触发 429，每次调用间 `sleep 10`+
2. **size 格式**：用 `*` 不是 `x`。已验证可用：`1024*1024`、`1080*1440`（XHS竖版）、`1024*1344`、`960*1280`
3. **不要用 X-DashScope-Async header** — 该端点同步返回，加 async header 反而报错
4. **compatible-mode/v1/models 列表里有 ≠ 有权限调用** — 列表含 236 个模型，但部分返回 AccessDenied，必须实测
5. **base64 传图给视觉模型**：先缩到 512px 再 base64，否则请求体过大
6. **prompt 技巧**：中文提示词效果好；加"高质量、细节丰富、光影自然"可提升画质

## 快速验证命令

```bash
# 一行测试（返回含 image URL 即成功）
curl -s "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation" \
  -H "Authorization: Bearer $(cat ~/.hermes/dashscope_api_key.txt)" \
  -H "Content-Type: application/json" \
  -d '{"model":"wan2.7-image-pro","input":{"messages":[{"role":"user","content":[{"text":"测试图"}]}]},"parameters":{"size":"1024*1024"}}' | python3 -c "import json,sys; d=json.load(sys.stdin); print('✅' if 'choices' in d.get('output',{}) else '❌ '+str(d)[:200])"
```

## 应用场景

- XHS 发文封面：wan2.7-image-pro 生成背景 → PIL 叠加文字（字体 Noto Sans CJK SC index=3）
- 图片质量审查：qwen3-vl-flash 检查畸形/乱码/方框
- 产品图：LemonSqueezy 产品页配图
