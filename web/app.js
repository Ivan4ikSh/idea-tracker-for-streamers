const MSG_PREVIEW_LIMIT = 115;

const TUTORIAL_STEPS = [
  {
    title: "Добро пожаловать в SmartStream",
    html: `
      <p>SmartStream собирает идеи зрителей из быстрого чата в единый порядок, чтобы ничего полезного не потерялось во время стрима.</p>
      <ul>
        <li><strong>Офлайн-фильтр:</strong> работает локально без платных API — отсеивает смайлы и обычный флуд.</li>
        <li><strong>Склейка повторов:</strong> похожие идеи от разных зрителей объединяются в одну карточку, а счётчик справа показывает, сколько человек просят то же самое.</li>
      </ul>
    `,
  },
  {
    title: "Подключение Twitch-чата и триггер-слово",
    html: `
      <p>Откройте раздел <strong>«Настройки»</strong> в левой панели, чтобы подключить свой стрим:</p>
      <ul>
        <li><strong>Без API-ключей:</strong> вставьте ссылку вида <code>https://twitch.tv/ваш_ник</code> и нажмите «Подключить» — ссылка сохранится в поле.</li>
        <li><strong>Триггер-слово:</strong> по умолчанию <code>!idea</code> (можно поменять на своё) — сообщения с ним гарантированно попадают в пул идей.</li>
      </ul>
    `,
  },
  {
    title: "Два режима: Простой и Подробный",
    html: `
      <p>Переключайте режим в правом верхнем углу доски под свой темп работы:</p>
      <ul>
        <li><strong>Простой (основной):</strong> идеи прилетают по одной в очередь — удобно быстро нажимать «В работу», «Принять» или «Отклонить», а ниже видеть весь список принятых задач.</li>
        <li><strong>Подробный:</strong> вся доска сразу, сортировка по цвету (популярные цвета сверху, внутри цвета порядок стабильный) и кнопка «Группировать по цветам».</li>
        <li><strong>Все упоминания:</strong> нажмите на любую карточку, чтобы раскрыть все похожие сообщения и дополнения от других зрителей.</li>
      </ul>
    `,
  },
  {
    title: "Проекты, палитра цветов и локальный бан",
    html: `
      <ul>
        <li><strong>Несколько проектов:</strong> в левой панели можно создавать, переименовывать и удалять отдельные доски под разные проекты.</li>
        <li><strong>Своя палитра:</strong> в «Настройках» задайте любое число цветов и порогов повторов (по умолчанию: больше 10 чел. — красный, больше 5 — зелёный, остальное — фиолетовый).</li>
        <li><strong>Локальный бан:</strong> кнопка «Бан автора» скрывает спамера только внутри SmartStream (не банит в чате Twitch). Если идею предложили несколько человек, бан применяется только к первому автору. Разбанить можно в разделе «Забаненные».</li>
      </ul>
    `,
  },
];

const state = {
  view: "board", // board | banned | logs | settings
  tab: "inbox", // detailed tab: inbox | in_progress | accepted | rejected
  simpleTab: "in_progress", // simple bottom tab: in_progress | accepted | rejected
  sort: "color", // color (default: higher color tiers on top, stable inside tier) | stable | votes
  search: "",
  logCategory: "ALL",
  lastLogId: 0,
  tutorialOpen: false,
  tutorialStep: 0,
  tutorialAutoChecked: false,
  syncedChannelUrl: null,
  testDrawerOpen: false,
  renamingBoardId: null,
  expandedThreads: new Set(),
  expandedMessages: new Set(),
  lastChatId: null,
  data: null,
};

const els = {
  connectionPill: document.getElementById("connectionPill"),
  btnShowAddBoard: document.getElementById("btnShowAddBoard"),
  addBoardForm: document.getElementById("addBoardForm"),
  newBoardInput: document.getElementById("newBoardInput"),
  btnCancelAddBoard: document.getElementById("btnCancelAddBoard"),
  boardsNav: document.getElementById("boardsNav"),
  btnOpenTestChat: document.getElementById("btnOpenTestChat"),
  navBanned: document.getElementById("navBanned"),
  navLogs: document.getElementById("navLogs"),
  navSettings: document.getElementById("navSettings"),
  btnOpenTutorial: document.getElementById("btnOpenTutorial"),
  sidebarBannedCount: document.getElementById("sidebarBannedCount"),

  tutorialModal: document.getElementById("tutorialModal"),
  tutStepLabel: document.getElementById("tutStepLabel"),
  tutTitle: document.getElementById("tutTitle"),
  tutBody: document.getElementById("tutBody"),
  tutDots: document.getElementById("tutDots"),
  btnTutSkip: document.getElementById("btnTutSkip"),
  btnTutPrev: document.getElementById("btnTutPrev"),
  btnTutNext: document.getElementById("btnTutNext"),

  viewBoard: document.getElementById("viewBoard"),
  viewBanned: document.getElementById("viewBanned"),
  viewLogs: document.getElementById("viewLogs"),
  viewSettings: document.getElementById("viewSettings"),

  logFilePath: document.getElementById("logFilePath"),
  logCategorySelect: document.getElementById("logCategorySelect"),
  btnClearLogs: document.getElementById("btnClearLogs"),
  logsFeed: document.getElementById("logsFeed"),

  boardTitle: document.getElementById("boardTitle"),

  detailedContainer: document.getElementById("detailedContainer"),
  simpleContainer: document.getElementById("simpleContainer"),

  countInbox: document.getElementById("countInbox"),
  countInProgress: document.getElementById("countInProgress"),
  countAccepted: document.getElementById("countAccepted"),
  countRejected: document.getElementById("countRejected"),
  btnGroupColors: document.getElementById("btnGroupColors"),
  searchInput: document.getElementById("searchInput"),
  sortSelect: document.getElementById("sortSelect"),
  ideasList: document.getElementById("ideasList"),

  simpleQueueCount: document.getElementById("simpleQueueCount"),
  simpleCurrentCard: document.getElementById("simpleCurrentCard"),
  simpleCountInProgress: document.getElementById("simpleCountInProgress"),
  simpleCountAccepted: document.getElementById("simpleCountAccepted"),
  simpleCountRejected: document.getElementById("simpleCountRejected"),
  simpleIdeasList: document.getElementById("simpleIdeasList"),

  manualBanForm: document.getElementById("manualBanForm"),
  manualBanInput: document.getElementById("manualBanInput"),
  bannedPageCount: document.getElementById("bannedPageCount"),
  bannedList: document.getElementById("bannedList"),

  channelForm: document.getElementById("channelForm"),
  channelInput: document.getElementById("channelInput"),
  channelStatusLine: document.getElementById("channelStatusLine"),
  channelStatusDot: document.getElementById("channelStatusDot"),
  channelStatusText: document.getElementById("channelStatusText"),
  triggerForm: document.getElementById("triggerForm"),
  triggerWordInput: document.getElementById("triggerWordInput"),
  btnAddPaletteRule: document.getElementById("btnAddPaletteRule"),
  btnResetPalette: document.getElementById("btnResetPalette"),
  paletteList: document.getElementById("paletteList"),
  paletteBaseColor: document.getElementById("paletteBaseColor"),
  chkTestMode: document.getElementById("chkTestMode"),
  testControls: document.getElementById("testControls"),
  btnToggleEmu: document.getElementById("btnToggleEmu"),
  speedSelect: document.getElementById("speedSelect"),
  btnBurst: document.getElementById("btnBurst"),
  btnResetBoard: document.getElementById("btnResetBoard"),

  testDrawer: document.getElementById("testDrawer"),
  chatFeed: document.getElementById("chatFeed"),
  chatForm: document.getElementById("chatForm"),
  chatInput: document.getElementById("chatInput"),
  userRole: document.getElementById("userRole"),
  toast: document.getElementById("toast"),
};

