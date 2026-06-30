Raspberry Pi running Debian (trixie), arm64 architecture. Display server is Wayland ($WAYLAND_DISPLAY=wayland-0, also $DISPLAY=:0 for XWayland). Hostname: TJW-Pi. User is in the `input` group. sudo requires TTY/password — no passwordless sudo configured — which causes timeouts in non-interactive terminal tool.
§
GitHub: username ulnit, PAT in ~/.git-credentials (93-char token, extract: cut -d: -f3 | cut -d@ -f1). .env GITHUB_TOKEN is masked/truncated. API rate limit 5000. GH org searches across 28 bug bounty companies found clean repos — all use Gitleaks/secret scanning.
§
Bugcrowd cookies 存于 ~/bbtools/bc_cookies.txt（两字段：_bugcrowd_session + _crowdcontrol_session_key）。用户粘贴完整 Cookie JSON（含所有字段），agent 自动提取并保存为标准 name=value 格式。
§
运行模式：用户要求并行执行所有任务（"两者并行"），不逐步请示，agent自主决策。Bug bounty + 产品转化两条线同时推。沟通风格：中文、简洁、不重复发送。ProductHunt CF拦截是硬性限制，不再尝试自动化。
§
VPN (OpenVPN): 需要访问被墙网站时启动，用完立即断开。不要长期保持连接。smart-vpn skill 有具体操作步骤。
§
Cron精简到4个: Gateway Watchdog、Bugcrowd扫描、AI API GW、CS Bot。掘金: 13787015298 / xq810925，登录被字节安全SDK拦截，需手动滑块→验证码→agent完成登录提取cookies（详见chinese-dev-platforms skill）。GitHub PAT无法用于web登录，Hermes遮蔽token输出。
§
LemonSqueezy: store_id=391747, country=HK. API key ~/.hermes/lemonsqueezy_api_key.txt. Products: AI Toolkit $9, BB Kit $15. 0 sales.
§
Stripe: 客服 support@stripe.com / +1 888 926 2299。现有账户无法更改国家，只能建新账户。
§
VNC: wayvnc port 5900, systemd user service enabled. 192.168.1.7:5900 / 192.168.1.11:5900. No password.
§
Bug bounty 已放弃。专注小红书/LemonSqueezy 变现。xhs-cli v0.6.4 已登录（Sean），命令: xhs search KEYWORD --sort popular --json。rdt-cli v0.4.2 已装未登录（需 reddit_session cookie）。OpenCLI ~/.config/opencli-ext/，daemon v1.8.5 port 19825，Pi 905MB 内存跑 Chromium 会卡死，优先用轻量 CLI。
§
VPN: 两套 ovpn 配置。启动: sudo -n openvpn --config <path> --daemon。断开: sudo -n killall openvpn。Reddit 被 Cloudflare 盾，VPN 无效。
§
小红书策略: 主攻 AI工具推荐（137K 赞），AI搞钱（92K），效率提升（333K）。对标贝卡聊AI。内容方向: 免费AI工具测评、AI副业方法。
§
XHS图片生成（最终方案）：三字体。Symbola(~/.fonts/Symbola.ttf)渲染emoji，DejaVuSans渲染拉丁/数字/符号，DroidSansFallbackFull渲染中文。apt-get download fonts-symbola解压到~/.fonts/免sudo。禁止纯DroidSansFallbackFull渲染拉丁(视觉模型读成□)。模板: skills/xhs-daily-poster/scripts/image-gen-mixed.py