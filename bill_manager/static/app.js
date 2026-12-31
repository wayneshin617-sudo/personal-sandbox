"use strict";

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];

const state = {
  months: [],
  ym: null,
  detail: null,
  tab: "pay",
  dong: "",
  pending: {},       // unit -> {field: value} 서버에 아직 안 보낸 입력
  dueDirty: null,
  syncing: null,
  basis: "saved",
};

const won = (n) => (n === null || n === undefined || n === "" ? "" : Number(n).toLocaleString("ko-KR"));
const parseNum = (s) => {
  const t = String(s ?? "").replace(/[,\s원]/g, "");
  if (t === "" || t === "-") return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : NaN;
};
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

async function api(path, opts = {}) {
  const res = await fetch(path, {
    headers: opts.body && !(opts.body instanceof Blob) ? { "Content-Type": "application/json" } : {},
    ...opts,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `요청 실패 (${res.status})`);
  return data;
}

function toast(html, ms = 4200) {
  const t = $("#toast");
  t.innerHTML = html;
  t.hidden = false;
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.hidden = true), ms);
}

function setSync(text, cls = "") {
  const el = $("#syncState");
  el.textContent = text;
  el.className = "sync " + cls;
}

// ------------------------------------------------------------------ 시작

async function boot() {
  const st = await api("/api/state");
  state.months = st.months;
  $("#dataDir").textContent = "자료 폴더: " + st.data_dir;
  if (st.scan_notes && st.scan_notes.length) toast(st.scan_notes.map(esc).join("<br>"), 9000);
  renderMonthSelect();
  if (!state.months.length) {
    $("#emptyState").hidden = false;
    $("#monthView").hidden = true;
    $("#btnSave").disabled = true;
    $("#btnNext").disabled = true;
    return;
  }
  $("#emptyState").hidden = true;
  $("#monthView").hidden = false;
  $("#btnSave").disabled = false;
  $("#btnNext").disabled = false;
  const want = state.ym && state.months.some((m) => m.ym === state.ym) ? state.ym : state.months[0].ym;
  await loadMonth(want);
}

function renderMonthSelect() {
  const sel = $("#monthSelect");
  sel.innerHTML = state.months
    .map((m) => {
      const [y, mo] = m.ym.split("-");
      const saved = m.last_saved ? "" : " · 저장 전";
      return `<option value="${m.ym}">${y}년 ${Number(mo)}월분${saved}</option>`;
    })
    .join("");
  if (state.ym) sel.value = state.ym;
}

async function loadMonth(ym) {
  await flush();
  state.ym = ym;
  $("#monthSelect").value = ym;
  state.detail = await api(`/api/months/${ym}`);
  renderAll();
  setSync(state.detail.saves.length ? "엑셀 저장됨 " + state.detail.saves[0].saved_at.slice(5, 16).replace("T", " ") : "아직 엑셀로 저장하지 않았습니다", state.detail.saves.length ? "" : "dirty");
}

// ------------------------------------------------------------------ 그리기

function renderAll() {
  const d = state.detail;
  renderNotes();
  $("#thPrevMeter").textContent = `${d.prev_label}말 검침`;
  $("#thCurMeter").textContent = `${d.month}월말 검침`;
  $("#dueDate").value = d.due_date;
  renderPayTable();
  renderMeterTable();
  renderBill();
  renderCards();
  renderSaves();
  applyFilter();
}

function renderNotes() {
  const d = state.detail;
  let html = d.notes.map((n) => `<div class="note">${esc(n)}</div>`).join("");
  const pc = d.prev_check;
  if (pc && pc.mismatch) {
    html += `<div class="note action"><span>전월 청구금이 ${esc(pc.prev_label)} 금월 청구금과 다른 세대가 <b>${pc.mismatch}곳</b> 있습니다 (${esc(pc.examples.join(", "))}${pc.mismatch > 5 ? " 등" : ""}).</span>
      <button class="btn ghost small" type="button" id="btnFillPrev">${esc(pc.prev_label)} 금월 청구금으로 채우기</button></div>`;
  }
  $("#notes").innerHTML = html;
}

