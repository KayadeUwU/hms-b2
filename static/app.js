"use strict";

const MSG_NETWORK = "Không tra cứu được do lỗi kết nối dữ liệu. Vui lòng thử lại sau.";

async function callApi(method, url, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }
  let res;
  try {
    res = await fetch(url, options);
  } catch {
    return { status: 0, data: { error: { code: "NETWORK", message: MSG_NETWORK } } };
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (res.status === 401 && url !== "/api/login") {
    window.location.href = "/login?het-phien=1";
  }
  return { status: res.status, data };
}

const errorMessage = (data) => (data && data.error ? data.error.message : MSG_NETWORK);

function formatDate(iso) {
  const [y, m, d] = iso.slice(0, 10).split("-");
  return `${d}/${m}/${y}`;
}

const formatArrival = (r) => `${formatDate(r.checkInDate)} – ${r.arrivalTime.slice(0, 5)}`;

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

const roomsText = (items) => items.map((i) => `${i.requestedRooms} ${i.roomTypeId}`).join(", ");

/* ---------- Trang đăng nhập ---------- */
function initLoginPage() {
  const form = document.getElementById("login-form");
  const errorBox = document.getElementById("login-error");
  const btn = document.getElementById("login-btn");
  if (new URLSearchParams(window.location.search).has("het-phien")) {
    document.getElementById("login-info").hidden = false;
  }
  form.username.focus();

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errorBox.hidden = true;
    document.getElementById("login-info").hidden = true;
    if (!form.username.value.trim() || !form.password.value) {
      errorBox.textContent = "Vui lòng nhập tên đăng nhập và mật khẩu.";
      errorBox.hidden = false;
      return;
    }
    btn.disabled = true;
    btn.textContent = "Đang đăng nhập…";
    const { status, data } = await callApi("POST", "/api/login",
      { username: form.username.value.trim(), password: form.password.value });
    btn.disabled = false;
    btn.textContent = "Đăng nhập";
    if (status === 200) {
      window.location.href = "/";
    } else {
      errorBox.textContent = errorMessage(data);
      errorBox.hidden = false;
    }
  });
}