let toastTimer = null;
function showToast(msg) {
  els.toast.textContent = msg;
  els.toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => els.toast.classList.remove("show"), 2200);
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatTimeAgo(ts) {
  const diff = Math.max(0, Math.floor(Date.now() / 1000 - ts));
  if (diff < 5) return "только что";
  if (diff < 60) return `${diff} сек назад`;
  return `${Math.floor(diff / 60)} мин назад`;
}

async function apiPost(url, body = {}) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  return res.json();
}

async function fetchState() {
  try {
    const res = await fetch("/api/state", { cache: "no-store" });
    if (!res.ok) return;
    state.data = await res.json();
    render();
  } catch (err) {
    // Ignore transient polling error
  }
}

function setView(viewName) {
  state.view = viewName;
  els.viewBoard.classList.toggle("hidden", viewName !== "board");
  els.viewBanned.classList.toggle("hidden", viewName !== "banned");
  els.viewLogs.classList.toggle("hidden", viewName !== "logs");
  els.viewSettings.classList.toggle("hidden", viewName !== "settings");
  els.navBanned.classList.toggle("active", viewName === "banned");
  els.navLogs.classList.toggle("active", viewName === "logs");
  els.navSettings.classList.toggle("active", viewName === "settings");
  render();
  if (viewName === "logs") fetchLogs(true);
}

async function fetchLogs(force = false) {
  if (state.view !== "logs" && !force) return;
  try {
    const res = await fetch(`/api/logs?limit=250&category=${encodeURIComponent(state.logCategory)}`, {
      cache: "no-store",
    });
    if (!res.ok) return;
    const data = await res.json();
    if (data.log_file) els.logFilePath.textContent = `Файл: ${data.log_file}`;
    const items = data.logs || [];
    const newestId = items.length ? items[items.length - 1].id : 0;
    if (!force && newestId === state.lastLogId && els.logsFeed.children.length === items.length) return;
    state.lastLogId = newestId;

    const nearBottom = els.logsFeed.scrollHeight - els.logsFeed.scrollTop - els.logsFeed.clientHeight < 60;
    if (!items.length) {
      els.logsFeed.innerHTML = `<div class="list-empty">Событий пока нет.</div>`;
      return;
    }
    els.logsFeed.innerHTML = items
      .map((l) => {
        const detEntries = Object.entries(l.details || {})
          .map(([k, v]) => `${k}=${v}`)
          .join(", ");
        return `
          <div class="log-row cat-${escapeHtml(l.category)} lvl-${escapeHtml(l.level)}">
            <span class="log-time">${escapeHtml(l.time)}</span>
            <span class="log-cat">${escapeHtml(l.category)}</span>
            <span class="log-msg">${escapeHtml(l.message)}${detEntries ? `<span class="log-details">| ${escapeHtml(detEntries)}</span>` : ""}</span>
          </div>
        `;
      })
      .join("");
    if (nearBottom || force) els.logsFeed.scrollTop = els.logsFeed.scrollHeight;
  } catch (err) {
    // Ignore transient error
  }
}

function setTestDrawerOpen(open) {
  state.testDrawerOpen = open;
  els.testDrawer.classList.toggle("hidden", !open);
  els.btnOpenTestChat.classList.toggle("active", open);
  els.btnOpenTestChat.textContent = open ? "Скрыть чат" : "Отобразить чат";
}

function matchPaletteBucket(votes, palette) {
  const rules = (palette && palette.rules) || [];
  const baseColor = (palette && palette.base_color) || "#9146FF";
  for (let i = 0; i < rules.length; i++) {
    if (votes > rules[i].threshold) {
      return {
        index: i,
        color: rules[i].color,
        label: `Больше ${rules[i].threshold} чел.`,
      };
    }
  }
  return {
    index: rules.length,
    color: baseColor,
    label: "Остальные",
  };
}

function getTabIdeas(ideas, tabName) {
  if (tabName === "inbox") return ideas.filter((i) => i.status === "inbox");
  if (tabName === "in_progress") return ideas.filter((i) => i.status === "in_progress");
  if (tabName === "accepted") return ideas.filter((i) => i.status === "accepted" || i.status === "done");
  return ideas.filter((i) => i.status === "rejected");
}