async function fillPrevBill() {
  const pc = state.detail.prev_check;
  if (!confirm(`${state.detail.rows.length}세대 전월 청구금을 ${pc.prev_label} 금월 청구금으로 바꿉니다. 계속할까요?`)) return;
  try {
    await flush();
    state.detail = await api(`/api/months/${state.ym}/fill-prev-bill`, { method: "POST", body: "{}" });
    renderAll();
    toast("전월 청구금을 채웠습니다. 납부 내역이 이번 달 것인지도 확인해 주세요.", 7000);
  } catch (e) {
    toast(esc(e.message));
  }
}

function rowClass(r, i, rows) {
  return i > 0 && rows[i - 1].dong !== r.dong ? "dong-start" : "";
}

function numInput(r, field, cls = "") {
  const v = r.input[field];
  return `<input class="num-in ${cls} ${v !== null && v !== undefined ? "filled" : ""}" inputmode="numeric" autocomplete="off"
    data-unit="${r.key}" data-field="${field}" value="${won(v)}" aria-label="${r.dong}동 ${r.ho}호 ${field}">`;
}

function renderPayTable() {
  const rows = state.detail.rows;
  $("#payTable tbody").innerHTML = rows
    .map((r, i) => {
      const names = r.pay_names.filter((n) => n && n !== r.name);
      return `<tr data-unit="${r.key}" data-dong="${r.dong}" class="${rowClass(r, i, rows)}">
        <td>${r.dong}</td><td>${r.ho}</td>
        <td class="l name" title="${esc(r.name)}">${esc(r.name.replace(/\n/g, " · ")) || '<span class="muted">-</span>'}${names.length ? `<small>입금: ${esc(names.join(", "))}</small>` : ""}</td>
        <td class="r">${numInput(r, "prev_bill", "soft")}</td>
        <td class="r">${numInput(r, "transfer")}</td>
        <td><button class="fill-btn" type="button" data-fill="${r.key}" title="계좌이체 = 전월 청구금 (Alt+=)">전액</button></td>
        <td class="r">${numInput(r, "cash", "sm")}</td>
        <td class="r" data-out="paid"></td>
        <td class="r" data-out="unpaid"></td>
      </tr>`;
    })
    .join("");
}

function renderMeterTable() {
  const rows = state.detail.rows;
  $("#meterTable tbody").innerHTML = rows
    .map((r, i) => {
      if (!r.has_meter) {
        return `<tr data-unit="${r.key}" data-dong="${r.dong}" class="${rowClass(r, i, rows)}"><td>${r.dong}</td><td>${r.ho}</td><td class="l" colspan="8"><span class="muted">수도검침과 연결되지 않은 세대</span></td></tr>`;
      }
      return `<tr data-unit="${r.key}" data-dong="${r.dong}" class="${rowClass(r, i, rows)}">
        <td>${r.dong}</td><td>${r.ho}</td>
        <td class="l name">${esc(r.name.split("\n")[0]) || '<span class="muted">-</span>'}</td>
        <td class="r">${numInput(r, "meter_prev", "soft sm")}</td>
        <td class="r">${numInput(r, "meter_cur", "sm")}</td>
        <td class="r strong" data-out="usage"></td>
        <td class="r muted">${r.input.prev_usage ?? ""}</td>
        <td class="r" data-out="water"></td>
        <td class="r">${numInput(r, "usage_override", "sm soft")}</td>
        <td class="l" data-out="mflags"></td>
      </tr>`;
    })
    .join("");
}

const BILL_COLS = ["D", "E", "F", "G", "H", "I", "J", "K", "L", "R", "Q", "S"];

function renderBill() {
  const rows = state.detail.rows;
  $("#billTable tbody").innerHTML = rows
    .map(
      (r, i) => `<tr data-unit="${r.key}" data-dong="${r.dong}" class="${rowClass(r, i, rows)}">
      <td>${r.dong}</td><td>${r.ho}</td><td class="l name">${esc(r.name.split("\n")[0])}</td>
      ${BILL_COLS.map((c) => `<td class="r" data-bill="${c}"></td>`).join("")}
      <td class="r strong" data-out="total"></td></tr>`
    )
    .join("");
  updateComputed();
}

