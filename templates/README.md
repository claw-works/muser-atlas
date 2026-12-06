# 分集详情页、卷目录页和首页目录

复制第一集的 `episode.json` 到 `volumes/<卷>/<集>/`，填写标题、编号（`code`，如 `01-01`）、试听说明、工程与素材的相对路径。`illustration` 可省略。

| 字段 | 内容 |
| --- | --- |
| `date`、`duration` | `date` 必填，`YYYY-MM-DD`：视频发布那天（还没视频就写网页上线那天）。首页「最近更新」和卷页都按它倒排，同一天按编号倒排。`duration` 是视频时长（如 `6:51`），有 `bilibili_url` 时才显示 |
| `title`、`subtitle` | 主标题和副标题。副标题写本集讲的风格或主题（如「奥尔加农 · 早期复调」），从 01-02 起每集都要有；页面标题、首页目录都显示它 |
| `takes` | 本集的主练习，每个版本一张卡片（试听 + 工程 + MP3） |
| `listen_figure` | 可选：练习上方的一张图（`src`、`alt`），例如按 muser 导出数据画的音符图 |
| `extras_title`、`extras_note`、`extras` | 视频里用到的其他示意曲，格式同 `takes` |
| `bgm` | 本集配乐：`title`、`note`、`project`、`install`（需要先装的 muser-yinse 乐器命令）；`audio` 可选，只能是短片段 |
| `bilibili_url`、`video_note`、`chapters` | 视频发布后填。页面会嵌入 B 站播放器；`chapters` 是 `[秒, 标题]`，链接到视频对应时间，和 B 站简介的章节一致 |
| `credits` | 页尾出处，一条一项 |

完整长度的音乐（配乐等）不放进仓库，只放工程文件和 MP3 片段（试听用的短曲，或配乐的一小段）。

`story.inc.html`、`extras_note`、`extras[].note`、`bgm.note` 和 `credits` 是编辑写的 HTML（可用 `<code>`、`<i>`、链接），其余字段按纯文本转义。

每一卷的目录里放一个 `volume.json`：`number`（排序用）、`label`（如「卷一」）、`title`、`intro`。没有 `volume.json` 的卷里放分集，渲染会报错。

在 `gh-pages` 根目录运行 `python3 tools/render_episodes.py`（Python 3.9+）。它生成每一集的 `index.html`、每一卷的目录页 `volumes/<卷>/index.html`（这一卷全部分集，新的在前），并改写首页 `<!-- catalog -->` 和 `<!-- /catalog -->` 之间的部分：最新的 6 集（跨卷，新的在前），和每一卷一行的分卷目录；还改写首页 `<!-- sidebar -->` 和 `<!-- /sidebar -->` 之间的分卷侧栏。每一页都有这个侧栏（模板里的 `$sidebar`）：宽度 1080 px 以上显示在左侧并固定，当前卷展开列出它的分集（按编号），当前页加粗；这时首页的「按卷浏览」和顶栏的「分卷目录」隐藏。窄屏不显示侧栏，仍用「按卷浏览」。首页其余部分手写。把生成的页面、配置和素材一起提交。修改 `templates/episode.html` 后运行同一命令即可更新所有分集。这条命令也会给首页和分集页的 `atlas.css` 链接加上 `?v=<内容哈希>`：GitHub Pages 让浏览器缓存样式 4 小时，改了样式不换版本号，读者会看到新页面套着旧样式。
