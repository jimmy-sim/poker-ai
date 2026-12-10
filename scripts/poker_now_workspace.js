"use strict";

const token = document.querySelector('meta[name="review-token"]').content;
const $ = (id) => document.getElementById(id);
let current = null;
let previewUrl = null;

function status(message, error = false) {
  const node = $("status");
  node.textContent = message;
  node.className = error ? "error" : "ok";
}

async function request(path, options = {}) {
  const headers = { "X-Review-Token": token, ...(options.headers || {}) };
  const response = await fetch(path, { ...options, headers, cache: "no-store" });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `Local request failed (${response.status})`);
  return data;
}

function setPreview(blob, note) {
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = blob ? URL.createObjectURL(blob) : null;
  $("preview").hidden = !blob;
  if (blob) $("preview").src = previewUrl;
  else $("preview").removeAttribute("src");
  $("image-note").textContent = note;
}

function displayValue(value) { return value === null || value === undefined ? "?" : String(value); }
function cardsValue(cards) { return cards.length ? cards.map((card) => displayValue(card.value)).join(" ") : "?"; }
function fieldSources(fields) {
  return fields.map((field) => `${field.source}${field.note ? ` — ${field.note}` : ""}`).join("; ") || "unknown";
}

function addField(parent, labelText, path, value, source) {
  const wrap = document.createElement("div");
  wrap.className = "field";
  const label = document.createElement("label");
  label.textContent = labelText;
  const input = document.createElement("input");
  input.type = "text";
  input.value = value;
  input.dataset.initial = value;
  input.dataset.path = path;
  input.setAttribute("aria-label", labelText);
  label.appendChild(input);
  const provenance = document.createElement("small");
  provenance.textContent = source;
  wrap.append(label, provenance);
  parent.appendChild(wrap);
}

function render(data) {
  current = data;
  $("empty-state").hidden = true;
  $("review").hidden = false;
  const state = data.state;
  const fields = $("fields");
  fields.replaceChildren();
  const grid = document.createElement("div");
  grid.className = "field-grid";
  for (const [label, path] of [
    ["Game type", "game_type"], ["Street", "street"], ["Pot (chips)", "pot"],
    ["Small blind (chips)", "small_blind"], ["Big blind (chips)", "big_blind"],
    ["Ante (chips)", "ante"], ["Dealer (seat N)", "dealer"],
  ]) {
    const field = state[path];
    addField(grid, label, path, displayValue(field.value), fieldSources([field]));
  }
  addField(grid, "Public board (for example: Qc 3d 5d)", "board",
    cardsValue(state.board), fieldSources(state.board));
  addField(grid, "Visible cards not assigned to a seat", "unassociated_cards",
    cardsValue(state.unassociated_cards), fieldSources(state.unassociated_cards));
  fields.appendChild(grid);
  const history = $("correction-history");
  const corrections = $("corrections");
  corrections.replaceChildren();
  for (const change of data.corrections || []) {
    const item = document.createElement("li");
    item.textContent = `${change.field}: ${change.value === "?" ? "set to unknown" : change.value}`;
    corrections.appendChild(item);
  }
  history.hidden = corrections.childElementCount === 0;

  const seats = $("seats");
  seats.replaceChildren();
  const seatSelect = $("user-seat");
  seatSelect.replaceChildren(new Option("Unknown / not confirmed", "unknown"));
  state.seats.forEach((seat, index) => {
    const number = index + 1;
    seatSelect.add(new Option(`Seat ${number}: ${displayValue(seat.label.value)}`, String(number)));
    const section = document.createElement("section");
    section.className = "seat";
    const heading = document.createElement("strong");
    heading.textContent = `Seat ${number} — occupied; in-hand status may be unknown`;
    const row = document.createElement("div");
    row.className = "seat-fields";
    addField(row, "Player label", `seat.${number}.label`, displayValue(seat.label.value), fieldSources([seat.label]));
    addField(row, "Displayed stack (chips)", `seat.${number}.stack`, displayValue(seat.stack.value), fieldSources([seat.stack]));
    addField(row, "Hand status (folded / in hand / ?)", `seat.${number}.status`, displayValue(seat.hand_status.value), fieldSources([seat.hand_status]));
    addField(row, "Visible cards (up to two)", `seat.${number}.cards`, cardsValue(seat.visible_cards), fieldSources(seat.visible_cards));
    section.append(heading, row);
    seats.appendChild(section);
  });
  const supplied = data.supplied || {};
  seatSelect.value = supplied.user_seat == null ? "unknown" : String(supplied.user_seat);
  $("folded").value = supplied.already_folded == null ? "unknown" : supplied.already_folded ? "yes" : "no";
  $("turn-owner").value = supplied.turn_owner || "unknown";
  $("retain-image").checked = Boolean(data.image_retained);
  $("retain-image").disabled = !data.image_available;
}