function amtCell(el, n) {
  el.textContent = won(n);
  el.className = el.className.replace(/\bamt\b|\bpos\b|\bneg\b|\bzero\b/g, "").trim() + " amt " + (n > 0 ? "pos" : n < 0 ? "neg" : "zero");
}

function updateComputed() {
  const d = state.detail;
  const byKey = Object.fromEntries(d.rows.map((r) => [r.key, r]));
  for (const tr of $$("#payTable tbody tr")) {
    const r = byKey[tr.dataset.unit];
    $('[data-out="paid"]', tr).textContent = r.paid ? won(r.paid) : "";
    amtCell($('[data-out="unpaid"]', tr), r.unpaid);
  }
  for (const tr of $$("#meterTable tbody tr")) {
    const r = byKey[tr.dataset.unit];
    if (!r.has_meter) continue;
    const u = $('[data-out="usage"]', tr);
    u.textContent = r.usage ?? "";
    u.style.color = r.usage !== null && r.usage < 0 ? "var(--bad)" : "";
    $('[data-out="water"]', tr).textContent = won(r.water_fee);
    const flags = r.flags.filter((f) => f !== "전월 청구금 없음");
    $('[data-out="mflags"]', tr).innerHTML = flags.length
      ? flags.map((f) => `<span class="flag ${f.includes("음수") ? "bad" : ""}">${esc(f)}</span>`).join("")
      : r.usage !== null ? '<span class="flag ok">완료</span>' : "";
    const cur = $('[data-field="meter_cur"]', tr);
    cur.classList.toggle("bad", r.usage !== null && r.usage < 0);
  }
  const sums = Object.fromEntries(BILL_COLS.map((c) => [c, 0]));
  let total = 0;
  for (const tr of $$("#billTable tbody tr")) {
    const r = byKey[tr.dataset.unit];
    for (const c of BILL_COLS) {
      const td = $(`[data-bill="${c}"]`, tr);
      const text = r.texts[c];
      const v = r.items[c];
      td.textContent = text ? text : v ? won(v) : "";
      td.classList.toggle("muted", !!text);
      if (c === "S") amtCell(td, v);
      sums[c] += v || 0;
    }
    const t = $('[data-out="total"]', tr);
    t.textContent = won(r.total);
    t.style.color = r.total < 0 ? "var(--bad)" : "";
    total += r.total;
  }
  $("#billTable tfoot").innerHTML = `<tr><td colspan="3" class="l">합계 (${d.rows.length}세대)</td>${BILL_COLS.map((c) => `<td class="r">${won(sums[c])}</td>`).join("")}<td class="r strong">${won(total)}</td></tr>`;
  renderCards();
  if ($("#onlyTodo").checked) applyFilter();
}

function renderCards() {
  const s = state.detail.summary;
  const meterLeft = s.meter_needed - s.meter_done;
  $("#cards").innerHTML = `
    <div class="card"><div class="k">전월 청구 합계</div><div class="v">${won(s.prev_bill_sum)}</div><div class="s">${s.units}세대</div></div>
    <div class="card"><div class="k">납부 합계</div><div class="v">${won(s.paid_sum)}</div><div class="s">${s.paid_units}세대 납부 · ${s.unpaid_units}세대 미수 ${won(s.unpaid_sum)}</div></div>
    <div class="card ${meterLeft ? "attention" : "ok"}"><div class="k">수도 검침</div><div class="v">${s.meter_done} / ${s.meter_needed}</div><div class="s">${meterLeft ? `${meterLeft}세대 남음` : "모두 입력"} · 수도요금 ${won(s.water_sum)}</div></div>
    <div class="card ${s.flagged ? "attention" : ""}"><div class="k">확인 필요</div><div class="v">${s.flagged}</div><div class="s">미입력·음수·급증 세대</div></div>
    <div class="card main"><div class="k">금월 청구 합계</div><div class="v">${won(s.total)}</div><div class="s">${esc(state.detail.label)} · 톤당 ${won(state.detail.rate)}원</div></div>`;
}

