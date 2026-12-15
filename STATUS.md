# 上游校验状态

最近一次运行：2026-12-15 19:55 UTC

```
上游规则源校验 · 2026-12-16 03:55 (UTC+8)

状态           条数         字节  名称
OK      101,921  2,052,168  anti-AD 主列表
OK      281,007  6,202,629  217heidai 广告合并域名集（Surge/DOMAIN-SET 纯域名）
OK      227,106  5,002,791  Cats-Team AdRules（Surge 纯域名集）
FAIL          -          -  Cats-Team AdRules（剔除 DOMAIN-SUFFIX 后的关键词 + 通配符）  ← HTTP Error 403: Forbidden
OK        6,271    131,351  217heidai AdBlock Lite（国内域名，纯域名集）
OK          205      8,254  LOWERTOP AntiAD（严格档专用）
OK            9          —  知乎广告 · 域名/IP 层（fmz200 内联）（内联，仅本地校验）
OK            9          —  知乎广告 · URL 重写（fmz200 内联）（内联，仅本地校验）
OK            1          —  知乎广告 · COOKIE/UA 层（fmz200，1 条）（内联，仅本地校验）
OK            1          —  知乎广告 · 响应正文重写（fmz200，1 条）（内联，仅本地校验）
OK           14          —  知乎广告 · 本地映射（fmz200，14 条）（内联，仅本地校验）
OK           12          —  知乎广告 · 响应脚本（fmz200，12 条）（内联，仅本地校验）
OK            9          —  App 开屏广告（常用 App，内联）（内联，仅本地校验）
OK           10          —  哔哩哔哩 去广告 · URL 重写（内联）（内联，仅本地校验）
OK            9          —  哔哩哔哩 去广告 · 脚本（内联）（内联，仅本地校验）
OK            1          —  微信公众号去广告 · 脚本（内联）（内联，仅本地校验）
OK        3,288    448,981  知乎上游监控（fmz200 blockAds.srmodule，不进模块）

发现异常：
  · ad-keyword: 不可达 — HTTP Error 403: Forbidden
```

> 本文件由 verify-sources workflow 自动生成，不要手动编辑。
