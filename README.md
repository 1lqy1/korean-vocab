# 韩语词研 V1.0

个人使用的韩语背单词网页，Python 标准库 + SQLite，无需 API Key。

## NAS 部署及更新
在原项目目录备份 data 目录后使用 compose.yaml。首次运行需等待 GitHub Actions 发布镜像，私有镜像需在 NAS 登录 GHCR。

```sh
docker compose pull
docker compose up -d
```

浏览器打开 http://NAS的局域网IP:18086。端口冲突时只修改映射左侧端口。

## 数据
`data/vocab.db` 保存单词和学习进度。备份前先执行 `docker compose stop`，复制整个 data 目录，再执行 `docker compose start`。更新时保留 data 目录。CSV 导出仅包含词库，不包含学习进度。首次启动自动导入图片中的 10 个单词。

## 功能
- 正反向翻卡、韩语→中文选择题、中文→韩语默写。
- 全部、待复习、错词专项；每次评分均保存到 SQLite。
- 正确后复习间隔依次为 1、3、7、14、30、60 天；错误后 10 分钟重新到期。
- 词库增删改查、UTF-8 CSV 导入导出；CSV 必须包含 ko,zh 两列，可选 sound,example,translation。
- 韩语朗读依赖浏览器或操作系统的韩语语音支持。

## 安全及限制
单用户版，无账号验证；请仅用于可信局域网，不要直接映射到公网。所有访问者共享词库和学习记录。没有自动识别图片的功能。没有导入 ChatGPT 卡片复习历史。