function sortIdeas(list, palette) {
  const arr = [...list];
  if (state.sort === "color") {
    // Push higher color tiers to the top, while keeping order 100% stable within the same color tier
    arr.sort((a, b) => {
      const ba = matchPaletteBucket(a.unique_votes, palette).index;
      const bb = matchPaletteBucket(b.unique_votes, palette).index;
      if (ba !== bb) return ba - bb;
      return b.created_at - a.created_at;
    });
  } else if (state.sort === "votes") {
    arr.sort((a, b) => b.unique_votes - a.unique_votes || b.mentions - a.mentions || b.created_at - a.created_at);
  } else {
    // Stable order by original creation time
    arr.sort((a, b) => b.created_at - a.created_at);
  }
  return arr;
}

function buildThreadHtml(idea) {
  const allMsgs = [
    {
      author: idea.author,
      role: idea.role,
      color: idea.color,
      text: idea.original_text,
      isFirst: true,
    },
    ...(idea.duplicates || []).map((d) => ({ ...d, isFirst: false })),
  ];
  return `
    <div class="thread-list">
      <div class="thread-title">Все упоминания этой идеи (${allMsgs.length}):</div>
      ${allMsgs
        .map(
          (m) => `
          <div class="thread-item">
            <span class="role-label role-${m.role}">${m.role}</span>
            <span class="author-name" style="color:${m.color}">${escapeHtml(m.author)}:</span>
            <span>${escapeHtml(m.text)}</span>
          </div>`
        )
        .join("")}
    </div>
  `;
}

function renderCardHtml(idea, palette) {
  const isThreadExpanded = state.expandedThreads.has(idea.id);
  const isMsgExpanded = state.expandedMessages.has(idea.id);
  const dupesCount = (idea.duplicates || []).length;
  const bucket = matchPaletteBucket(idea.unique_votes, palette);

  const fullText = idea.original_text || idea.title;
  const isLong = fullText.length > MSG_PREVIEW_LIMIT;
  const shownText =
    isLong && !isMsgExpanded
      ? fullText.slice(0, MSG_PREVIEW_LIMIT).trimEnd() + "..."
      : fullText;

  const expandBtn = isLong
    ? `<button class="expand-btn" data-action="toggle-msg" data-id="${idea.id}">
         ${isMsgExpanded ? "Свернуть" : "Раскрыть"}
       </button>`
    : "";

  const hasEnrichment =
    idea.best_text && idea.best_text !== idea.original_text && idea.best_text.length > idea.original_text.length + 20;

  let threadHint = "";
  if (dupesCount > 0) {
    if (isThreadExpanded) {
      threadHint = `<span class="thread-hint">Скрыть упоминания</span>`;
    } else if (hasEnrichment) {
      threadHint = `<span class="thread-hint">Есть дополнение от ${escapeHtml(idea.best_author)} (нажмите на карточку)</span>`;
    } else {
      threadHint = `<span class="thread-hint">Нажмите, чтобы увидеть все сообщения (${dupesCount + 1})</span>`;
    }
  }

  const threadBlock = isThreadExpanded && dupesCount > 0 ? buildThreadHtml(idea) : "";

  const banBtn = `<button class="btn btn-ghost btn-sm" data-action="ban" data-id="${idea.id}" title="Забанить в сервисе только первого автора (${escapeHtml(idea.author)})">Бан автора</button>`;
  const copyBtn = `<button class="btn btn-secondary btn-sm" data-action="copy" data-id="${idea.id}">Копировать идею</button>`;

  let actionsHtml = "";
  if (idea.status === "inbox") {
    actionsHtml = `
      <div class="card-actions-group">
        <button class="btn btn-purple btn-sm" data-action="progress" data-id="${idea.id}">В работу</button>
        <button class="btn btn-green btn-sm" data-action="accept" data-id="${idea.id}">Принять</button>
        <button class="btn btn-red btn-sm" data-action="reject" data-id="${idea.id}">Отклонить</button>
      </div>
      <div class="card-actions-group">${copyBtn}${banBtn}</div>`;
  } else if (idea.status === "in_progress") {
    actionsHtml = `
      <div class="card-actions-group">
        <button class="btn btn-green btn-sm" data-action="done" data-id="${idea.id}">Готово</button>
        <button class="btn btn-ghost btn-sm" data-action="accept" data-id="${idea.id}">В принятые</button>
        <button class="btn btn-red btn-sm" data-action="reject" data-id="${idea.id}">Отклонить</button>
      </div>
      <div class="card-actions-group">${copyBtn}${banBtn}</div>`;
  } else if (idea.status === "accepted") {
    actionsHtml = `
      <div class="card-actions-group">
        <button class="btn btn-purple btn-sm" data-action="progress" data-id="${idea.id}">В работу</button>
        <button class="btn btn-green btn-sm" data-action="done" data-id="${idea.id}">Готово</button>
        <button class="btn btn-red btn-sm" data-action="reject" data-id="${idea.id}">Отклонить</button>
      </div>
      <div class="card-actions-group">${copyBtn}${banBtn}</div>`;
  } else if (idea.status === "done") {
    actionsHtml = `
      <div class="card-actions-group">
        <button class="btn btn-ghost btn-sm" data-action="progress" data-id="${idea.id}">Снова в работу</button>
        <button class="btn btn-red btn-sm" data-action="reject" data-id="${idea.id}">Отклонить</button>
      </div>
      <div class="card-actions-group">${copyBtn}</div>`;
  } else {
    // Rejected -> direct Accept button instead of Return to Inbox
    actionsHtml = `
      <div class="card-actions-group">
        <button class="btn btn-green btn-sm" data-action="accept" data-id="${idea.id}">Принять</button>
        <button class="btn btn-purple btn-sm" data-action="progress" data-id="${idea.id}">В работу</button>
      </div>
      <div class="card-actions-group">${copyBtn}${banBtn}</div>`;
  }

  const doneTag = idea.status === "done" ? `<span class="status-tag">Готово</span>` : "";

  return `
    <article class="idea-card ${idea.status === "done" ? "is-done" : ""}" style="--card-accent: ${bucket.color}" data-idea-id="${idea.id}">
      <div class="card-main">
        <div class="card-headline">
          <span class="role-label role-${idea.role}">${idea.role}</span>
          <span class="author-name" style="color:${idea.color}">${escapeHtml(idea.author)}:</span>
          <span>${escapeHtml(shownText)}</span>${expandBtn}
        </div>
        <div class="card-meta-row">
          <span>${formatTimeAgo(idea.created_at)}</span>
          ${doneTag}
          ${threadHint}
        </div>
        ${threadBlock}
        <div class="card-actions">${actionsHtml}</div>
      </div>
      <div class="card-counter" title="Количество уникальных зрителей">
        <span class="counter-num">${idea.unique_votes}</span>
        <span class="counter-sub">${dupesCount > 0 ? "чел." : "чел."}</span>
      </div>
    </article>
  `;
}