function renderSaves() {
  const saves = state.detail.saves;
  $("#saveList").innerHTML = saves.length
    ? saves
        .map(
          (s) => `<li><span class="when">${s.saved_at.replace("T", " ")}<small>합계 ${won(s.total)} · 미수 ${s.unpaid_units}세대</small></span>
          <a class="btn ghost small" href="/api/saves/${s.id}/download">다운로드</a>
          <button class="btn ghost small" type="button" data-open="${s.id}">엑셀로 열기</button></li>`
        )
        .join("")
    : '<li class="muted">아직 저장한 파일이 없습니다. 위의 "저장하고 엑셀 만들기"를 눌러 주세요.</li>';
}

// ------------------------------------------------------------------ 필터

const TAB_HINT = {
  pay: "Enter·↓ 다음 세대 · '전액'은 계좌이체 칸에 전월 청구금을 채웁니다",
  meter: "금월 검침만 입력하면 됩니다 · 계량기 교체 때만 '사용량 직접'을 쓰세요",
  bill: "엑셀 고지서 탭에 들어가는 금액입니다",
  files: "",
};

function applyFilter() {
  if (!state.detail) return;
  const q = $("#search").value.trim();
  const todo = $("#onlyTodo").checked;
  const byKey = Object.fromEntries(state.detail.rows.map((r) => [r.key, r]));
  for (const tr of $$(".panel table.grid:not(#archiveTable) tbody tr")) {
    const r = byKey[tr.dataset.unit];
    if (!r) continue;
    let show = !state.dong || r.dong === state.dong;
    if (show && q) show = String(r.ho).includes(q) || r.name.includes(q) || r.pay_names.some((n) => n.includes(q));
    if (show && todo) {
      const tab = tr.closest(".panel").dataset.panel;
      if (tab === "pay") show = !r.paid || r.unpaid !== 0;
      else if (tab === "meter") show = r.has_meter && (r.usage === null || r.flags.some((f) => f !== "전월 청구금 없음"));
      else show = r.flags.length > 0 || r.total < 0;
    }
    tr.classList.toggle("hidden", !show);
  }
}

function setTab(tab) {
  state.tab = tab;
  for (const b of $$(".tabs button")) b.setAttribute("aria-selected", String(b.dataset.tab === tab));
  for (const p of $$(".panel")) p.hidden = p.dataset.panel !== tab;
  $("#tableTools").hidden = tab === "files";
  $("#tabHint").textContent = TAB_HINT[tab];
  $("#onlyTodoLabel").textContent = tab === "pay" ? "미납·차액 있는 세대만" : tab === "meter" ? "미입력·확인 필요만" : "확인 필요만";
  applyFilter();
}

// ------------------------------------------------------------------ 입력·동기화

function queueChange(unit, field, value) {
  (state.pending[unit] ||= {})[field] = value;
  const r = state.detail.rows.find((x) => x.key === unit);
  if (r) r.input[field] = value;
  setSync("입력 중…", "dirty");
  clearTimeout(queueChange._t);
  queueChange._t = setTimeout(flush, 500);
}

async function flush() {
  if (state.syncing) await state.syncing;
  const changes = state.pending;
  const due = state.dueDirty;
  if (!Object.keys(changes).length && !due) return;
  state.pending = {};
  state.dueDirty = null;
  state.syncing = (async () => {
    try {
      const d = await api(`/api/months/${state.ym}/inputs`, {
        method: "POST",
        body: JSON.stringify({ changes, due_date: due }),
      });
      mergeDetail(d);
      setSync("입력 저장됨 · 엑셀은 아직", "dirty");
    } catch (e) {
      for (const [u, f] of Object.entries(changes)) state.pending[u] = { ...f, ...(state.pending[u] || {}) };
      setSync("입력 저장 실패: " + e.message, "err");
    }
  })();
  await state.syncing;
  state.syncing = null;
}

