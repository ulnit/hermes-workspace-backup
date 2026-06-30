# Chinese Market Data APIs (from Pi)

**Golden rule**: Sina Finance is the most reliable free source from the Pi. East Money works intermittently. Tencent is a backup.

## Sina Finance JS API

- **URL**: `https://hq.sinajs.cn/list=CODE1,CODE2,...`
- **Encoding**: GBK — decode with `.decode("gbk", errors="ignore")`
- **Auth**: None
- **Rate limit**: Unknown, but ~50 symbols per request works reliably

### Response Format

```
var hq_str_sh000001="上证指数,open,prev_close,current,high,low,..."
var hq_str_sz399001="深证成指,open,prev_close,current,high,low,..."
```

Value positions: `name[0], open[1], prev_close[2], current[3], high[4], low[5]`

### Code Format

| Market | Prefix | Example |
|--------|--------|---------|
| Shanghai A | `sh` + 6 digits | `sh000001` (上证指数), `sh600519` (贵州茅台) |
| Shenzhen A | `sz` + 6 digits | `sz399001` (深证成指), `sz300750` (宁德时代) |
| HK | `hk` + 5 digits | `hk00700` (腾讯) — **AVOID, different format** |

### Working Symbol Reference

**Indices** (reliable):
- `sh000001` — 上证指数
- `sz399001` — 深证成指
- `sz399006` — 创业板指
- `sh000688` — 科创50
- `sh000300` — 沪深300

**Sector ETFs** (most work, some may return zeros when market closed):
- `sh512930` — AI人工智能 ETF
- `sh512480` — 半导体 ETF
- `sh516160` — 新能源 ETF
- `sh512010` — 医药 ETF
- `sh159732` — 消费电子 ETF
- `sh562500` — 机器人 ETF
- `sh588000` — 科创50 ETF
- `sh510300` — 沪深300 ETF

**Key Stocks** (all verified working):
- `sh600519` — 贵州茅台
- `sz300750` — 宁德时代
- `sz002594` — 比亚迪
- `sh688981` — 中芯国际
- `sh688256` — 寒武纪
- `sh688041` — 海光信息
- `sz002230` — 科大讯飞
- `sz000977` — 浪潮信息
- `sh603019` — 中科曙光

### Python Fetch Pattern

```python
import urllib.request, re

SINA = "https://hq.sinajs.cn/list="

def fetch(codes):
    url = SINA + ",".join(codes)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0",
        "Referer": "https://finance.sina.com.cn"
    })
    with urllib.request.urlopen(req, timeout=10) as r:
        return r.read().decode("gbk", errors="ignore")

def parse(line):
    m = re.search(r'"([^"]*)"', line)
    if not m: return None
    v = m.group(1).split(",")
    return {
        "name": v[0],
        "open": float(v[1] or 0),
        "prev_close": float(v[2] or 0),
        "price": float(v[3] or 0),
        "high": float(v[4] or 0),
        "low": float(v[5] or 0),
    }
```

## Tencent Finance (Backup)

- **URL**: `https://qt.gtimg.cn/q=sh000001,sz399001`
- **Encoding**: GBK
- **Response**: `v_sh000001="name~code~price~..."` (tilde-separated)
- **Status**: Works, but Sina is preferred (cleaner format)

## East Money (Unreliable — Avoid as Primary)

- **URL**: `https://push2.eastmoney.com/api/qt/ulist.np/get?fltt=2&secids=...`
- **Format**: JSON
- **Status**: Works intermittently from Pi. Rate-limited aggressively after 2-3 calls. Empty responses after rate limit kicks in. **DO NOT use for cron jobs** — use Sina instead.

## CoinGecko / Binance / Yahoo Finance

All return HTTP 000 (GFW-blocked) or timeout from the Pi. Not usable.

## Non-Working APIs

| API | Issue |
|-----|-------|
| CoinGecko | HTTP 000 (GFW) |
| Binance | HTTP 000 (GFW) |
| Yahoo Finance | HTTP 000 (GFW) |
| OKX | Empty response |
| NetEase Finance | Empty response |
| Hexun | Empty response |