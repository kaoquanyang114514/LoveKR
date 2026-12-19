# LoveKR — 王国保卫战流辉版 (KRFL) iOS 移植壳

基于 LÖVE 2D 11.5 官方 iOS 运行时，把 `game.love`（流辉一枪349 的六代合一改版游戏数据）打包成可安装的无签名 IPA。

## 原理

- LÖVE 官方 iOS player（`love-ios` target）启动时会自动在 app bundle 的 Resources 里查找任意 `*.love` 文件并以伪 fused 模式加载（`src/common/ios.mm: getLoveInResources`）——所以只需把 `game.love` 放进 `.app` 即可。
- LÖVE 11.5 官方发布物：
  - `love-11.5-ios-source.zip` —— 完整源码 + `platform/xcode/love.xcodeproj`（含 `love-ios` / `liblove-ios` target）
  - `love-11.5-apple-libraries.zip` —— 预编译的 `SDL2 / Lua(LuaJIT) / OpenAL-Soft / freetype / theora / ogg / vorbis / mpg123 / modplug` xcframework（iOS 上 LuaJIT 只能解释模式，官方如此处理）
- iOS 上无 JIT，纯解释执行；性能敏感，但这是 LÖVE 官方 iOS 的标准形态。

## CI 用法

push 到 main 自动构建（先用仓库里的 `game/test-game.love` 验证流水线）。

### 换成真 game.love（3.87GB）

GitHub 单文件上限 2GB，所以用分卷。在本仓库创建 **game-data** Release 并上传分卷：

```bash
split -b 1900m -d game.love game.love.part-
gh release create game-data --title "game-data" --notes "KRFL game.love 分卷"
gh release upload game-data game.love.part-*
```

CI 会自动下载 `game.love` 或 `game.love.part-*` 并合并。也可以在 Actions 页面手动触发（workflow_dispatch）时填 `game_love_url` 直接给下载地址。

## 产出

- `dist/KRFL-unsigned.ipa`：无签名 IPA（小于 90MB 时会自动提交到 `dist_repo/`；大于 90MB 时上传到 Release `ipa-<时间戳>`，分卷 ≤1.9GB）
- Actions artifact：`KRFL-unsigned-ipa`

签名侧载：用 [SideStore / AltStore / Sideloadly / TortoiseSign] 等工具对 IPA 签名后安装。

## 已知限制

- 未签名：需要自签（个人 Apple ID 7 天有效）或企业证书分发
- LuaJIT 无 JIT（解释模式），复杂场景帧率可能低于安卓版
- 官方 love.xcodeproj 较老（Xcode 11 时代格式），已做 libz.tbd 兼容补丁
- 首次构建需在 CI 下载 ~33MB 的 LÖVE 发布物；构建约 10-20 分钟