function mergeDetail(d) {
  // 입력칸은 그대로 두고 계산 결과만 바꾼다 (커서 위치 유지)
  for (const r of d.rows) {
    const p = state.pending[r.key];
    if (p) Object.assign(r.input, p);
  }
  state.detail = d;
  updateComputed();
  renderSaves();
  renderNotes();
}

function onInput(e) {
  const el = e.target;
  if (!el.matches(".num-in")) return;
  const n = parseNum(el.value);
  el.classList.toggle("bad", Number.isNaN(n));
  if (Number.isNaN(n)) return;
  el.classList.toggle("filled", n !== null);
  queueChange(el.dataset.unit, el.dataset.field, n);
}

function onFocusIn(e) {
  const el = e.target;
  if (el.matches(".num-in")) {
    el.value = el.value.replace(/,/g, "");
    el.select();
    // 클릭으로 들어온 경우 mouseup이 선택을 풀지 않도록 한 번만 막는다
    const keep = (ev) => ev.preventDefault();
    el.addEventListener("mouseup", keep, { once: true });
    el.addEventListener("blur", () => el.removeEventListener("mouseup", keep), { once: true });
  }
}

function onFocusOut(e) {
  const el = e.target;
  if (el.matches(".num-in")) {
    const n = parseNum(el.value);
    if (!Number.isNaN(n)) el.value = won(n);
  }
}

function moveVert(el, dir) {
  const field = el.dataset.field;
  const table = el.closest("table");
  const list = $$(`tbody tr:not(.hidden) .num-in[data-field="${field}"]`, table);
  const i = list.indexOf(el);
  const next = list[i + dir];
  if (next) next.focus();
}

function onKeyDown(e) {
  const el = e.target;
  if (!el.matches(".num-in")) return;
  if (e.key === "Enter" || e.key === "ArrowDown") {
    e.preventDefault();
    moveVert(el, e.shiftKey && e.key === "Enter" ? -1 : 1);
  } else if (e.key === "ArrowUp") {
    e.preventDefault();
    moveVert(el, -1);
  } else if (e.key === "Escape") {
    el.blur();
  } else if (e.altKey && (e.key === "=" || e.key === "+") && el.dataset.field === "transfer") {
    e.preventDefault();
    fillFull(el.dataset.unit);
  }
}

function fillFull(unit) {
  const r = state.detail.rows.find((x) => x.key === unit);
  const v = r.input.prev_bill;
  if (v === null || v === undefined) return toast("전월 청구금이 비어 있습니다.");
  const inp = $(`#payTable .num-in[data-unit="${unit}"][data-field="transfer"]`);
  inp.value = won(v);
  inp.classList.add("filled");
  queueChange(unit, "transfer", v);
}

// ------------------------------------------------------------------ 저장

async function saveAll() {
  if (!state.ym) return;
  const btn = $("#btnSave");
  btn.disabled = true;
  setSync("엑셀 만드는 중…", "dirty");
  try {
    await flush();
    const res = await api(`/api/months/${state.ym}/save`, { method: "POST", body: "{}" });
    state.detail = res.detail;
    updateComputed();
    renderSaves();
    const st = await api("/api/state");
    state.months = st.months;
    renderMonthSelect();
    setSync("엑셀 저장됨 " + state.detail.saves[0].saved_at.slice(5, 16).replace("T", " "));
    toast(`<span>${esc(res.saved.name)} 저장했습니다</span><a href="/api/saves/${res.saved.id}/download">다운로드</a><button data-open="${res.saved.id}">엑셀로 열기</button>`, 8000);
  } catch (e) {
    setSync("저장 실패", "err");
    toast("저장하지 못했습니다: " + esc(e.message), 8000);
  } finally {
    btn.disabled = false;
  }
}

async function openSave(id) {
  try {
    await api(`/api/saves/${id}/open`, { method: "POST", body: "{}" });
  } catch (e) {
    toast("열지 못했습니다: " + esc(e.message));
  }
}