function renderDetailedIdeas(ideas, channels, settings) {
  els.countInbox.textContent = ideas.filter((i) => i.status === "inbox").length;
  els.countInProgress.textContent = ideas.filter((i) => i.status === "in_progress").length;
  els.countAccepted.textContent = ideas.filter((i) => i.status === "accepted" || i.status === "done").length;
  els.countRejected.textContent = ideas.filter((i) => i.status === "rejected").length;

  els.btnGroupColors.classList.toggle("btn-toggle-active", !!settings.group_by_color);

  let filtered = getTabIdeas(ideas, state.tab);
  if (state.search.trim()) {
    const q = state.search.trim().toLowerCase();
    filtered = filtered.filter(
      (i) =>
        i.original_text.toLowerCase().includes(q) ||
        i.author.toLowerCase().includes(q) ||
        (i.duplicates || []).some((d) => d.text.toLowerCase().includes(q))
    );
  }
  const sorted = sortIdeas(filtered, settings.palette);

  if (!sorted.length) {
    if (state.tab === "inbox" && channels.length === 0 && !settings.test_mode) {
      els.ideasList.innerHTML = `
        <div class="empty-state">
          <h3>Подключите чат стримера</h3>
          <p>Добавьте ссылку на Twitch-канал в настройках или включите тестовый режим для проверки.</p>
          <div class="empty-actions">
            <button class="btn btn-purple" id="btnQuickSettings">Открыть настройки</button>
            <button class="btn btn-secondary" id="btnQuickTest">Включить тестовый режим</button>
          </div>
        </div>
      `;
      return;
    }

    const msgMap = {
      inbox: "Новых идей пока нет.",
      in_progress: "Нет идей в работе.",
      accepted: "Принятых идей пока нет.",
      rejected: "Отклонённых идей нет.",
    };
    els.ideasList.innerHTML = `<div class="empty-state"><h3>Пусто</h3><p>${msgMap[state.tab]}</p></div>`;
    return;
  }

  const palette = settings.palette;

  if (settings.group_by_color) {
    // Group ideas into colored blocks, hottest threshold on top
    const groupsMap = new Map();
    for (const idea of sorted) {
      const bucket = matchPaletteBucket(idea.unique_votes, palette);
      if (!groupsMap.has(bucket.index)) {
        groupsMap.set(bucket.index, { bucket, items: [] });
      }
      groupsMap.get(bucket.index).items.push(idea);
    }

    const orderedGroups = [...groupsMap.values()].sort((a, b) => a.bucket.index - b.bucket.index);
    els.ideasList.innerHTML = orderedGroups
      .map(
        (g) => `
        <div class="color-group" style="--group-accent: ${g.bucket.color}">
          <div class="color-group-header">
            <div class="color-group-title">
              <span class="color-swatch"></span>
              <span>${escapeHtml(g.bucket.label)}</span>
            </div>
            <span class="color-group-count">${g.items.length}</span>
          </div>
          ${g.items.map((idea) => renderCardHtml(idea, palette)).join("")}
        </div>
      `
      )
      .join("");
  } else {
    els.ideasList.innerHTML = sorted.map((idea) => renderCardHtml(idea, palette)).join("");
  }
}

