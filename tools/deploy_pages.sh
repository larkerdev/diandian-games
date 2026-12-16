#!/usr/bin/env bash
# =============================================================================
# 点点的游戏和学习 · GitHub Pages + games.ximyan.com 一键部署（幂等，可重复运行）
# -----------------------------------------------------------------------------
# 用法：
#   GH_TOKEN=ghp_xxx ./tools/deploy_pages.sh            # 首次/更新部署
#   GH_TOKEN=ghp_xxx ./tools/deploy_pages.sh --check    # 只检查 DNS/Pages/证书/线上
#
# 要求：
#   - GH_TOKEN 必须是 larkerdev 账号本人的 classic PAT（勾选 repo、pages）
#   - 已在 DNSPod 添加：games CNAME larkerdev.github.io（TTL 600）
#   - 依赖 git / curl / python3
# 说明：
#   - 令牌只从环境变量 GH_TOKEN 读取，不写入任何文件或 git 配置；
#   - 建仓、启用 Pages、绑定域名均为幂等操作（已存在则跳过/覆盖）；
#   - 证书由 Let's Encrypt 自动签发，脚本会轮询等待，超时可稍后用 --check 复查。
# =============================================================================
set -euo pipefail

OWNER="larkerdev"
REPO="diandian-games"
DOMAIN="games.ximyan.com"
BRANCH="main"
API="https://api.github.com"
DO_H="https://dns.alidns.com/resolve"

RED='\033[0;31m'; GRN='\033[0;32m'; YEL='\033[1;33m'; BLU='\033[0;34m'; NC='\033[0m'
ok()   { echo -e "${GRN}✓${NC} $*"; }
info() { echo -e "${BLU}•${NC} $*"; }
warn() { echo -e "${YEL}!${NC} $*"; }
err()  { echo -e "${RED}✗${NC} $*" >&2; }

[ -n "${GH_TOKEN:-}" ] || { err "请先设置 GH_TOKEN（larkerdev 的 classic PAT，勾选 repo、pages）"; exit 1; }
AUTH="Authorization: Bearer ${GH_TOKEN}"
ACCEPT="Accept: application/vnd.github+json"
UA="User-Agent: diandian-deploy"
api() { curl -sS -H "$AUTH" -H "$ACCEPT" -H "$UA" "$@"; }

# ---------- 身份校验：令牌必须属于 larkerdev（否则无法在其名下建仓/改 Pages） ----------
LOGIN="$(api "$API/user" | python3 -c 'import sys,json;print(json.load(sys.stdin).get("login",""))' 2>/dev/null || true)"
if [ "$LOGIN" != "$OWNER" ]; then
  err "当前令牌账号是 '${LOGIN:-未知}'，不是 $OWNER。"
  err "请用 $OWNER 本人的 classic PAT（repo + pages），不要用 penship2026 的令牌。"
  exit 1
fi
ok "令牌身份确认：$LOGIN"

# ---------- 状态检查模式 ----------
check_status() {
  echo "==================== 部署状态检查 ===================="
  # DNS
  local dns
  dns="$(curl -sS --max-time 12 "$DO_H?name=$DOMAIN&type=CNAME" || true)"
  local status data
  status="$(echo "$dns" | python3 -c 'import sys,json;print(json.load(sys.stdin).get("Status",""))' 2>/dev/null || echo "?")"
  data="$(echo "$dns" | python3 -c 'import sys,json;d=json.load(sys.stdin);print("; ".join(a.get("data","") for a in d.get("Answer",[]) if a.get("type")==5))' 2>/dev/null || true)"
  if [ "$status" = "0" ] && echo "$data" | grep -q "larkerdev.github.io"; then
    ok "DNS：$DOMAIN -> $data"
  else
    warn "DNS 尚未生效（Status=$status, data='$data'）。请在 DNSPod 添加 games CNAME larkerdev.github.io"
  fi
  # Pages
  local pg
  pg="$(api "$API/repos/$OWNER/$REPO/pages" 2>/dev/null || true)"
  if echo "$pg" | grep -q '"status"'; then
    echo "$pg" | python3 -c '
import sys,json
d=json.load(sys.stdin)
print(f"  Pages status : {d.get(\"status\")}")
print(f"  cname        : {d.get(\"cname\")}")
print(f"  https_enforced: {d.get(\"https_enforced\")}")
c=d.get("https_certificate") or {}
print(f"  证书状态     : {c.get(\"state\")}  到期 {c.get(\"expires_at\",\"\")}")
print(f"  源           : {d.get(\"source\")}")
'
  else
    warn "Pages 尚未启用（仓库可能还没建）"
  fi
  # 线上
  local code
  code="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 15 "https://$DOMAIN/" || echo 000)"
  if [ "$code" = "200" ]; then ok "线上首页 https://$DOMAIN/ -> 200"; else warn "线上首页当前 HTTP $code（证书/构建可能还在进行）"; fi
  local redir
  redir="$(curl -sS -o /dev/null -w '%{http_code} %{redirect_url}' --max-time 15 "http://$DOMAIN/" || true)"
  info "HTTP 跳转：$redir"
}

if [ "${1:-}" = "--check" ]; then check_status; exit 0; fi