async function importFile(file) {
  if (!file) return;
  if (!["image/png", "image/jpeg"].includes(file.type) || file.size === 0 || file.size > 15000000) {
    status("Select a nonempty PNG or JPEG no larger than 15 MB.", true);
    return;
  }
  status("Reading this image locally… Existing confirmed work is still available if recognition fails.");
  try {
    const data = await request("/api/import", {
      method: "POST", body: file,
      headers: { "Content-Type": file.type, "X-Image-Name": encodeURIComponent(file.name) },
    });
    render(data);
    setPreview(file, "Local preview. The original is not saved unless you check the private-copy option.");
    status("Draft extracted. Confirm your seat, correct fields, then validate and save.");
  } catch (error) {
    status(`Recognition failed: ${error.message}. The previous draft remains open.`, true);
  }
}

async function refreshSaved() {
  try {
    const data = await request("/api/list");
    const select = $("saved-list");
    const prior = select.value;
    select.replaceChildren(new Option("Choose saved state", ""));
    for (const name of data.names) select.add(new Option(name, name));
    select.value = prior;
  } catch (error) { status(`Could not list local saved states: ${error.message}`, true); }
}

async function reopen() {
  const name = $("saved-list").value;
  if (!name) { status("Choose a saved state first.", true); return; }
  try {
    const data = await request(`/api/open?name=${encodeURIComponent(name)}`);
    render(data);
    if (data.image_available) {
      const response = await fetch(`/api/image?draft=${encodeURIComponent(data.draft_id)}`,
        { headers: { "X-Review-Token": token }, cache: "no-store" });
      if (!response.ok) throw new Error("private image copy could not be loaded");
      setPreview(await response.blob(), "Private copy retained with this saved state.");
    } else {
      setPreview(null, data.image_missing
        ? "The saved image copy is missing. The confirmed state remains editable; no OCR was run."
        : "No image copy was retained. The confirmed state remains editable; no OCR was run.");
    }
    status(`Reopened ${name} without recognition. Corrections and provenance are retained.`);
  } catch (error) { status(`Could not reopen state: ${error.message}. Current work remains open.`, true); }
}

async function save() {
  if (!current) { status("Import or reopen a state first.", true); return; }
  const edits = Array.from(document.querySelectorAll("input[data-path]"))
    .filter((input) => input.value.trim() !== input.dataset.initial)
    .map((input) => ({ field: input.dataset.path, value: input.value.trim() }));
  const seat = $("user-seat").value;
  const folded = $("folded").value;
  const body = {
    draft_id: current.draft_id, edits,
    user_seat: seat === "unknown" ? null : Number(seat),
    already_folded: folded === "unknown" ? null : folded === "yes",
    turn_owner: $("turn-owner").value,
    retain_image: $("retain-image").checked,
  };
  try {
    const saved = await request("/api/save", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    render({ ...current, ...saved, draft_id: current.draft_id, image_available: current.image_available });
    $("retain-image").checked = saved.image_retained;
    status(`Validated and saved privately: ${saved.path}`);
    await refreshSaved();
    $("saved-list").value = saved.name;
  } catch (error) { status(`Not saved: ${error.message}. Your edits remain on screen.`, true); }
}

$("image-file").addEventListener("change", (event) => importFile(event.target.files[0]));
const zone = $("drop-zone");
zone.addEventListener("dragover", (event) => { event.preventDefault(); zone.classList.add("drag"); });
zone.addEventListener("dragleave", () => zone.classList.remove("drag"));
zone.addEventListener("drop", (event) => {
  event.preventDefault(); zone.classList.remove("drag"); importFile(event.dataTransfer.files[0]);
});
$("reopen").addEventListener("click", reopen);
$("save").addEventListener("click", save);
refreshSaved();