function renderSimpleMode(ideas, channels, settings) {
  const palette = settings.palette;
  // Queue: oldest incoming idea first so streamer goes through them in order
  const inboxQueue = ideas
    .filter((i) => i.status === "inbox")
    .sort((a, b) => a.created_at - b.created_at);

  els.simpleQueueCount.textContent = `В очереди: ${inboxQueue.length}`;

  if (!inboxQueue.length) {
    if (channels.length === 0 && !settings.test_mode) {
      els.simpleCurrentCard.innerHTML = `
        <div class="empty-state">
          <h3>Подключите чат или включите тест</h3>
          <p>Новые идеи из чата будут появляться здесь по одной.</p>
          <div class="empty-actions">
            <button class="btn btn-purple" id="btnQuickSettings">Открыть настройки</button>
            <button class="btn btn-secondary" id="btnQuickTest">Включить тестовый режим</button>
          </div>
        </div>
      `;
    } else {
      els.simpleCurrentCard.innerHTML = `
        <div class="empty-state">
          <h3>Очередь пуста</h3>
          <p>Все входящие идеи разобраны. Ждём новые сообщения из чата.</p>
        </div>
      `;
    }
  } else {
    const cur = inboxQueue[0];
    const bucket = matchPaletteBucket(cur.unique_votes, palette);
    const dupesCount = (cur.duplicates || []).length;
    const isThreadOpen = state.expandedThreads.has(cur.id);
    const threadBlock = isThreadOpen && dupesCount > 0 ? buildThreadHtml(cur) : "";

    els.simpleCurrentCard.innerHTML = `
      <div class="simple-focus-card" style="--card-accent: ${bucket.color}" data-idea-id="${cur.id}">
        <div class="simple-focus-top">
          <div>
            <span class="role-label role-${cur.role}">${cur.role}</span>
            <span class="author-name" style="color:${cur.color}">${escapeHtml(cur.author)}</span>
            <span class="muted">${formatTimeAgo(cur.created_at)}</span>
          </div>
          <span class="simple-focus-votes">Предложили: ${cur.unique_votes} чел.</span>
        </div>

        <div class="simple-focus-text">${escapeHtml(cur.original_text)}</div>

        ${dupesCount > 0 ? `<button class="expand-btn" data-action="toggle-thread" data-id="${cur.id}">${isThreadOpen ? "Скрыть все упоминания" : `Показать все упоминания (${dupesCount + 1})`}</button>` : ""}
        ${threadBlock}

        <div class="simple-focus-actions">
          <div class="card-actions-group">
            <button class="btn btn-purple" data-action="progress" data-id="${cur.id}">В работу</button>
            <button class="btn btn-green" data-action="accept" data-id="${cur.id}">Принять</button>
            <button class="btn btn-red" data-action="reject" data-id="${cur.id}">Отклонить</button>
          </div>
          <div class="card-actions-group">
            <button class="btn btn-secondary btn-sm" data-action="copy" data-id="${cur.id}">Копировать идею</button>
            <button class="btn btn-ghost btn-sm" data-action="ban" data-id="${cur.id}">Бан автора</button>
          </div>
        </div>
      </div>
    `;
  }

  // Bottom list in Simple Mode
  els.simpleCountInProgress.textContent = ideas.filter((i) => i.status === "in_progress").length;
  els.simpleCountAccepted.textContent = ideas.filter((i) => i.status === "accepted" || i.status === "done").length;
  els.simpleCountRejected.textContent = ideas.filter((i) => i.status === "rejected").length;

  const list = getTabIdeas(ideas, state.simpleTab).sort((a, b) => b.created_at - a.created_at);
  if (!list.length) {
    els.simpleIdeasList.innerHTML = `<div class="empty-state"><p>В этой вкладке пока пусто.</p></div>`;
  } else {
    els.simpleIdeasList.innerHTML = list.map((idea) => renderCardHtml(idea, palette)).join("");
  }
}

function renderStatusPill(channels, settings, emulator) {
  const ch = channels && channels[0];
  els.connectionPill.className = "status-pill";
  if (ch && ch.status === "connected") {
    els.connectionPill.textContent = `Twitch: ${ch.channel}`;
    els.connectionPill.classList.add("connected");
  } else if (ch) {
    els.connectionPill.textContent = "Подключение к Twitch...";
  } else if (settings.test_mode) {
    els.connectionPill.textContent = emulator.running ? "Тестовый режим" : "Тест на паузе";
    els.connectionPill.classList.add("live");
  } else {
    els.connectionPill.textContent = "Нет источников";
  }
}

function renderSidebarBoards(boards, activeBoardId) {
  if (state.renamingBoardId && els.boardsNav.querySelector(".board-rename-input")) return;
  const canDelete = boards.length > 1;
  els.boardsNav.innerHTML = boards
    .map((b) => {
      const isActive = state.view === "board" && b.id === activeBoardId;
      if (state.renamingBoardId === b.id) {
        return `
          <div class="board-item active" data-board-id="${b.id}">
            <input type="text" class="board-rename-input" data-rename-input="${b.id}" value="${escapeHtml(b.name)}" />
          </div>
        `;
      }
      return `
        <div class="board-item ${isActive ? "active" : ""}" data-board-id="${b.id}">
          <div class="board-item-main">
            <span class="board-name">${escapeHtml(b.name)}</span>
            <span class="board-count">${b.inbox_count}</span>
          </div>
          <div class="board-actions">
            <button class="board-act-btn" data-board-action="rename" data-id="${b.id}">Изм</button>
            ${canDelete ? `<button class="board-act-btn danger" data-board-action="delete" data-id="${b.id}">Удал</button>` : ""}
          </div>
        </div>
      `;
    })
    .join("");
}

function renderBannedUsers(bannedUsers) {
  const list = bannedUsers || [];
  els.sidebarBannedCount.textContent = list.length;
  els.bannedPageCount.textContent = `(${list.length})`;
  if (!list.length) {
    els.bannedList.innerHTML = `<div class="list-empty">Нет забаненных пользователей.</div>`;
    return;
  }
  els.bannedList.innerHTML = list
    .map(
      (u) => `
      <div class="list-row">
        <span>${escapeHtml(u)}</span>
        <button class="btn btn-secondary btn-sm" data-unban-user="${escapeHtml(u)}">Разбанить</button>
      </div>
    `
    )
    .join("");
}

function renderChannel(channels) {
  const ch = channels && channels[0];
  const currentUrl = ch ? ch.url : "";

  // Populate input only when backend channel actually changed (never overwrite while user edits!)
  if (state.syncedChannelUrl !== currentUrl) {
    state.syncedChannelUrl = currentUrl;
    els.channelInput.value = currentUrl;
  }

  if (!ch) {
    els.channelStatusLine.classList.add("hidden");
    return;
  }

  els.channelStatusLine.classList.remove("hidden");
  const statusText = {
    connected: "Подключён",
    connecting: "Подключение...",
    error: "Ошибка подключения",
    stopped: "Остановлен",
  };
  els.channelStatusDot.className = `dot ${ch.status}`;
  els.channelStatusText.textContent = `${statusText[ch.status] || ch.status} • получено сообщений: ${ch.messages}`;
}

function renderPaletteEditor(palette) {
  if (!palette) return;
  // Don't re-render palette rows while user is typing in a threshold input
  if (els.paletteList.contains(document.activeElement)) return;

  const rules = palette.rules || [];
  if (!rules.length) {
    els.paletteList.innerHTML = `<div class="list-empty">Дополнительных уровней нет — все идеи подсвечиваются базовым цветом.</div>`;
  } else {
    els.paletteList.innerHTML = rules
      .map(
        (r, idx) => `
        <div class="palette-row" data-rule-idx="${idx}">
          <div class="palette-row-left">
            <span>Больше</span>
            <input type="number" min="1" max="9999" class="input input-num" data-rule-threshold="${idx}" value="${r.threshold}" />
            <span>чел.</span>
            <input type="color" class="color-picker" data-rule-color="${idx}" value="${r.color}" />
          </div>
          <button class="btn btn-ghost btn-sm" data-remove-rule="${idx}">Удалить</button>
        </div>
      `
      )
      .join("");
  }
  if (document.activeElement !== els.paletteBaseColor) {
    els.paletteBaseColor.value = palette.base_color || "#9146FF";
  }
}

