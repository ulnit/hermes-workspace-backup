---
name: xiaohongshu-content
description: 小红书内容创作与变现——用 xhs-cli 研究热门话题、AI 批量生成内容、引流到产品变现。
triggers:
  - 小红书内容创作、发布、运营
  - 小红书变现、搞钱
  - xhs-cli 使用、搜索、分析
  - 小红书热门话题研究
---

# 小红书内容创作与变现

## 工具

- **xhs-cli** v0.6.4: `~/.local/share/xhs-cli-venv/bin/xhs`（已登录，用户 Sean）
- 搜索命令: `xhs search KEYWORD --sort popular --json`

## 目标领域（按热度排序）

| 领域 | 平均点赞 | 收藏率 | 竞争 | 策略 |
|------|----------|--------|------|------|
| AI工具推荐 | 137K | 极高 | 中 | 主攻，对标贝卡聊AI（209K赞+250K收藏） |
| AI搞钱 | 92K | 高 | 低 | 差异化，AI副业方法 |
| 效率提升 | 333K | 极高 | 高 | 流量池，AI+效率结合 |

## 内容方向

1. **AI工具测评/推荐**: "2026年必知的5个免费AI工具"
2. **AI副业方法**: "用AI自动化赚到第一笔钱"
3. **效率提升**: "这3个AI工具让我每天省2小时"

## 运营节奏

- 每日 2-3 篇，保持稳定更新
- 选题先用 `xhs search` 验证热度
- 对标爆款结构：标题党 + 干货 + 互动引导
- 引流到 LemonSqueezy 产品（AI Toolkit $9）

## 变现路径

1. 流量 → LemonSqueezy 产品页
2. 积累粉丝 → 接品牌合作
3. 知识付费 → AI课程/教程

## Pitfalls

- 不要直接搬运内容，会被限流
- 标题要吸引人但不能太标题党（会被举报）
- 图片要原创或二次加工，不能直接用网图
- **图片生成**: 见 `xhs-daily-poster` skill 的 Image Generation 章节。核心：三字体方案（Symbola渲染emoji + DejaVuSans渲染拉丁/数字 + DroidSansFallbackFull渲染中文）。Symbola 需通过 `apt-get download fonts-symbola` 安装到 `~/.fonts/`。禁用方括号`[]`做图标（视觉模型读成□）。
- **分析竞品封面图时**：如果视觉模型返回中文□乱码，可能是原图用了不支持中文的字体，也可能是视觉模型OCR能力有限。当前用 `qwen-max` 做视觉识别（`auxiliary.vision.model`），`qwen-vl-max` 被 API key 拦截不可用。
- **知识驱动内容**: 内容创作前先从互联网收集最新资讯（HackerNews/Reddit/arXiv），沉淀到知识库后再生成独特角度，避免内容同质化