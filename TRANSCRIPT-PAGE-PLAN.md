# YouTube 字幕免费引流页 — 技术验证＋方案（2026-12-09 实测）

目的：自有站 tavinosourcing.com 免费单视频字幕提取页吃 SEO 搜索（"youtube transcript" 等），
批量/API 导流 Apify Actor nathonney/youtube-transcript-scraper（$2.00/1,000）。
本文只做验证与方案，未改站、未部署 Worker。

## 结论一句话

**混合路线成立且成本为零：Cloudflare Worker（免费层）只做一件事——用 iOS client
调 Innertube player 接口拿 captionTracks 的签名 baseUrl 返回前端；浏览器再直连
YouTube timedtext 拿字幕正文（CORS 放行、走访客自己的住宅 IP，不被封）。**
纯前端直连死在第一步（player 接口无 CORS），Worker 全代理死在第二步
（timedtext 封机房 IP），混合路线把两步分别放在能过的那一侧。

## 实测证据（2026-12-09，VM 出口，视频 dQw4w9WgXcQ，Origin: https://tavinosourcing.com）

| 测试 | 结果 |
|---|---|
| `GET youtube.com/api/timedtext?v=…&type=list` | 200，`Access-Control-Allow-Origin` 回显 Origin，但 **body 0 字节**（无签名参数的直连已被 PO token 墙挡） |
| `GET api/timedtext?v=…&lang=en&fmt=json3` | 同上：CORS 放行，0 字节 |
| watch 页 HTML 里的 captionTracks baseUrl（带 `exp=xpe`）再取 `&fmt=json3` | 200，CORS 放行，**0 字节**（WEB 路线 baseUrl 需 PO token，裸取静默空） |
| `POST youtubei/v1/player` WEB client | 403，无 ACAO 头 |
| `POST youtubei/v1/player` ANDROID client | 403 "Sorry..."（VM 出口 IP 被判机器人），无 ACAO |
| OPTIONS 预检 player 接口 | 403，无 ACAO → **浏览器 JS 无法直连 player 接口** |
| OPTIONS 预检 timedtext | 200，ACAO 回显 Origin → **浏览器 JS 可直连 timedtext** |
| `POST youtubei/v1/player` **IOS client**（clientVersion 20.10.38，iOS UA） | **200 OK**，playability OK，6 条 captionTracks，baseUrl **不带 exp=xpe** |
| iOS baseUrl + `&fmt=json3`（带 Origin 头） | **200，8,325 字节，61 段**，与 Actor 本地自测（61 段/487 词）一致；ACAO 回显 Origin |

公开资料佐证（2026 年多源一致）：
- WEB/watch 页 captionTracks 带 `exp=xpe`，需 Proof-of-Origin token，裸取 200 空 body；
  ANDROID/IOS client 的 baseUrl 不需要 PO token（mcpfield 2026-10-09 Worker 实测记录；
  read-it-never 2026 年提交注明 ANDROID 自 2026 年初起不再返回字幕、改 iOS）。
- timedtext 对机房 IP（AWS/Vercel/Cloudflare Workers/Netlify 等）封锁严厉，
  住宅 IP 正常——这正是 Actor 必须开住宅代理的原因（2026-12-09 云端试跑实证）。
- player 接口被封程度轻得多（是 YouTube 自家 client API），但机房 IP 会间歇性
  吃 `LOGIN_REQUIRED`（mcpfield 记录：单次尝试 10 次中 7 次被拒、重试可过；
  pythondev.cc 的 YouTube2Text 称 Cloudflare 出口 IP 不被当机房 IP 标记、
  Worker 代理 InnerTube 可行——两说并存，按"间歇可过、需重试＋多 client 轮换"设计）。

## 三条路线判定

1. **纯前端直连：不成立。** timedtext 本身 CORS 放行，但拿不到可用的签名 baseUrl：
   player 接口无 CORS（预检 403），watch 页 HTML 同样无 ACAO 且其 baseUrl 带
   exp=xpe 取回是空的。无签名直连 timedtext 也是空。
2. **Worker 全代理（player＋timedtext 都走 Worker）：不成立/不可靠。**
   timedtext 封机房 IP，Cloudflare 出口大概率被封或间歇被封，免费页成功率没法保证。
3. **混合路线（推荐）：Worker 只签发 baseUrl，前端直取 timedtext。**
   - Worker 收到 videoId → IOS client（失败轮换 ANDROID/MWEB）POST player →
     返回 {title, tracks:[{languageCode, kind, baseUrl}]}，不碰字幕正文。
   - 前端选轨（人工优先）→ `fetch(baseUrl + '&fmt=json3')` 直连 YouTube，
     走访客住宅 IP，CORS 已实测放行 → 渲染带时间戳文本、复制/下载 .txt/.srt。
   - 唯一未实测项：Cloudflare Worker 出口调 player（iOS client）的通过率。
     VM 出口（机房 IP）iOS client 一次通过是好信号；上线前用免费 Worker
     实测 20 次统计成功率，<80% 则加重试/轮换，仍不行才降级纯内容页。

## 成本