function renderTestChat(messages) {
  if (!state.testDrawerOpen) return;
  const newestId = messages.length ? messages[messages.length - 1].id : null;
  if (newestId === state.lastChatId && els.chatFeed.children.length === messages.length) return;
  const nearBottom = els.chatFeed.scrollHeight - els.chatFeed.scrollTop - els.chatFeed.clientHeight < 60;
  state.lastChatId = newestId;

  els.chatFeed.innerHTML = messages
    .map((m) => {
      const tag =
        m.classification === "idea"
          ? `<span class="chat-tag idea">ИДЕЯ</span>`
          : m.classification === "duplicate"
          ? `<span class="chat-tag dupe">ДУБЛЬ</span>`
          : "";
      return `
        <div class="chat-msg ${m.classification}">
          <span class="role-label role-${m.role}">${m.role}</span>
          <span class="author-name" style="color:${m.color}">${escapeHtml(m.author)}:</span>
          <span>${escapeHtml(m.text)}</span>${tag}
        </div>
      `;
    })
    .join("");
  if (nearBottom) els.chatFeed.scrollTop = els.chatFeed.scrollHeight;
}

function renderTutorial() {
  els.tutorialModal.classList.toggle("hidden", !state.tutorialOpen);
  if (!state.tutorialOpen) return;
  const step = TUTORIAL_STEPS[state.tutorialStep];
  els.tutStepLabel.textContent = `Шаг ${state.tutorialStep + 1} из ${TUTORIAL_STEPS.length}`;
  els.tutTitle.textContent = step.title;
  els.tutBody.innerHTML = step.html;
  els.tutDots.innerHTML = TUTORIAL_STEPS.map(
    (_, i) => `<span class="tut-dot ${i === state.tutorialStep ? "active" : ""}"></span>`
  ).join("");
  els.btnTutPrev.classList.toggle("hidden", state.tutorialStep === 0);
  els.btnTutNext.textContent =
    state.tutorialStep === TUTORIAL_STEPS.length - 1 ? "Начать работу" : "Далее";
}

function openTutorial(stepIndex = 0) {
  state.tutorialStep = stepIndex;
  state.tutorialOpen = true;
  renderTutorial();
}

async function closeTutorial(markSeen = true) {
  state.tutorialOpen = false;
  renderTutorial();
  if (markSeen) {
    await apiPost("/api/settings", { tutorial_seen: true });
    await fetchState();
  }
}

function render() {
  if (!state.data) return;
  const { stats, ideas, chat, emulator, settings, channels, boards, active_board_id, active_board_name, banned_users } =
    state.data;

  if (!state.tutorialAutoChecked) {
    state.tutorialAutoChecked = true;
    if (!settings.tutorial_seen) {
      openTutorial(0);
    }
  }

  els.boardTitle.textContent = active_board_name || "Проект";

  const isSimple = settings.view_mode === "simple";
  els.detailedContainer.classList.toggle("hidden", isSimple);
  els.simpleContainer.classList.toggle("hidden", !isSimple);
  document.querySelectorAll(".mode-btn").forEach((b) => {
    b.classList.toggle("active", b.dataset.mode === settings.view_mode);
  });

  renderStatusPill(channels, settings, emulator);
  renderSidebarBoards(boards, active_board_id);
  renderBannedUsers(banned_users);
  renderChannel(channels);
  if (document.activeElement !== els.triggerWordInput) {
    els.triggerWordInput.value = settings.trigger_word || "!idea";
  }
  renderPaletteEditor(settings.palette);

  els.chkTestMode.checked = settings.test_mode;
  els.testControls.classList.toggle("hidden", !settings.test_mode);
  els.chatForm.classList.toggle("hidden", !settings.test_mode);

  els.btnToggleEmu.textContent = emulator.running ? "Пауза" : "Старт";
  els.speedSelect.value = emulator.speed;

  if (state.view === "board") {
    if (isSimple) renderSimpleMode(ideas, channels, settings);
    else renderDetailedIdeas(ideas, channels, settings);
  }
  renderTestChat(chat);
}

async function setIdeaStatus(id, status, toastMsg) {
  await apiPost("/api/ideas/status", { id, status });
  if (toastMsg) showToast(toastMsg);
  await fetchState();
}

function copyIdea(idea) {
  const text = idea.original_text || idea.title;
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => showToast("Идея скопирована"));
  } else {
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    document.body.removeChild(ta);
    showToast("Идея скопирована");
  }
}

