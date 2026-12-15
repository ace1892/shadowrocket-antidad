#!/usr/bin/env python3
"""
校验上游规则源：可达性 + 内容漂移。

漂移判定用「字节数 + 条数」双指标 —— 规则集每天更新，sha256 必然变，
所以不用哈希做判据；只有**条数变化超过阈值**或**字节数缩水**才提示。

用法：
  python3 scripts/verify.py                 # 报告，非 0 退出表示有异常
  python3 scripts/verify.py --update-baseline   # 把当前实测写回 sources.json
  python3 scripts/verify.py --quiet         # 只在异常时输出（给 Actions 用）

只用标准库，CI 里不需要装任何依赖。
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT / "sources.json"
CST = timezone(timedelta(hours=8))

# 条数相对基线变化超过这个比例就提示（规则集日常会有小波动）
DRIFT_RATIO = 0.15
# 字节数缩水超过这个比例视为异常（上游被清空 / 换格式）
SHRINK_RATIO = 0.30
TIMEOUT = 30

# 重试策略。远端全在 jsDelivr 上，实测会偶发 403 / 连接重置，同一个 URL
# 隔几秒再取就恢复。2026-10-20 ~ 2026-11-14 的五次 CI 失败全是这种瞬时抖动：
# 每次挂的源都不同，下一次运行自愈，而且同时段 build-modules 33/33 全成功
# （说明上游文件本身好好的）。没有退避的重试等于没重试 —— 三次请求在同一瞬间
# 打完，CDN 抖 2 秒就三次全落空。
RETRIES = 3
BACKOFF = (5, 15)          # 第 2 次尝试前等 5s，第 3 次前等 15s
# 这两个是「文件真的没了」（上游删了规则集 / 改了路径），重试只会把一条明确
# 结论延迟 20 秒，故立即判死。
NON_RETRYABLE = (404, 410)


def fetch(url: str):
    """拉一个 URL。瞬时故障（403 / 5xx / 连接异常）按 BACKOFF 退避重试。

    404 / 410 立即抛出 —— 那是「上游真删了」，不是抖动。

    注意：本函数**不重试** HTTP 200 但内容为空的情况，那是 verify.py 上层
    的条数判据该管的事，不该在传输层把「空文件」当成「取不到」。
    """
    last = None
    for attempt in range(RETRIES):
        if attempt:
            wait = BACKOFF[min(attempt - 1, len(BACKOFF) - 1)]
            print(f"    · 重试 {attempt + 1}/{RETRIES}（{wait}s 后）：{url}", file=sys.stderr)
            time.sleep(wait)
        req = urllib.request.Request(url, headers={
            "User-Agent": "shadowrocket-antidad-verify/1.0",
            # 加 Cache-Control 是为了绕开中间缓存拿到回源内容；副作用是 jsDelivr
            # 可能更保守地限流，重试因此更有必要。
            "Cache-Control": "no-cache",
        })
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                raw = resp.read()
                return resp.status, raw
        except urllib.error.HTTPError as exc:
            if exc.code in NON_RETRYABLE:
                raise
            last = exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = exc
    raise last


def count_entries(kind: str, raw: bytes) -> int:
    text = raw.decode("utf-8", errors="replace")
    if kind == "DOMAIN-SET":
        n = 0
        for line in text.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                n += 1
        return n
    n = 0
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "," in line:
            n += 1
    return n


def n_inline(rules) -> int:
    """内联源的条数 = 非注释行。注释行用来给生成出来的模块写说明，不算规则。"""
    return sum(1 for r in rules if r.strip() and not r.strip().startswith("#"))


def check_script_urls(urls):
    """逐个探测 script-path 目标。

    重试与退避统一由 fetch() 负责 —— 原先这里是「连打三次、中间不睡」，
    和 fetch() 各管一套策略，等于两处都不够用。现在只有一个策略来源。

    远端 JS 是「静默死亡」的另一个入口 —— 规则在、模块在，脚本却拉不到，
    App 广告照旧。脚本没法内联（体积大），只能靠这里盯着。
    """
    bad = []
    for u in urls:
        try:
            status, _raw = fetch(u)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            bad.append(f"{u} ← {exc}")
            continue
        if status != 200:
            bad.append(f"{u} ← HTTP {status}")
    return bad


def check_vendored(entries):
    """校验自持副本（sources.json 的 vendored 字段）在仓库里且指纹未变。

    自持副本是「静默死亡」的终极解法 —— 但它一旦被人误删、误改，
    规则会以同样的方式失效，而且不会再有任何上游信号可依赖。
    所以这里盯的是自己：文件在不在、字节数与登记值是否一致。
    """
    bad = []
    for v in entries:
        path = ROOT / v["file"]
        if not path.exists():
            bad.append(f"{v['file']} 不存在（自持副本被删除 → 对应 script-path 会 404）")
            continue
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()[:16]
        if len(raw) != v.get("file_bytes"):
            bad.append(f"{v['file']} 字节 {v.get('file_bytes'):,} → {len(raw):,}")
        if digest != v.get("file_sha256_16"):
            bad.append(f"{v['file']} sha256 {v.get('file_sha256_16')} → {digest}")
    return bad


def main() -> int:
    quiet = "--quiet" in sys.argv
    update = "--update-baseline" in sys.argv
    doc = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    problems: list[str] = []
    stamp = datetime.now(CST).strftime("%Y-%m-%d %H:%M (UTC+8)")

    if not quiet:
        print(f"上游规则源校验 · {stamp}\n")
        print(f"{'状态':<6}{'条数':>9}{'字节':>11}  {'名称'}")

    for src in doc["sources"]:
        base = src["measured"]
        # verify=local：url 只是「出处」，不是规则本体 —— 内联源常常只取了上游的一个子集
        # （例如开屏补丁只从 NoAd 里挑 9 条），拿上游文件的条数去比会误判成漂移。
        # 这类源只做本地自洽校验：sources.json 里登记的条数必须等于 rules 数组长度。
        if src.get("verify") == "local":
            n = n_inline(src.get("rules", []))
            ok = (n == base["entries"])
            if not ok:
                problems.append(
                    f"{src['id']}: 内联条数登记 {base['entries']} 条，实际 {n} 条 —— sources.json 自相矛盾")
            if not quiet or not ok:
                print(f"{'OK' if ok else 'BAD':<6}{n:>9,}{'—':>11}  {src['name']}（内联，仅本地校验）")
            for msg in check_script_urls(src.get("script_urls", [])):
                problems.append(f"{src['id']}: script-path 不可达 — {msg}")
                print(f"{'BAD':<6}{'-':>9}{'-':>11}  script-path 不可达  {msg}")
            for msg in check_vendored(src.get("vendored", [])):
                problems.append(f"{src['id']}: 自持副本异常 — {msg}")
                print(f"{'BAD':<6}{'-':>9}{'-':>11}  自持副本异常  {msg}")
            continue
        try:
            status, raw = fetch(src["url"])
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            problems.append(f"{src['id']}: 不可达 — {exc}")
            print(f"{'FAIL':<6}{'-':>9}{'-':>11}  {src['name']}  ← {exc}")
            continue

        entries = count_entries(src["kind"], raw)
        size = len(raw)
        digest = hashlib.sha256(raw).hexdigest()[:16]

        flag = "OK"
        if status != 200:
            flag = "BAD"
            problems.append(f"{src['id']}: HTTP {status}")
        elif entries < base["entries"] * (1 - DRIFT_RATIO):
            flag = "DRIFT"
            problems.append(
                f"{src['id']}: 条数 {base['entries']:,} → {entries:,}"
                f"（降幅 {1 - entries / base['entries']:.0%}，超过 {DRIFT_RATIO:.0%} 阈值）")
        elif size < base["bytes"] * (1 - SHRINK_RATIO):
            flag = "DRIFT"
            problems.append(
                f"{src['id']}: 字节 {base['bytes']:,} → {size:,}"
                f"（缩水 {1 - size / base['bytes']:.0%}）")

        if not quiet or flag != "OK":
            print(f"{flag:<6}{entries:>9,}{size:>11,}  {src['name']}")
        if update:
            base.update(entries=entries, bytes=size, sha256_16=digest)

    if update:
        doc["measured_at"] = datetime.now(CST).strftime("%Y-%m-%d")
        SOURCES_FILE.write_text(
            json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not quiet:
            print("\nsources.json 基线已更新。")

    if problems:
        print("\n发现异常：")
        for p in problems:
            print(f"  · {p}")
        return 1
    if not quiet:
        print("\n全部正常。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
