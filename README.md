# tml-blog-rss

非官方的 [Thinking Machines Lab 博客](https://thinkingmachines.ai/blog/) RSS 订阅源，由 GitHub Actions 每 6 小时生成一次。

订阅地址：

```
https://raw.githubusercontent.com/wang-songbo/tml-blog-rss/main/feed.xml
```

- `generate_feed.py`：抓取脚本（仅标准库）
- `.github/workflows/rss.yml`：定时任务，可在 Actions 页面手动触发