// ------------------------------------------------------------------ 가져오기·다음 달

function openImport() {
  $("#importError").textContent = "";
  $("#importForm").reset();
  $("#importDialog").showModal();
}

async function guessMonth() {
  const f = $("#importFile").files[0];
  if (!f) return;
  const g = await api(`/api/guess-month?name=${encodeURIComponent(f.name)}`);
  if (g.ym) $("#importMonth").value = g.ym;
}

async function doImport() {
  const f = $("#importFile").files[0];
  const ym = $("#importMonth").value;
  if (!f || !ym) return ($("#importError").textContent = "파일과 청구월을 골라 주세요.");
  if (state.months.some((m) => m.ym === ym) && !confirm(`${ym} 달이 이미 있습니다. 이 파일 내용으로 바꿀까요?`)) return;
  $("#importGo").disabled = true;
  $("#importError").textContent = "읽는 중…";
  try {
    await flush();
    const res = await api(`/api/import?ym=${ym}&name=${encodeURIComponent(f.name)}`, { method: "POST", body: f });
    $("#importDialog").close();
    state.ym = res.ym;
    await boot();
    toast(`${res.units}세대를 가져왔습니다.`);
  } catch (e) {
    $("#importError").textContent = e.message;
  } finally {
    $("#importGo").disabled = false;
  }
}

function openNext() {
  const d = state.detail;
  const [y, m] = d.ym.split("-").map(Number);
  const nm = m === 12 ? 1 : m + 1;
  const left = d.summary.meter_needed - d.summary.meter_done;
  $("#nextTitle").textContent = `${m === 12 ? y + 1 : y}년 ${nm}월분 시작`;
  $("#nextList").innerHTML = `
    <li>전월 청구금 ← ${m}월분 금월 청구금 (자동 복사)</li>
    <li>전월 검침 ← ${m}월말 검침값, 전월 사용량 ← ${m}월 사용량</li>
    <li>계좌이체·현금·금월 검침 칸은 비웁니다</li>
    <li>파일명, 탭 안의 월 이름, 고지서 'O월분'은 저장할 때 ${nm}월로 바뀝니다</li>
    <li>기준 파일은 ${m}월분의 마지막 저장 파일입니다${d.saves.length ? "" : " — <b>아직 저장하지 않아 시작할 수 없습니다</b>"}</li>
    ${left ? `<li class="error">${m}월말 검침이 비어 있는 세대가 ${left}곳 있습니다. 그 세대는 다음 달 전월 검침도 비어 있게 됩니다.</li>` : ""}`;
  $("#nextError").textContent = "";
  $("#nextDialog").showModal();
}

async function doNext() {
  $("#nextGo").disabled = true;
  try {
    await flush();
    const res = await api(`/api/months/${state.ym}/next`, { method: "POST", body: "{}" });
    $("#nextDialog").close();
    state.ym = res.ym;
    await boot();
    setTab("meter");
    toast(`${res.ym.replace("-", "년 ")}월분을 시작했습니다. 검침과 납부를 입력해 주세요.`);
  } catch (e) {
    $("#nextError").textContent = e.message;
  } finally {
    $("#nextGo").disabled = false;
  }
}

async function rescan() {
  try {
    await flush();
    const res = await api("/api/scan", { method: "POST", body: "{}" });
    toast(res.notes.length ? res.notes.map(esc).join("<br>") : "전월 자료 폴더에 새 파일이 없습니다.", 9000);
    if (!state.ym && res.months.length) state.ym = res.months[0].ym;
    await boot();
  } catch (e) {
    toast("읽지 못했습니다: " + esc(e.message));
  }
}

// ------------------------------------------------------------------ 기간 조회

function archiveQuery() {
  const s = $("#rangeStart").value, e = $("#rangeEnd").value;
  const all = $("#allVersions").checked ? "&all=1" : "";
  return `start=${s}&end=${e}&basis=${state.basis}${all}`;
}