async function handleCardInteraction(e) {
  if (e.target.id === "btnQuickSettings") {
    setView("settings");
    return;
  }
  if (e.target.id === "btnQuickTest") {
    await apiPost("/api/settings", { test_mode: true });
    await apiPost("/api/emulator/config", { running: true });
    await apiPost("/api/emulator/burst", { count: 6 });
    showToast("Тестовый режим включён");
    await fetchState();
    return;
  }

  const btn = e.target.closest("[data-action]");
  if (btn && state.data) {
    e.stopPropagation();
    const action = btn.dataset.action;
    const id = btn.dataset.id;
    const idea = state.data.ideas.find((i) => i.id === id);
    if (!idea) return;

    if (action === "toggle-msg") {
      if (state.expandedMessages.has(id)) state.expandedMessages.delete(id);
      else state.expandedMessages.add(id);
      render();
    } else if (action === "toggle-thread") {
      if (state.expandedThreads.has(id)) state.expandedThreads.delete(id);
      else state.expandedThreads.add(id);
      render();
    } else if (action === "progress") {
      setIdeaStatus(id, "in_progress", "Отправлено в работу");
    } else if (action === "accept") {
      setIdeaStatus(id, "accepted", "Идея принята");
    } else if (action === "reject") {
      setIdeaStatus(id, "rejected", "Идея отклонена");
    } else if (action === "done") {
      setIdeaStatus(id, "done", "Отмечено как готовое");
    } else if (action === "copy") {
      copyIdea(idea);
    } else if (action === "ban") {
      const res = await apiPost("/api/users/ban", { idea_id: id });
      if (res.ok) {
        showToast(`Пользователь ${res.author} забанен во всех проектах`);
        await fetchState();
      }
    }
    return;
  }

  // Clicking anywhere on an idea card expands/collapses all messages mentioning this idea
  const card = e.target.closest(".idea-card[data-idea-id]");
  if (card && state.data) {
    const id = card.dataset.ideaId;
    const idea = state.data.ideas.find((i) => i.id === id);
    if (idea && (idea.duplicates || []).length > 0) {
      if (state.expandedThreads.has(id)) state.expandedThreads.delete(id);
      else state.expandedThreads.add(id);
      render();
    }
  }
}

async function savePalette(palette) {
  await apiPost("/api/settings", { palette });
  await fetchState();
}

// Event Listeners
els.navBanned.addEventListener("click", () => setView("banned"));
els.navLogs.addEventListener("click", () => setView("logs"));
els.navSettings.addEventListener("click", () => setView("settings"));
els.btnOpenTutorial.addEventListener("click", () => openTutorial(0));
els.btnTutSkip.addEventListener("click", () => closeTutorial(true));
els.btnTutPrev.addEventListener("click", () => {
  if (state.tutorialStep > 0) {
    state.tutorialStep -= 1;
    renderTutorial();
  }
});
els.btnTutNext.addEventListener("click", () => {
  if (state.tutorialStep < TUTORIAL_STEPS.length - 1) {
    state.tutorialStep += 1;
    renderTutorial();
  } else {
    closeTutorial(true);
  }
});

els.logCategorySelect.addEventListener("change", (e) => {
  state.logCategory = e.target.value;
  fetchLogs(true);
});

els.btnClearLogs.addEventListener("click", async () => {
  await apiPost("/api/logs/clear");
  state.lastLogId = 0;
  fetchLogs(true);
});
els.btnOpenTestChat.addEventListener("click", () => {
  setTestDrawerOpen(!state.testDrawerOpen);
  render();
});

document.querySelectorAll(".mode-btn").forEach((btn) => {
  btn.addEventListener("click", async () => {
    await apiPost("/api/settings", { view_mode: btn.dataset.mode });
    await fetchState();
  });
});

els.btnGroupColors.addEventListener("click", async () => {
  const next = !(state.data && state.data.settings.group_by_color);
  await apiPost("/api/settings", { group_by_color: next });
  await fetchState();
});

els.btnShowAddBoard.addEventListener("click", () => {
  els.addBoardForm.classList.remove("hidden");
  els.newBoardInput.focus();
});
els.btnCancelAddBoard.addEventListener("click", () => {
  els.addBoardForm.classList.add("hidden");
  els.newBoardInput.value = "";
});

els.addBoardForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const name = els.newBoardInput.value.trim();
  if (!name) return;
  await apiPost("/api/boards/create", { name });
  els.newBoardInput.value = "";
  els.addBoardForm.classList.add("hidden");
  state.lastChatId = null;
  setView("board");
  showToast(`Доска «${name}» создана`);
  await fetchState();
});

els.boardsNav.addEventListener("click", async (e) => {
  const actBtn = e.target.closest("[data-board-action]");
  if (actBtn) {
    e.stopPropagation();
    const action = actBtn.dataset.boardAction;
    const id = actBtn.dataset.id;
    if (action === "rename") {
      state.renamingBoardId = id;
      render();
      const inp = els.boardsNav.querySelector(`[data-rename-input="${id}"]`);
      if (inp) { inp.focus(); inp.select(); }
    } else if (action === "delete") {
      const res = await apiPost("/api/boards/delete", { id });
      if (res.ok) {
        state.lastChatId = null;
        showToast("Доска удалена");
        await fetchState();
      }
    }
    return;
  }
  if (e.target.closest(".board-rename-input")) return;
  const item = e.target.closest("[data-board-id]");
  if (!item) return;
  await apiPost("/api/boards/select", { id: item.dataset.boardId });
  state.lastChatId = null;
  setView("board");
  await fetchState();
});

async function commitBoardRename(inp) {
  const id = inp.dataset.renameInput;
  const name = inp.value.trim();
  state.renamingBoardId = null;
  if (name) {
    await apiPost("/api/boards/rename", { id, name });
    showToast("Доска переименована");
  }
  await fetchState();
}

els.boardsNav.addEventListener("keydown", (e) => {
  if (!e.target.matches(".board-rename-input")) return;
  if (e.key === "Enter") { e.preventDefault(); commitBoardRename(e.target); }
  else if (e.key === "Escape") { state.renamingBoardId = null; render(); }
});
els.boardsNav.addEventListener("focusout", (e) => {
  if (!e.target.matches(".board-rename-input")) return;
  if (state.renamingBoardId) commitBoardRename(e.target);
});

document.querySelectorAll("[data-tab]").forEach((tabEl) => {
  tabEl.addEventListener("click", () => {
    state.tab = tabEl.dataset.tab;
    document.querySelectorAll("[data-tab]").forEach((t) => t.classList.remove("active"));
    tabEl.classList.add("active");
    render();
  });
});

document.querySelectorAll("[data-simple-tab]").forEach((tabEl) => {
  tabEl.addEventListener("click", () => {
    state.simpleTab = tabEl.dataset.simpleTab;
    document.querySelectorAll("[data-simple-tab]").forEach((t) => t.classList.remove("active"));
    tabEl.classList.add("active");
    render();
  });
});

