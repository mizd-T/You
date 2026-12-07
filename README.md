# LCFloatingMenu Research

用于存放和分析 `LCFloatingMenu-1.0.48.dylib` 的研究资料。

## 目标

- 记录动态库的 Mach-O 架构与系统兼容信息
- 分析类、方法、符号及外部依赖
- 梳理悬浮菜单、Dock 和设置界面的 UI 结构
- 在不破坏原有功能的前提下制定 UI 优化方案

> 当前仓库用于静态分析与研究；未经验证的二进制不会直接执行或注入。


## 逆向报告

- [完整静态逆向报告](REVERSE_ENGINEERING.md)
- [Objective-C 类与状态接口地图](CLASS_MAP.md)
- [悬浮球手势与抽屉形变分析](GESTURE_AND_MORPH.md)
- [多任务卡片与 Deck 动画分析](TASK_CARD_AND_DECK.md)
- [Dock 预览测量与动画分析](DOCK_PREVIEW_LAYOUT.md)
- [应用列表、启动、隐藏与配置导入导出](APP_LIST_LAUNCH_AND_CONFIG.md)
- [PiP、存储、日志和更新服务](RUNTIME_SERVICES_STORAGE_PIP_UPDATES.md)
- [插件清单、Guest 分配与共享](TWEAK_MANAGEMENT_AND_SHARING.md)
- [Guest UIKit 诊断与安全区兼容](GUEST_UI_DIAGNOSTICS.md)
- [UI 重建方案与功能回归边界](UI_RECONSTRUCTION_PLAN.md)


## 可构建源码（ui-redesign 分支）

- [LCFloatingMenu 1.0.48 Objective-C 源码](LCFloatingMenu/LCFloatingMenu.m)
- [LCOrbit Core 与 Guest/多任务服务](LCOrbit/Core/)
- [原始回归测试](LCOrbit/Tests/)
- [构建脚本](LCOrbit/Build/build.sh)
- [设计参考与交互约束](LCFloatingMenu/DESIGN_REFERENCES.md)
- [上游来源、版本与许可证](UPSTREAM_SOURCE_INFO.md)

在 GitHub Actions 中手动运行 **Build LCFloatingMenu dylib**，或向此分支推送源码改动，会运行原有测试并构建 LCFloatingMenu.dylib。

- [第一轮 UI 改造与构建结果](UI_CHANGELOG.md)