/* ---------- Trang kiểm tra ---------- */
function initMainPage() {
  const listEl = document.getElementById("request-list");
  const searchBox = document.getElementById("search-box");
  let selectedId = window.location.hash.slice(1) || null;
  let searchTimer = null;

  document.getElementById("logout-btn").addEventListener("click", async () => {
    await callApi("POST", "/api/logout");
    window.location.href = "/login";
  });
  document.getElementById("reload-btn").addEventListener("click", () => loadList());
  document.getElementById("recheck-btn").addEventListener("click", () => selectedId && check(selectedId));
  searchBox.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => loadList(), 250);
  });
  window.addEventListener("hashchange", () => {
    const id = window.location.hash.slice(1);
    if (id && id !== selectedId) select(id);
  });

  loadList(true);

  async function loadList(first = false) {
    const errorBox = document.getElementById("list-error");
    const emptyEl = document.getElementById("list-empty");
    const loadingEl = document.getElementById("list-loading");
    errorBox.hidden = true;
    emptyEl.hidden = true;
    loadingEl.hidden = false;
    const q = searchBox.value.trim();
    const { status, data } = await callApi("GET", "/api/requests" + (q ? `?q=${encodeURIComponent(q)}` : ""));
    loadingEl.hidden = true;
    listEl.innerHTML = "";
    if (status !== 200) {
      errorBox.textContent = errorMessage(data);
      errorBox.hidden = false;
      document.getElementById("request-count").textContent = "–";
      if (first && selectedId) select(selectedId);
      return;
    }
    document.getElementById("request-count").textContent = `${data.length} yêu cầu`;
    emptyEl.textContent = q ? "Không có yêu cầu nào khớp." : "Hiện không có yêu cầu nào chờ kiểm tra.";
    emptyEl.hidden = data.length > 0;
    for (const r of data) listEl.appendChild(renderCard(r));
    if (first) {
      if (!selectedId && data.length) selectedId = data[0].requestId;
      if (selectedId) select(selectedId);
    } else {
      markSelected();
    }
  }

  function renderCard(r) {
    const li = el("li", "request-card");
    li.dataset.id = r.requestId;
    li.tabIndex = 0;
    li.setAttribute("role", "option");
    const head = el("div", "card-row");
    head.append(el("strong", "", r.requestId), el("span", "pill pill-warn", "Chờ B2"));
    li.append(
      head,
      el("div", "guest", r.guestName),
      el("div", "muted", `Đến: ${formatDate(r.checkInDate)} ${r.arrivalTime.slice(0, 5)} · ${r.nights} đêm`),
    );
    const rooms = el("div", "muted", "Phòng: ");
    rooms.appendChild(el("strong", "", roomsText(r.items)));
    li.appendChild(rooms);
    li.addEventListener("click", () => select(r.requestId));
    li.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(r.requestId); }
      if (e.key === "ArrowDown" && li.nextElementSibling) { e.preventDefault(); li.nextElementSibling.focus(); }
      if (e.key === "ArrowUp" && li.previousElementSibling) { e.preventDefault(); li.previousElementSibling.focus(); }
    });
    return li;
  }

  function markSelected() {
    for (const card of listEl.children) {
      card.classList.toggle("selected", card.dataset.id === selectedId);
      card.setAttribute("aria-selected", card.dataset.id === selectedId ? "true" : "false");
    }
  }

  function select(id) {
    selectedId = id;
    if (window.location.hash.slice(1) !== id) history.replaceState(null, "", `#${id}`);
    markSelected();
    check(id);
  }

  async function check(id) {
    show("result-loading");
    document.getElementById("recheck-btn").disabled = true;
    const { status, data } = await callApi("GET", `/api/requests/${encodeURIComponent(id)}/availability`);
    document.getElementById("recheck-btn").disabled = false;
    if (status === 200) {
      renderDetail(data);
      renderResult(data);
      show("result-body");
    } else {
      // Lỗi: xóa chi tiết và kết quả cũ để tránh đọc nhầm số liệu
      document.getElementById("detail-card").hidden = true;
      const box = document.getElementById("result-error");
      box.textContent = data && data.error && data.error.code !== "DB_ERROR"
        ? `${errorMessage(data)} (Mã yêu cầu: ${id})`
        : errorMessage(data);
      show("result-error");
    }
  }

  function show(id) {
    for (const part of ["result-placeholder", "result-loading", "result-error", "result-body"]) {
      document.getElementById(part).hidden = part !== id;
    }
    document.getElementById("snapshot-label").hidden = id !== "result-body";
  }

  function renderDetail(d) {
    const r = d.request;
    document.getElementById("d-id").textContent = r.requestId;
    document.getElementById("d-guest").textContent = r.guestName;
    document.getElementById("d-source").textContent = r.source;
    document.getElementById("d-arrival").textContent = formatArrival(r);
    const stay = document.getElementById("d-stay");
    stay.textContent = "";
    stay.append(`${r.nights} đêm `, el("span", "light", `(trả phòng ${formatDate(r.checkOutDate)})`));
    const chips = document.getElementById("d-rooms");
    chips.innerHTML = "";
    for (const i of d.items) chips.appendChild(el("span", "chip", `${i.requestedRooms} ${i.roomTypeId}`));
    document.getElementById("detail-card").hidden = false;
  }

  function renderResult(d) {
    const summary = document.getElementById("summary");
    summary.className = "alert " + (d.isAllEnough ? "alert-ok" : "alert-error");
    summary.textContent = "";
    const [verdict, ...rest] = d.summaryMessage.split(" — ");
    summary.append(el("strong", "", verdict), rest.length ? ` — ${rest.join(" — ")}` : "");

    const items = document.getElementById("items");
    items.innerHTML = "";
    for (const it of d.items) items.appendChild(renderItem(it));

    const t = d.checkedAt;
    document.getElementById("footnote").textContent =
      `Dữ liệu chỉ đọc từ CSDL lúc ${t.slice(11, 19)} – ${formatDate(t)} (giao dịch snapshot). ` +
      "Số phòng trống chưa trừ phòng bảo trì và allotment. " +
      "Hệ thống không giữ phòng hoặc xác nhận đặt phòng.";
  }

  function renderItem(it) {
    const box = el("div", "room-item");
    const head = el("div", "card-row");
    const title = el("div", "room-title");
    title.append(el("strong", "", it.roomTypeName),
      el("span", "muted", ` (${it.roomTypeId} · Tổng ${it.totalRooms} phòng) — Yêu cầu: ${it.requestedRooms} phòng`));
    const badge = it.isEnough
      ? el("span", "pill pill-ok", `Đủ phòng (tối đa ${it.minAvailable}/${it.requestedRooms})`)
      : el("span", "pill pill-bad", `Không đủ (tối đa ${it.minAvailable}/${it.requestedRooms})`);
    head.append(title, badge);

    const table = el("table");
    const thead = el("thead");
    const hr = el("tr");
    for (const h of ["Đêm", "Đã đặt", "Phòng trống", "Trạng thái"]) hr.appendChild(el("th", "", h));
    thead.appendChild(hr);
    const tbody = el("tbody");
    for (const n of it.nights) {
      const short = n.available < it.requestedRooms;
      const tr = el("tr", short ? "short" : "");
      const state = n.overbooked ? "Nhận vượt" : short ? "Thiếu" : "Đủ";
      tr.append(el("td", "", formatDate(n.date)), el("td", "num", n.booked),
        el("td", "num", n.available), el("td", "state " + (short ? "bad" : "ok"), state));
      tbody.appendChild(tr);
    }
    table.append(thead, tbody);
    box.append(head, table);
    return box;
  }
}

if (document.body.classList.contains("page-login")) initLoginPage();
if (document.body.classList.contains("page-main")) initMainPage();
