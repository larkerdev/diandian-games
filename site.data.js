/* ============================================================
 * 站点数据（手工维护）· 点点的游戏和学习 · 集合总入口
 * ------------------------------------------------------------
 * 这里只放「站点级文案与配置」：标题、导航、Hero、筛选、技术说明、
 * 页脚、弹窗固定文案等。
 *
 * 子项目清单【不要】写在这里 —— 它由 build.py 扫描
 * games/<目录>/project.json 自动生成到 projects.data.js（window.PROJECTS）。
 *
 * 维护规则：
 *  1. 新增 / 修改子项目：只改 games/<dir>/project.json，然后运行
 *     `python3 build.py`。总数、游戏/学习/测评计数、各分类 tab 数字
 *     都会自动计算，无需修改本文件或 index.html。
 *  2. 仅当出现「全新领域词」（需要调整 Hero 介绍枚举或页脚标签）、
 *     日期范围变化，或要调整站点文案时，才修改本文件 —— 这仍然是
 *     「更新数据」，不会改动页面模板 index.html。
 *  3. 文案中可用占位符：{total} {game} {study} {quiz}，
 *     渲染时会被实时统计替换；含 HTML 的字段会以 innerHTML 渲染。
 * ============================================================ */
window.SITE = {
  meta: {
    title: "点点的游戏和学习 · 集合总入口",
    description: "「点点的游戏和学习」集合类项目总入口：{total} 个独立的纯前端游戏/学习/测评子项目，各自独立目录（含 README 与 docs），数据驱动、增量更新、打开即用。"
  },

  brand: {
    logo: "🎮",
    name: "点点的游戏和学习",
    sub: "COLLECTION · 集合总入口"
  },

  nav: {
    searchPlaceholder: "搜索项目、学科、玩法…",
    searchAria: "搜索子项目",
    countTemplate: "{n} 个子项目"
  },

  hero: {
    badge: "协同项目「点点的游戏和学习」· 集合类项目（总入口 + 独立子目录）",
    titleHtml: '把学习做成<span class="hl">能玩的网页</span><br>{total} 个独立子项目，一个总入口',
    leadHtml: '这里是为孩子做的 {total} 个纯前端小项目：数学口算与奥数（八大模块）、语文拼音与古诗词、英语单词与自然拼读、观察力游戏、课堂幸运抽奖、灭绝动物科普对战、逻辑推理练习、世界之最常识答题、课堂传纸条的小游戏，还有自我认知测评和宝宝抓周礼。每个子项目都是独立目录（含 <b>index.html、README.md、docs/</b>），可单独运行、单独维护；本页是集合总入口，只负责导航与汇总。更新某个子项目只需改动它自己的目录，新增子项目时运行一次构建即可自动出现在这里。',
    stats: [
      { key: "total", label: "个独立子项目" },
      { key: "game", label: "款游戏" },
      { key: "study", label: "个学习工具" },
      { key: "quiz", label: "套测验测评" },
      { key: "tool", label: "个实用工具" }
    ],
    chips: [
      "⚡ 打开即玩 · 无需安装",
      "🧩 独立子目录 · 增量更新",
      "💾 进度存本机 · 不上传",
      "🔒 已通过功能与合规评审"
    ],
    emoji: "🧸"
  },

  filters: [
    { type: "all", icon: "", label: "全部" },
    { type: "game", icon: "🎮", label: "游戏" },
    { type: "study", icon: "📚", label: "学习" },
    { type: "quiz", icon: "🪞", label: "测评" },
    { type: "tool", icon: "🧰", label: "工具" }
  ],

  filterHint: {
    initial: "点击卡片查看完整说明与合规评审",
    template: "共 {n} 个项目 · 点击卡片看完整说明与合规评审",
    empty: "没有匹配项目"
  },

  empty: {
    icon: "🔍",
    title: "没有找到匹配的子项目",
    desc: "换个关键词，或清空筛选条件试试。"
  },

  dataError: {
    title: "⚠️ 项目数据未加载。",
    html: '本门户的数据来自同目录的 <code>projects.data.js</code>（由 <code>build.py</code> 从各子项目的 <code>project.json</code> 自动生成）。请确认该文件与 <code>index.html</code> 在同一目录；若缺失，请在集合根目录运行 <code>python3 build.py</code> 重新生成。'
  },

  tech: {
    kicker: "HOW IT WORKS",
    title: "集合架构 · 增量更新 · 部署",
    intro: "没有后端、没有数据库；根目录是稳定的总入口，每个子项目是自包含、可独立成仓的静态站点。",

    features: [
      { icon: "⚡", bg: "#fff0dc", title: "纯前端 · 打开即玩", html: "每个项目都是 HTML/CSS/JS，双击子目录 index.html 即可运行，无需安装 Node、无需构建、无需服务器。" },
      { icon: "💾", bg: "#e6f6f0", title: "数据只存本机", html: "成绩、错题、打卡、设置都保存在浏览器 localStorage，不上传任何服务器；清除浏览器数据会重置。" },
      { icon: "📱", bg: "#eaf1fe", title: "多端自适应", html: "移动端优先布局，卡片、字号、触控区域都按手机与平板优化，也兼容桌面浏览器。" },
      { icon: "🧩", bg: "#f3edff", title: "独立子项目 + 总入口", html: "games/ 下每个目录都是标准 git 项目：index.html、project.json、README.md、docs/（项目说明、合规说明、CHANGELOG）。" },
      { icon: "🔄", bg: "#ffeef0", title: "增量更新 · 自动汇总", html: "改已有子项目只动它自己的目录；新增子项目放好目录后运行 python3 build.py，门户自动出现，无需手改 index.html。" },
      { icon: "🔒", bg: "#fff7d6", title: "功能与合规已评审", html: "{total} 个项目均经 Chromium 实测零报错，并核查外部依赖、数据外发、版权与儿童保护；报告见 docs/ 目录。" }
    ],

    treeHtml: `<span class="dir">diandian-games/</span>                 <span class="cmt"># 集合项目（总入口）</span>
├── <span class="dir">index.html</span>                <span class="cmt"># 汇总门户（纯模板，不写死项目数据）</span>
├── <span class="dir">projects.data.js</span>           <span class="cmt"># 【自动生成】子项目清单，build.py 产物</span>
├── <span class="dir">site.data.js</span>               <span class="cmt"># 【手工维护】站点文案/配置（本文件）</span>
├── <span class="dir">build.py</span>                    <span class="cmt"># 扫描 games/<目录>/project.json 汇总+校验</span>
├── README.md                     <span class="cmt"># 集合项目说明</span>
├── .gitignore
├── <span class="dir">docs/</span>                           <span class="cmt"># 集合级文档</span>
│   ├── 架构与更新规范.md
│   ├── 子项目功能与合规评审报告.md
│   └── CHANGELOG.md
└── <span class="dir">games/</span>                           <span class="cmt"># {total} 个独立子项目</span>
    └── <span class="dir">01-math-mixed/</span>              <span class="cmt"># 每个子项目结构相同 ↓</span>
        ├── index.html            <span class="cmt"># 网站入口（+ 资源文件）</span>
        ├── project.json          <span class="cmt"># 元数据契约（门户读取）</span>
        ├── README.md             <span class="cmt"># git 项目说明</span>
        └── <span class="dir">docs/</span>
            ├── 项目说明.md
            ├── 合规与隐私说明.md
            └── CHANGELOG.md`,

    steps: [
      '<b>本地使用：</b>解压后双击根目录 <span class="code-inline">index.html</span>（数据来自同目录 <span class="code-inline">projects.data.js</span> 与 <span class="code-inline">site.data.js</span>，无需服务器）；也可在根目录运行 <span class="code-inline">python3 -m http.server 8080</span> 后访问。',
      '<b>更新已有子项目：</b>只改 <span class="code-inline">games/对应目录/</span> 里的 HTML / 资源 / 文档，门户与其他子项目不受影响；若改动了 <span class="code-inline">project.json</span> 的名称、简介、标签等元信息，回到根目录运行 <span class="code-inline">python3 build.py</span> 刷新清单。',
      '<b>新增子项目：</b>新建 <span class="code-inline">games/序号-英文名/</span>，放入 <span class="code-inline">index.html</span>、<span class="code-inline">project.json</span>（可复制现有项目改）、<span class="code-inline">README.md</span> 与 <span class="code-inline">docs/</span>，再运行 <span class="code-inline">python3 build.py</span>，门户自动生成卡片与统计，<b>无需修改 index.html</b>。',
      '<b>独立成仓：</b>每个 <span class="code-inline">games/xx/</span> 自包含，可单独 <span class="code-inline">git init</span>、建远程仓库并部署到 Pages / Vercel / Netlify。',
      '<b>集合部署：</b>把整个目录（含已生成的 <span class="code-inline">projects.data.js</span> 与 <span class="code-inline">site.data.js</span>）推到 GitHub Pages 等静态托管即可；也可用 GitHub Actions 在 push 时自动跑 <span class="code-inline">build.py</span>。'
    ],

    notice: {
      title: "评审与合规提示（2026-12-25）：",
      items: [
        '① {total} 个子项目均通过 Chromium 实测（零报错）与静态合规扫描，完整结论见 <a href="docs/子项目功能与合规评审报告.md">docs/子项目功能与合规评审报告.md</a>；',
        '② 眼力挑战 12 张题目图已无损本地化到 <span class="code-inline">assets/</span>，完全离线，图片版权归原作者、仅限家庭学习非商用；',
        '③ 古诗词 / 自画像使用在线中文字体（离线自动回退系统字体），单词发音优先有道 TTS（有系统语音兜底），平翘舌笔顺用公共 CDN（多源兜底）；',
        '④ 奥数闯关已扩充到 8 个模块（新增组合、综合卷），导航与模块间全部本地闭环、零外链；',
        '⑤ 自画像测评结果不构成心理诊断，建议家长陪同使用；',
        '⑥ 抓周礼是家庭仪式工具：抓周是祝福不是预言，不采集宝宝姓名 / 生日 / 照片；',
        '⑦ 纸条大作战为课堂题材益智游戏：老师回头即危险、被抓即罚站，机制上反向强化纪律，建议家长说明「现实上课不能传纸条」。'
      ]
    }
  },

  footer: {
    logo: "🧸 点点的游戏和学习",
    line: "集合类项目 · 总入口 + {total} 个独立子目录 · 纯前端 · 本地存档 · 增量维护",
    tags: [
      "数学口算", "小学奥数", "语文拼音", "古诗词",
      "英语单词", "自然拼读", "观察力", "幸运抽奖",
      "昆虫科普", "灭绝动物", "逻辑推理", "世界之最", "周岁抓周", "自我认知", "课堂传纸条"
    ],
    dateHtml: '每个子项目目录均含 README.md 与 docs/（项目说明 · 合规与隐私说明 · CHANGELOG）<br>子项目创建于 2026-12-12 至 2026-12-25 · 集合架构重构与评审于 2026-12-16 · 最近扩充于 2026-12-25'
  },

  modal: {
    complianceTitle: "🛡 功能与合规评审",
    backText: "查看架构说明",
    enterText: "进入项目 →"
  }
};
