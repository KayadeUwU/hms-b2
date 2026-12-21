"use strict";

// Các câu thông báo giống Bảng 7.3 để báo lỗi sớm; máy chủ vẫn kiểm tra lại.
const MSG = {
  roomTypeId: "Vui lòng chọn loại phòng.",
  checkInDate: "Vui lòng nhập ngày nhận phòng hợp lệ.",
  checkOutDateInvalid: "Vui lòng nhập ngày trả phòng hợp lệ.",
  checkOutDateOrder: "Ngày trả phòng phải sau ngày nhận phòng.",
  requestedRooms: "Số phòng cần phải là số nguyên lớn hơn 0.",
  network: "Không tra cứu được do lỗi kết nối dữ liệu. Vui lòng thử lại sau.",
};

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
    return { status: 0, data: { error: { code: "NETWORK", message: MSG.network } } };
  }
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (res.status === 401 && url !== "/api/login") {
    sessionStorage.removeItem("username");
    window.location.href = "/login";
  }
  return { status: res.status, data };
}

function formatDate(iso) {
  const [y, m, d] = iso.split("-");
  return `${d}/${m}/${y}`;
}

/* ---------- Trang đăng nhập ---------- */
function initLoginPage() {
  const form = document.getElementById("login-form");
  const errorBox = document.getElementById("login-error");
  const btn = document.getElementById("login-btn");

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errorBox.hidden = true;
    btn.disabled = true;
    const username = form.username.value.trim();
    const { status, data } = await callApi("POST", "/api/login",
      { username, password: form.password.value });
    btn.disabled = false;
    if (status === 200) {
      sessionStorage.setItem("username", data.username);
      window.location.href = "/";
    } else {
      errorBox.textContent = data && data.error ? data.error.message : MSG.network;
      errorBox.hidden = false;
    }
  });
}

/* ---------- Trang tra cứu ---------- */
function initSearchPage() {
  const form = document.getElementById("search-form");
  const btn = document.getElementById("search-btn");
  const generalError = document.getElementById("general-error");
  const result = document.getElementById("result");

  document.getElementById("user-name").textContent = sessionStorage.getItem("username") || "";
  document.getElementById("logout-btn").addEventListener("click", async () => {
    await callApi("POST", "/api/logout");
    sessionStorage.removeItem("username");
    window.location.href = "/login";
  });

  loadRoomTypes();

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    clearErrors();
    const body = readForm();
    const fields = validate(body);
    if (Object.keys(fields).length) {
      showFieldErrors(fields);
      return;
    }
    btn.disabled = true;
    btn.textContent = "Đang tra cứu…";
    const { status, data } = await callApi("POST", "/api/search", body);
    btn.disabled = false;
    btn.textContent = "Tra cứu";
    if (status === 200) {
      showResult(data);
    } else if (data && data.error && data.error.fields) {
      showFieldErrors(data.error.fields);
    } else {
      showGeneralError(data && data.error ? data.error.message : MSG.network);
    }
  });

  async function loadRoomTypes() {
    const { status, data } = await callApi("GET", "/api/room-types");
    if (status !== 200) {
      showGeneralError(data && data.error ? data.error.message : MSG.network);
      return;
    }
    const select = form.roomTypeId;
    for (const rt of data) {
      const opt = document.createElement("option");
      opt.value = rt.roomTypeId;
      opt.textContent = `${rt.roomTypeId} – ${rt.roomTypeName} (${rt.totalRooms} phòng)`;
      select.appendChild(opt);
    }
  }

  function readForm() {
    const raw = form.requestedRooms.value.trim();
    return {
      roomTypeId: form.roomTypeId.value,
      checkInDate: form.checkInDate.value,
      checkOutDate: form.checkOutDate.value,
      requestedRooms: /^\d+$/.test(raw) ? Number(raw) : raw,
    };
  }

  function validate(b) {
    const f = {};
    if (!b.roomTypeId) f.roomTypeId = MSG.roomTypeId;
    if (!b.checkInDate) f.checkInDate = MSG.checkInDate;
    if (!b.checkOutDate) f.checkOutDate = MSG.checkOutDateInvalid;
    else if (b.checkInDate && b.checkOutDate <= b.checkInDate) f.checkOutDate = MSG.checkOutDateOrder;
    if (!Number.isInteger(b.requestedRooms) || b.requestedRooms < 1) f.requestedRooms = MSG.requestedRooms;
    return f;
  }

  // Mỗi khi có lỗi thì xóa kết quả cũ để tránh đọc nhầm số liệu (Mục 7.4)
  function hideResult() {
    result.hidden = true;
    document.getElementById("result-body").innerHTML = "";
    document.getElementById("conclusion").textContent = "";
  }

  function clearErrors() {
    generalError.hidden = true;
    generalError.textContent = "";
    for (const el of form.querySelectorAll(".field-error")) el.textContent = "";
    for (const el of form.querySelectorAll(".invalid")) el.classList.remove("invalid");
  }

  function showFieldErrors(fields) {
    hideResult();
    for (const [name, message] of Object.entries(fields)) {
      const small = form.querySelector(`.field-error[data-for="${name}"]`);
      if (small) small.textContent = message;
      if (form[name]) form[name].classList.add("invalid");
    }
  }

  function showGeneralError(message) {
    hideResult();
    generalError.textContent = message;
    generalError.hidden = false;
  }

  function showResult(r) {
    document.getElementById("result-title").textContent =
      `${r.roomTypeId} – ${r.roomTypeName} (${r.totalRooms} phòng), ` +
      `${formatDate(r.checkInDate)} – ${formatDate(r.checkOutDate)}, cần ${r.requestedRooms} phòng`;
    const tbody = document.getElementById("result-body");
    tbody.innerHTML = "";
    for (const n of r.nights) {
      const short = n.available < r.requestedRooms;
      const tr = document.createElement("tr");
      if (short) tr.className = "short";
      const note = n.overbooked ? "Nhận vượt" : short ? "Thiếu" : "";
      for (const text of [formatDate(n.date), n.booked, n.available, note]) {
        const td = document.createElement("td");
        td.textContent = text;
        tr.appendChild(td);
      }
      tbody.appendChild(tr);
    }
    const c = document.getElementById("conclusion");
    c.className = "conclusion " + (r.isEnough ? "ok" : "fail");
    c.textContent = r.isEnough
      ? `ĐỦ PHÒNG – có thể đáp ứng ${r.requestedRooms}/${r.requestedRooms} phòng`
      : `KHÔNG ĐỦ PHÒNG – cả kỳ chỉ đáp ứng được ${r.minAvailable}/${r.requestedRooms} phòng`;
    result.hidden = false;
  }
}

if (document.body.classList.contains("page-login")) initLoginPage();
if (document.body.classList.contains("page-search")) initSearchPage();
