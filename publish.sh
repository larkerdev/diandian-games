#!/usr/bin/env bash
# 点点的游戏和学习 · 集合站点一键提交推送
# 用法：./publish.sh ["提交说明"]
# 说明：
#   - 集合根 index.html 即门户入口，projects.data.js 由 build.py 生成；
#   - 若改过 games/*/project.json，先运行 python3 build.py 重建 projects.data.js；
#   - 本脚本只做 git add / commit / push，Pages 与自定义域名在首次部署时配置一次即可。
set -e
cd "$(dirname "$0")"

# 1) 元数据有改动时自动重建门户数据（build.py 会校验 project.json 与 files 路径）
if [ -f build.py ]; then
  python3 build.py
fi

# 2) 提交并推送
git add -A
if git diff --cached --quiet; then
  echo "没有改动，跳过提交"
else
  MSG="${1:-deploy: $(date '+%Y-%m-%d %H:%M')}"
  git commit -m "$MSG"
fi

# 3) 同步远程并推送（首次需已 git remote add origin <仓库地址>）
#    GitHub 网页 / Pages API 改 CNAME 等会产生服务端提交，先 rebase 避免 non-fast-forward
if git remote get-url origin >/dev/null 2>&1; then
  if ! git pull --rebase origin main; then
    echo "❌ 拉取/变基远程更新失败（可能有冲突），请手动处理后再推送：git status"
    exit 1
  fi
  git push origin main
  echo "已推送，等待 1—2 分钟 Pages 重建：https://games.ximyan.com/"
else
  echo "尚未配置 origin，请先：git remote add origin https://github.com/<owner>/diandian-games.git"
fi
