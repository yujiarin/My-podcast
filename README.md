# My-podcast

**▶ 打開 App：https://yujiarin.github.io/my-podcast/**

（用 iPhone Safari 打開後，選「分享 → 加入主畫面」即可安裝）

個人用的 Podcast 播放器，目前收錄：
- 時間的女兒：八卦歷史
- Gooaye 股癌
- 敏迪選讀

功能：切換節目、輸入集數直接跳轉、搜尋（簡繁皆可）、按系列篩選、每集封面、上一集／下一集、倒退 15 秒／快轉 30 秒、播放速度、記住每集聽到的位置、鎖屏控制。

## 新增節目

在 `shows.json` 加一筆節目資料（需要節目的公開 RSS 網址），再執行：

    python scripts/build_episodes.py

`data/` 的單集資料和 `thumbs/` 的封面小圖都由這個程式產生；GitHub Actions 每 6 小時自動更新一次。

節目內容與封面版權屬於各節目，本 App 只串流節目公開 RSS 的音檔。
`vendor/opencc-t2cn.js` 來自 opencc-js（MIT 授權）。
