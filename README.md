# GoldenNugget_zh-cn — 简体中文本地化补丁工程

这是一个**独立的翻译补丁项目**(不是 fork,不携带上游代码)。它只保存中文翻译与
构建期补丁;真正的 GoldenNugget 源码在构建时从上游
[`GoldensHQ/GoldenNugget`](https://github.com/GoldensHQ/GoldenNugget) 按指定 tag 拉取。
上游更新时,你只需改动 workflow 的 `upstream_ref` 参数并运行 Actions,无需维护 fork。

## 目录结构
```
translations/
  GoldenNuggetUI_zh_CN.ts      # 维护的简体中文翻译目录(约 3200 条)
patches/
  main-repo.patch              # 主仓改动: dock.py / dock.qml / resources.qrc(把硬编码标签包成 translate/qsTr)
tools/
  awesomeui_wrap.py            # 构建期脚本: 把 awesomeui 子模块里的可见标签包成 translate("Nugget", …)
  extract.py                   # 全量提取器: import 数据模块 + lupdate,列出上游新增、目录缺失的字段
.github/workflows/
  build.yml                    # 仅 Windows: clone 上游@tag → 打补丁 → lrelease/rcc → 构建 → 产物
```

## 使用
1. GitHub → Actions → **Build GoldenNugget 简体中文 (Windows)** → Run workflow,填 `upstream_ref`(默认 `10.2b1`)。
2. 运行结束后在 Artifacts 下载 `GoldenNugget_Windows_zh-CN`,解压运行,设置 → 语言 → 简体中文。

## 为什么基线是 10.2b1
上游 main(10.2 Beta 2)不一致:`src/gui/dock.py` 引用了 awesomeui 中不存在的
`src.gui.liquid.bottom_card` / `test_menu`,从公开源码构建会启动即崩。10.2 Beta 1 一致可用。

## 覆盖范围
首页、调整、守护进程、状态栏、预设目录、分享码、兼容性/风险、各类对话框与备份/恢复/错误消息;
调整项/守护进程的标题与描述、分区标签页、底部 Dock。经系统性核对,lupdate 可见的命名 context 缺失为 0。

## 维护新字符串
上游加了新界面文字后:
```
python tools/extract.py <app_checkout> translations/GoldenNuggetUI_zh_CN.ts
```
会列出各 context 下尚未翻译的原文;补进 `.ts` 即可。