function syncArchiveLinks() {
  const ok = $("#rangeStart").value && $("#rangeEnd").value;
  for (const [id, path] of [["#lnkArchiveXlsx", "export.xlsx"], ["#lnkArchiveZip", "export.zip"]]) {
    const a = $(id);
    a.href = ok ? `/api/archive/${path}?${archiveQuery()}` : "#";
    a.setAttribute("aria-disabled", String(!ok));
  }
}

async function runArchive() {
  syncArchiveLinks();
  const tb = $("#archiveTable tbody");
  try {
    const res = await api(`/api/archive?${archiveQuery()}`);
    tb.innerHTML = res.rows.length
      ? res.rows
          .map(
            (r) => `<tr><td class="l">${r.ym}</td><td class="l">${r.saved_at.replace("T", " ")}</td>
          <td class="r">${won(r.total)}</td><td class="r">${r.unpaid_units}</td>
          <td><a class="btn ghost small" href="/api/saves/${r.id}/download">다운로드</a></td></tr>`
          )
          .join("")
      : '<tr><td colspan="5" class="muted">이 기간에 저장한 파일이 없습니다.</td></tr>';
  } catch (e) {
    tb.innerHTML = `<tr><td colspan="5" class="error">${esc(e.message)}</td></tr>`;
  }
}

// ------------------------------------------------------------------ 연결

function bind() {
  $("#monthSelect").addEventListener("change", (e) => loadMonth(e.target.value));
  $("#btnSave").addEventListener("click", saveAll);
  $("#btnImport").addEventListener("click", openImport);
  $("#btnImportEmpty").addEventListener("click", openImport);
  $("#importFile").addEventListener("change", guessMonth);
  $("#importGo").addEventListener("click", doImport);
  $("#btnNext").addEventListener("click", openNext);
  $("#nextGo").addEventListener("click", doNext);

  $("#btnArchive").addEventListener("click", runArchive);
  for (const id of ["#rangeStart", "#rangeEnd", "#allVersions"]) $(id).addEventListener("change", syncArchiveLinks);
  $("#basisSeg").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    state.basis = b.dataset.basis;
    for (const x of $$("#basisSeg button")) x.classList.toggle("on", x === b);
    syncArchiveLinks();
  });

  $(".tabs").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-tab]");
    if (b) setTab(b.dataset.tab);
  });
  $(".toolbar .seg").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    state.dong = b.dataset.dong;
    for (const x of $$(".toolbar .seg button")) x.classList.toggle("on", x === b);
    applyFilter();
  });
  $("#search").addEventListener("input", applyFilter);
  $("#onlyTodo").addEventListener("change", applyFilter);
  $("#dueDate").addEventListener("change", (e) => {
    state.dueDirty = e.target.value;
    setSync("입력 중…", "dirty");
    flush();
  });

  const main = $("#main");
  main.addEventListener("input", onInput);
  main.addEventListener("focusin", onFocusIn);
  main.addEventListener("focusout", onFocusOut);
  main.addEventListener("keydown", onKeyDown);
  document.addEventListener("click", (e) => {
    const f = e.target.closest("[data-fill]");
    if (f) fillFull(f.dataset.fill);
    const o = e.target.closest("[data-open]");
    if (o) openSave(o.dataset.open);
    const fo = e.target.closest("[data-folder]");
    if (fo) api(`/api/open-folder?which=${fo.dataset.folder}`, { method: "POST", body: "{}" }).catch((err) => toast(esc(err.message)));
    if (e.target.closest("[data-scan]")) rescan();
    if (e.target.closest("#btnFillPrev")) fillPrevBill();
  });
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") {
      e.preventDefault();
      saveAll();
    }
  });
  window.addEventListener("beforeunload", (e) => {
    if (Object.keys(state.pending).length) {
      flush();
      e.preventDefault();
    }
  });

  const today = new Date();
  const iso = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  $("#rangeEnd").value = iso(today);
  $("#rangeStart").value = iso(new Date(today.getFullYear(), 0, 1));
  syncArchiveLinks();
}

bind();
setTab("pay");
boot().catch((e) => toast("시작하지 못했습니다: " + esc(e.message), 10000));