# ---------- 1) 建仓（幂等） ----------
info "检查仓库 $OWNER/$REPO ..."
code="$(api -o /dev/null -w '%{http_code}' "$API/repos/$OWNER/$REPO")"
if [ "$code" = "200" ]; then
  ok "仓库已存在，跳过创建"
elif [ "$code" = "404" ]; then
  info "仓库不存在，创建 public 仓库 ..."
  api -X POST "$API/user/repos" -H "Content-Type: application/json" \
    -d "{\"name\":\"$REPO\",\"private\":false,\"has_issues\":true,\"has_wiki\":false,\"auto_init\":false}" \
    | python3 -c 'import sys,json;d=json.load(sys.stdin);print("  创建结果:",d.get("full_name"),d.get("html_url","")) if d.get("id") else print("  创建失败:",d.get("message"))'
else
  err "查询仓库异常 HTTP $code"; exit 1
fi

# ---------- 2) 推送代码（一次性带令牌 URL，不写入 .git/config） ----------
info "推送 $BRANCH 分支 ..."
cd "$(dirname "$0")/.."
git remote remove origin 2>/dev/null || true
git remote add origin "https://github.com/$OWNER/$REPO.git"
# 用带令牌的一次性 URL 推送，避免令牌落进 .git/config
git push "https://x-access-token:${GH_TOKEN}@github.com/$OWNER/$REPO.git" "$BRANCH" --force-with-lease 2>/dev/null \
  || git push "https://x-access-token:${GH_TOKEN}@github.com/$OWNER/$REPO.git" "$BRANCH"
ok "代码已推送"

# ---------- 3) 启用 Pages（main / 根目录，幂等） ----------
info "启用 GitHub Pages（$BRANCH / 根目录）..."
pc="$(api -o /dev/null -w '%{http_code}' -X POST "$API/repos/$OWNER/$REPO/pages" \
  -H "Content-Type: application/json" \
  -d "{\"source\":{\"branch\":\"$BRANCH\",\"path\":\"/\"}}")"
case "$pc" in
  201) ok "Pages 已启用" ;;
  409) ok "Pages 此前已启用" ;;
  *)   warn "启用 Pages 返回 HTTP $pc（可能已启用或权限不足）" ;;
esac

# ---------- 4) 绑定自定义域名（仓库根 CNAME 文件已随代码提交） ----------
info "绑定自定义域名 $DOMAIN ..."
cc="$(api -o /dev/null -w '%{http_code}' -X PUT "$API/repos/$OWNER/$REPO/pages" \
  -H "Content-Type: application/json" -d "{\"cname\":\"$DOMAIN\"}")"
[ "$cc" = "204" ] && ok "域名已写入 Pages 设置" || warn "绑定域名返回 HTTP $cc（CNAME 文件已在仓库，GitHub 也会自动识别）"

# ---------- 5) 等待 DNS 生效（最多约 5 分钟） ----------
info "等待 DNS 生效（最多 5 分钟）..."
dns_ok=0
for i in $(seq 1 30); do
  dns="$(curl -sS --max-time 10 "$DO_H?name=$DOMAIN&type=CNAME" || true)"
  if echo "$dns" | python3 -c 'import sys,json;d=json.load(sys.stdin);raise SystemExit(0 if d.get("Status")==0 and any(a.get("data","").startswith("larkerdev.github.io") for a in d.get("Answer",[])) else 1)' 2>/dev/null; then
    ok "DNS 已生效（第 $i 次检查）"; dns_ok=1; break
  fi
  sleep 10
done
[ "$dns_ok" = "0" ] && warn "DNS 暂未生效：请确认 DNSPod 已加 games CNAME larkerdev.github.io，稍后运行 --check"

# ---------- 6) 等待证书 approved（最多约 8 分钟） ----------
if [ "$dns_ok" = "1" ]; then
  info "等待 Let's Encrypt 证书签发（最多 8 分钟）..."
  cert_ok=0
  for i in $(seq 1 48); do
    state="$(api "$API/repos/$OWNER/$REPO/pages" | python3 -c 'import sys,json;print((json.load(sys.stdin).get("https_certificate") or {}).get("state",""))' 2>/dev/null || true)"
    if [ "$state" = "approved" ]; then ok "证书已 approved"; cert_ok=1; break; fi
    [ $((i % 6)) -eq 0 ] && info "  证书状态：${state:-null}（$((i*10))s）"
    sleep 10
  done
  # ---------- 7) 开启强制 HTTPS ----------
  if [ "$cert_ok" = "1" ]; then
    hc="$(api -o /dev/null -w '%{http_code}' -X PUT "$API/repos/$OWNER/$REPO/pages" \
      -H "Content-Type: application/json" -d '{"https_enforced":true}')"
    [ "$hc" = "204" ] && ok "已开启强制 HTTPS" || warn "开启强制 HTTPS 返回 $hc（证书就绪后可重试）"
  else
    warn "证书尚未 approved，可稍后运行：GH_TOKEN=*** ./tools/deploy_pages.sh --check"
  fi
fi

echo
check_status
echo
ok "部署流程结束。若线上尚未 200，通常是 Pages 首次构建（1—2 分钟）或证书签发延迟，稍候再 --check。"
