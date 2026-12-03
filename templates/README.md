# 分集详情页

复制第一集的 `episode.json` 到 `volumes/<卷>/<集>/`，填写标题、试听说明、工程与素材的相对路径。`takes` 可有多个版本；`illustration` 可省略。视频在 B 站发布后填入 `bilibili_url`。

在 `gh-pages` 根目录运行 `python3 tools/render_episodes.py`（Python 3.9+）。把生成的分集 `index.html`、配置和素材一起提交，并在首页目录加上分集链接。修改 `templates/episode.html` 后运行同一命令即可更新所有分集。