- Worker 免费层：100,000 请求/天、10ms CPU/请求（等 fetch 不计 CPU，本 Worker
  只转发＋抽字段，CPU 远低于上限）、50 子请求。免费页流量量级下 $0。
- 域名：Worker 挂 `api.tavinosourcing.com` 或 workers.dev 子域均可；
  站点本体仍 GitHub Pages 静态，不动 DNS 主记录（加一条子域 CNAME 即可，
  需 silva 在域名商处操作一次；用 workers.dev 则零 DNS 改动，先验证后绑域）。
- 无住宅代理成本（字幕正文走访客 IP）；与 Actor 的付费住宅代理路线不冲突。

## 滥用防护（Worker 侧）

- 只接受 POST {videoId}，videoId 正则 `^[A-Za-z0-9_-]{11}$`，不做任意 URL 代理
  （防被当开放代理）；上游固定 youtubei/v1/player。
- Origin 白名单：只放行 https://tavinosourcing.com（CORS 头只回显该 Origin），
  无 Origin/异源请求 403——挡掉别人网站白嫖与脚本直刷的大部分。
- 限速：单 IP 每分钟 ≤10 次、每天 ≤100 次（Worker 内计数用 Cache API 或 KV
  免费层；超限 429 并提示批量走 Actor——限速本身就是导流文案）。
- 缓存：baseUrl 有过期时间（expire 参数，约数小时），按 videoId 缓存 tracks
  30 分钟（Cache API），热门视频不重复打 player，也降低被封概率。
- 单视频、单轨：免费页一次一条链接；多链接粘贴直接提示 Actor。
- 失败兜底：player 被拒时重试 1 次换 client；仍失败返回友好错误＋Actor 导流，
  绝不返回空字幕冒充成功。

## SEO 关键词与页面结构

目标词（按意图分层，标题/H1 打主词）：
- 主：`youtube transcript generator` / `youtube transcript extractor` /
  `get youtube transcript`
- 次：`youtube to text`、`youtube subtitles downloader`、`download youtube captions`、
  `youtube transcript with timestamps`
- 长尾 FAQ 承接：`how to get transcript of youtube video`、
  `youtube auto generated captions download`、`youtube transcript api`（导流 Actor）

页面：`/youtube-transcript/`（build_site.py 新增一节，入 sitemap，首页加工具卡）。
结构：
1. H1 "YouTube Transcript Generator — Free, with Timestamps"＋一句话说明
   （no signup, manual captions preferred, auto-generated supported）。
2. 工具区（首屏）：粘贴链接输入框＋语言选择（默认自动）＋Extract 按钮；
   结果区：标题、语言/人工或自动标注、带时间戳段落、Copy / Download .txt / .srt。
3. 导流条（结果区下方，见下）。
4. How it works 三步（paste → extract → copy/download）＋支持的链接形态。
5. FAQ（schema.org FAQPage）：无字幕怎么办、自动字幕准不准、能批量吗（→Actor）、
   API 有吗（→Actor）、语言支持、是否免费/要注册吗。
6. 邮箱门小块（复用 Beehiiv 表单）：页末订阅块，与站内现行口径一致
   （只在文末，不进首屏）。
7. Clarity 已全站接入，工具按钮加事件标记测转化（extract_click / actor_click）。

## 导流 Actor 的文案位置（转化设计）

- **结果区正下方横幅**（主导流位，用户刚拿到免费结果、意图最热）：
  "Need transcripts for 10, 100, or 1,000 videos? The batch API does it for
  $2 per 1,000 videos — timestamps, language selection, JSON/CSV export."
  → 链接 https://apify.com/nathonney/youtube-transcript-scraper（带 UTM）。
- **限速/多链接触发时**：粘贴多条或超限时提示同一文案（把限制变成广告）。
- **FAQ 两条**：批量与 API 问题直达 Actor。
- **失败兜底**：提取失败时提示"the API version runs through residential
  proxies and succeeds where the free tool can't"→ Actor（真实差异：免费页
  靠访客 IP＋player 签发，Actor 住宅代理全托管）。
- 页脚工具互链：与 /verify/ 等站内页互链，权重互导。

## 风险与维护

- iOS client 路线是未公开接口，YouTube 可随时收紧（ANDROID 已在 2026 年初
  失效过一次）；Worker 内预置多 client 轮换（IOS→ANDROID→MWEB），失效时
  改 Worker 一处即可，不动静态站。
- 免费页与 Actor 的关系：免费页是流量入口不是竞品——单视频免费、批量/API
  付费，与 $2/1,000 定价不打架。
- 上线前验收：Worker 出口成功率实测、真实浏览器（Mac Chrome）端到端跑
  人工字幕/自动字幕/无字幕三类视频、限速与 Origin 白名单验证。

## 下一步（待 silva 拍板后施工）

1. 建免费 Worker（workers.dev 子域先行）实测 player 通过率。
2. build_site.py 加 /youtube-transcript/ 页＋首页工具卡＋sitemap。
3. 端到端验收后上线，GSC 提交新 URL，X 发一条工具帖导流。