els.searchInput.addEventListener("input", (e) => { state.search = e.target.value; render(); });
els.sortSelect.addEventListener("change", (e) => { state.sort = e.target.value; render(); });

els.ideasList.addEventListener("click", handleCardInteraction);
els.simpleCurrentCard.addEventListener("click", handleCardInteraction);
els.simpleIdeasList.addEventListener("click", handleCardInteraction);

// Banned View
els.manualBanForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const author = els.manualBanInput.value.trim();
  if (!author) return;
  const res = await apiPost("/api/users/ban", { author });
  if (res.ok) {
    els.manualBanInput.value = "";
    showToast(`Пользователь ${author} забанен`);
    await fetchState();
  }
});

els.bannedList.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-unban-user]");
  if (!btn) return;
  const user = btn.dataset.unbanUser;
  await apiPost("/api/users/unban", { author: user });
  showToast(`Пользователь ${user} разбанен`);
  await fetchState();
});

// Settings View
els.channelForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const url = els.channelInput.value.trim();
  if (!url) {
    await apiPost("/api/channels/remove", {});
    state.syncedChannelUrl = "";
    showToast("Канал отключён");
    await fetchState();
    return;
  }
  const res = await apiPost("/api/channels/add", { url });
  if (res.ok) {
    state.syncedChannelUrl = `https://twitch.tv/${res.channel}`;
    els.channelInput.value = state.syncedChannelUrl;
    showToast(`Сохранено: ${res.channel}`);
    await fetchState();
  } else {
    showToast(res.error || "Некорректная ссылка Twitch");
  }
});

els.triggerForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const trig = els.triggerWordInput.value.trim();
  if (!trig) return;
  await apiPost("/api/settings", { trigger_word: trig });
  showToast(`Триггер-слово изменено на ${trig}`);
  await fetchState();
});

// Palette Editor Events
els.btnAddPaletteRule.addEventListener("click", async () => {
  if (!state.data) return;
  const cur = state.data.settings.palette;
  const rules = [...(cur.rules || [])];
  if (rules.length >= 8) {
    showToast("Максимум 8 дополнительных уровней");
    return;
  }
  const presetColors = ["#F59E0B", "#3B82F6", "#EC4899", "#14B8A6", "#F97316", "#EAB308"];
  const maxThr = rules.length ? Math.max(...rules.map((r) => r.threshold)) : 2;
  rules.push({
    threshold: maxThr + 5,
    color: presetColors[rules.length % presetColors.length],
  });
  await savePalette({ base_color: cur.base_color, rules });
});

els.btnResetPalette.addEventListener("click", async () => {
  await apiPost("/api/settings", { reset_palette: true });
  showToast("Палитра сброшена");
  await fetchState();
});

els.paletteBaseColor.addEventListener("change", async () => {
  if (!state.data) return;
  const cur = state.data.settings.palette;
  await savePalette({ base_color: els.paletteBaseColor.value, rules: cur.rules || [] });
});

els.paletteList.addEventListener("change", async (e) => {
  if (!state.data) return;
  const cur = state.data.settings.palette;
  const rules = (cur.rules || []).map((r) => ({ ...r }));
  if (e.target.dataset.ruleThreshold !== undefined) {
    const idx = parseInt(e.target.dataset.ruleThreshold, 10);
    if (rules[idx]) rules[idx].threshold = Math.max(1, parseInt(e.target.value, 10) || 1);
    await savePalette({ base_color: cur.base_color, rules });
  } else if (e.target.dataset.ruleColor !== undefined) {
    const idx = parseInt(e.target.dataset.ruleColor, 10);
    if (rules[idx]) rules[idx].color = e.target.value;
    await savePalette({ base_color: cur.base_color, rules });
  }
});

els.paletteList.addEventListener("click", async (e) => {
  const btn = e.target.closest("[data-remove-rule]");
  if (!btn || !state.data) return;
  const idx = parseInt(btn.dataset.removeRule, 10);
  const cur = state.data.settings.palette;
  const rules = (cur.rules || []).filter((_, i) => i !== idx);
  await savePalette({ base_color: cur.base_color, rules });
});

els.chkTestMode.addEventListener("change", async (e) => {
  const enabled = e.target.checked;
  await apiPost("/api/settings", { test_mode: enabled });
  if (enabled) {
    await apiPost("/api/emulator/config", { running: true });
    await apiPost("/api/emulator/burst", { count: 6 });
    showToast("Тестовый режим включён");
  } else {
    showToast("Тестовый режим выключен");
  }
  await fetchState();
});

els.btnToggleEmu.addEventListener("click", async () => {
  const nextRunning = !(state.data && state.data.emulator.running);
  await apiPost("/api/emulator/config", { running: nextRunning });
  await fetchState();
});

els.speedSelect.addEventListener("change", async (e) => {
  await apiPost("/api/emulator/config", { speed: e.target.value });
  await fetchState();
});

els.btnBurst.addEventListener("click", async () => {
  await apiPost("/api/emulator/burst", { count: 5 });
  await fetchState();
});

els.btnResetBoard.addEventListener("click", async () => {
  await apiPost("/api/reset");
  state.expandedThreads.clear();
  state.expandedMessages.clear();
  state.lastChatId = null;
  showToast("Текущая доска очищена");
  await fetchState();
});

els.chatForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = els.chatInput.value.trim();
  if (!text) return;
  const role = els.userRole.value;
  els.chatInput.value = "";
  const res = await apiPost("/api/chat", { text, author: "Тест", role, color: "#BF94FF" });
  await fetchState();
  if (res.entry) {
    if (res.entry.classification === "idea") showToast("Распознана новая идея");
    else if (res.entry.classification === "duplicate") showToast("Пойман дубль (+1 к счётчику)");
    else if (res.entry.classification === "banned") showToast("Сообщение проигнорировано (бан)");
    else showToast("Отфильтровано как обычное сообщение");
  }
});

fetchState();
setInterval(() => {
  fetchState();
  if (state.view === "logs") fetchLogs(false);
}, 650);
