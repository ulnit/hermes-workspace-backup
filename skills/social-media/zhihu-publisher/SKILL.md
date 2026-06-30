---
name: zhihu-publisher
description: 知乎自动发文——用 zhihu-cli.py 发专栏文章、回答问题、发想法
triggers:
  - 知乎发文、知乎发布
  - 知乎营销、知乎引流
  - zhihu post
---

# 知乎自动发文

## 工具

- **zhihu-cli.py**: `/home/sean/zhihu-cli.py`
- Cookie 文件: `~/zhihu_cookies.txt`
- 认证方式: 浏览器 cookies（Netscape 格式）

## Cookie 获取

用户需要手动操作一次（浏览器登录知乎 → 导出 cookies）：

1. Chrome 浏览器打开 `zhihu.com` 并登录
2. 安装扩展 [Get cookies.txt LOCALLY](https://chromewebstore.google.com/detail/get-cookiestxt-locally/cclelndahbckbenkjhflpdbgdldlbecc)
3. 点击扩展图标 → Export → 保存为 `~/zhihu_cookies.txt`

## 当前状态

⚠️ **知乎 API 有 x-zse-96 签名保护，直接调 API 发文章/回答/想法目前不可行。**

- ✅ **搜索功能正常**：`zhihu-cli.py search` 可通过 cookies 搜索问题
- ✅ **登录验证正常**：`zhihu-cli.py status` 可验证 cookie 有效性
- ❌ **发布功能被拦**：POST 到 pins/answers/articles 返回 400/422（签名验证失败）
- ⚠️ **browserless.io**：有账号但国内连 SFO 节点超时，暂不可用

### 务实工作流

1. 用 `zhihu-cli.py search` 搜热门问题
2. Agent 写好高质量回答草稿
3. 用户手动复制粘贴发布

## 命令

```bash
# 检查登录状态
python3 ~/zhihu-cli.py status

# 搜索热门问题
python3 ~/zhihu-cli.py search "AI工具" -n 10

# 发专栏文章
python3 ~/zhihu-cli.py article \
  --title "2026年必知的5个AI效率工具" \
  --file /tmp/article.md

# 回答问题
python3 ~/zhihu-cli.py answer \
  --qid 12345678 \
  --body "这是回答内容..."

# 发想法
python3 ~/zhihu-cli.py pin --body "今天发现了一个超好用的AI工具..."
```

## 内容策略

- **专栏文章**：AI工具教程、对比评测 → 引流到 LemonSqueezy
- **回答问题**：搜"AI工具推荐""程序员副业"等热门问题 → 回答里自然植入产品
- **想法**：每日 AI 资讯短动态 → 保持活跃度

## 搜索热门问题

```bash
python3 ~/zhihu-cli.py search "AI工具推荐" -n 10
python3 ~/zhihu-cli.py search "程序员副业" -n 10
python3 ~/zhihu-cli.py search "效率提升" -n 10
```

选择关注者多、回答少的问题，回答更容易被看到。

## Pitfalls

- Cookie 过期需重新导出（通常 1-2 周）
- 知乎专栏需要先手动创建一个
- 回答不要太硬广，先提供价值再自然植入
- 频率控制在每天 1-2 篇
- **Cookie 指纹绑定**：知乎 cookie 绑定浏览器指纹。从本地 Chrome 导出的 cookie 在云端浏览器（Steel.dev/browserless）中无效——知乎会检测 IP/指纹不匹配。目前无法完全自动化发文。
- **Steel.dev API**：auth header 是 `steel-api-key` 不是 `Authorization: Bearer`。Scrape 端点从国内走需 30-60s 超时。详见 `references/steel-dev-api.md`。
- **当前策略**：用 zhihu-cli.py 搜热门问题 → 写好回答草稿 → 用户手动复制粘贴发布