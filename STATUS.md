# 上游校验状态

最近一次运行：2026-12-01 16:50 UTC

```
上游规则源校验 · 2026-12-02 00:50 (UTC+8)

状态           条数         字节  名称
OK      100,540  2,030,967  anti-AD 主列表
OK      290,392  5,906,886  blackmatrix7 Advertising（域名集）
OK          781     26,853  blackmatrix7 Advertising（关键词 + IP + 正则）
OK       37,692    595,771  blackmatrix7 AdvertisingLite（域名集）
OK          376     12,869  blackmatrix7 AdvertisingLite（关键词 + IP）
OK          205      8,254  LOWERTOP AntiAD（严格档专用）
FAIL          -          -  知乎广告 · 域名/IP 层（官方 ZhihuAds，内联）  ← HTTP Error 403: Forbidden
FAIL          -          -  知乎广告 · URL 层（官方 ZhihuAds，内联）  ← HTTP Error 403: Forbidden
OK            9          —  App 开屏广告（常用 App，内联）（内联，仅本地校验）
OK           10          —  哔哩哔哩 去广告 · URL 重写（内联）（内联，仅本地校验）
OK            9          —  哔哩哔哩 去广告 · 脚本（内联）（内联，仅本地校验）
BAD           -          -  script-path 不可达  https://cdn.jsdelivr.net/gh/ace1892/shadowrocket-antidad@main/js/bilibili_dynamic.js ← HTTP Error 404: Not Found
OK            1          —  微信公众号去广告 · 脚本（内联）（内联，仅本地校验）

发现异常：
  · zhihu-domain: 不可达 — HTTP Error 403: Forbidden
  · zhihu-url: 不可达 — HTTP Error 403: Forbidden
  · bili-script: script-path 不可达 — https://cdn.jsdelivr.net/gh/ace1892/shadowrocket-antidad@main/js/bilibili_dynamic.js ← HTTP Error 404: Not Found
```

> 本文件由 verify-sources workflow 自动生成，不要手动编辑。
