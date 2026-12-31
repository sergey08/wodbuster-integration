/* WodBuster card: week agenda mirroring the app.
 * Day selector, classes by hour, slot grid with attendee photos,
 * tap a free slot to book, "Notify me" button when full.
 */
const WB_I18N = {
  en: {
    title: "WodBuster",
    noAgenda: "No WodBuster agenda found. Add the integration first.",
    noClasses: "No classes this day.",
    notPublished: "This day is not published yet.",
    finished: "Finished",
    booked: "You are booked",
    waiting: "On the waiting list",
    waitingAuto: "On the waiting list · will book itself if a spot frees",
    full: "Full",
    free: "free spots",
    notifyMe: "Notify me",
    leaveWaitlist: "Leave waiting list",
    cancel: "Cancel booking",
    book: "Book",
    confirmBook: "Book",
    confirmCancel: "Cancel your booking for",
    confirmCancelFull: "This class is full: you may not get the spot back. Cancel anyway?",
    confirmLate: "Late cancellation: the class counts as attended and uses a credit. Cancel anyway?",
    today: "Today",
    attendees: "Signed up",
    editorAccount: "Account and gym",
    editorAccountAuto: "Automatic (only one account)",
    editorAccountHint: "Pick which WodBuster user this card shows. With several accounts added, each card needs its own.",
    editorTitle: "Title",
    editorTitleHint: "Leave empty to show the gym name.",
    editorShowAttendees: "Show attendee photos and names",
    editorShowAttendeesHint: "Off: only free and taken spots, without who is signed up.",
    editorShowAuto: "Show automatic booking",
    editorShowAutoHint: "The toggle and Configure panel for pre-booking from this card.",
    chooseAccount: "Several WodBuster accounts are added. Edit this card and pick the account and gym it should show; agendas are never mixed.",
    accountMissing: "The account picked for this card is not loaded. Edit the card and pick an account, or check the integration.",
    autoBooking: "Automatic booking",
    autoHint: "Off: book by hand from this card. On: pre-books your schedule when the week opens. Tap Configure to change it here.",
    sundayAuto: "Sunday: automatic",
    sundayFixed: "Sunday check {time}",
    configure: "Configure",
    modeFixed: "Same time",
    modePerDay: "Per day",
    fixedTime: "Time",
    perDayHint: "Mark the days to pre-book and pick a time for each. Unmarked days are skipped.",
    bookDay: "Pre-book",
    dayOff: "Off",
    sundayCheck: "Sunday check",
    sundayAutoOpt: "Automatic",
    sundayFixedOpt: "Fixed time",
    sundayFixedHint: "Checks at that time on Sunday, retries every 5 minutes for two hours and warns you if it could not pre-book.",
    save: "Save",
    cancelEdit: "Cancel",
    saved: "Pre-booking saved.",
    error: "Something went wrong. Check Home Assistant notifications.",
    planCredits: "{n} credits left",
    planCreditsUntil: "{n} credits left · until {date}",
    planUntil: "Plan until {date}",
    planNextPayment: "Next payment {date}",
    planDirectDebit: "Direct debit",
    planCourtesy: "{n} courtesy days",
    moveConfirm: "You are booked at {from}. To move, that booking is cancelled first and {activity} {to} is booked right after; if it fails, your {from} booking is restored. Go ahead?",
    moved: "Moved: cancelled {from}, booked {to}.",
    waitlistKeep: "This class is full. Join the waiting list and keep your {from} booking?",
    close: "Close",
    viewPhoto: "View photo of {name}",
    prevPhoto: "Previous photo",
    nextPhoto: "Next photo",
    places: "{booked}/{capacity} spots",
    moveTo: "Move to this time",
    unknownState: "WodBuster state \u201c{state}\u201d: booking is not offered here. Try the app.",
    alreadyBooked: "You are already booked at {time}.",
  },
  es: {
    title: "WodBuster",
    noAgenda: "No se encuentra la agenda de WodBuster. Añade primero la integración.",
    noClasses: "No hay clases este día.",
    notPublished: "Este día aún no está publicado.",
    finished: "Finalizada",
    booked: "Estás apuntado",
    waiting: "En lista de espera",
    waitingAuto: "En lista de espera · se apuntará sola si se libera una plaza",
    full: "Completa",
    free: "plazas libres",
    notifyMe: "Avísame",
    leaveWaitlist: "Salir de la lista de espera",
    cancel: "Borrar reserva",
    book: "Apuntarme",
    confirmBook: "Apuntarte a",
    confirmCancel: "¿Borrar tu reserva de",
    confirmCancelFull: "La clase está llena: puede que no recuperes la plaza. ¿Borrar igualmente?",
    confirmLate: "Cancelación tardía: la clase cuenta como asistida y gasta un crédito. ¿Borrar igualmente?",
    today: "Hoy",
    attendees: "Apuntados",
    editorAccount: "Cuenta y gimnasio",
    editorAccountAuto: "Automático (una sola cuenta)",
    editorAccountHint: "Elige qué usuario de WodBuster enseña esta tarjeta. Con varias cuentas añadidas, cada tarjeta necesita la suya.",
    editorTitle: "Título",
    editorTitleHint: "Déjalo vacío para enseñar el nombre del gimnasio.",
    editorShowAttendees: "Ver fotos y nombres de los apuntados",
    editorShowAttendeesHint: "Apagado: solo huecos libres y ocupados, sin quién está apuntado.",
    editorShowAuto: "Ver la reserva automática",
    editorShowAutoHint: "El interruptor y el panel Configurar para prerreservar desde esta tarjeta.",
    chooseAccount: "Hay varias cuentas de WodBuster añadidas. Edita esta tarjeta y elige la cuenta y el gimnasio que debe enseñar; las agendas nunca se mezclan.",
    accountMissing: "La cuenta elegida para esta tarjeta no está cargada. Edita la tarjeta y elige una cuenta, o revisa la integración.",
    autoBooking: "Reserva automática",
    autoHint: "Apagada: te apuntas a mano desde esta tarjeta. Encendida: prerreserva tu horario al abrir la semana. Toca Configurar para cambiarlo aquí.",
    sundayAuto: "Domingo: automático",
    sundayFixed: "Revisión domingo {time}",
    configure: "Configurar",
    modeFixed: "Misma hora",
    modePerDay: "Por días",
    fixedTime: "Hora",
    perDayHint: "Marca los días que quieres prerreservar y elige su hora. Los días sin marcar se saltan.",
    bookDay: "Prerreservar",
    dayOff: "Apagado",
    sundayCheck: "Revisión del domingo",
    sundayAutoOpt: "Automático",
    sundayFixedOpt: "Hora fija",
    sundayFixedHint: "Revisa a esa hora el domingo, reintenta cada 5 minutos durante dos horas y te avisa si no consigue prerreservar.",
    save: "Guardar",
    cancelEdit: "Cancelar",
    saved: "Prerreserva guardada.",
    error: "Algo ha fallado. Revisa las notificaciones de Home Assistant.",
    planCredits: "Te quedan {n} créditos",
    planCreditsUntil: "Te quedan {n} créditos · hasta el {date}",
    planUntil: "Plan hasta el {date}",
    planNextPayment: "Próximo pago el {date}",
    planDirectDebit: "Domiciliado",
    planCourtesy: "{n} días de cortesía",
    moveConfirm: "Estás apuntado a las {from}. Para cambiar, primero se borra esa reserva y enseguida se reserva {activity} {to}; si falla, se recupera la de las {from}. ¿Seguir?",
    moved: "Cambiado: borrada la de las {from}, reservada la de las {to}.",
    waitlistKeep: "Esta clase está llena. ¿Entrar en lista de espera y mantener tu reserva de las {from}?",
    close: "Cerrar",
    viewPhoto: "Ver foto de {name}",
    prevPhoto: "Foto anterior",
    nextPhoto: "Foto siguiente",
    places: "{booked}/{capacity} plazas",
    moveTo: "Cambiar a esta hora",
    unknownState: "Estado de WodBuster \u00ab{state}\u00bb: aqu\u00ed no se ofrece reserva. Prueba en la app.",
    alreadyBooked: "Ya estás apuntado a las {time}.",
  },
};

// Day the card opens on: today when it is on screen (Sunday stays the
// opening day even when next week is already visible on Sunday
// afternoon). If today is not in the agenda, the first future day
// with published classes, then the first future day, then the last
// day shown. Only the opening day: a day picked by hand is kept
// across refreshes.
function wbDefaultDate(days, todayIso) {
  if (!days.length) return null;
  const today = days.find((d) => d.date === todayIso);
  if (today) return today.date;
  const future = days.filter((d) => d.date > todayIso);
  const withClasses = future.find((d) => d.published && d.classes && d.classes.length);
  if (withClasses) return withClasses.date;
  if (future.length) return future[0].date;
  return days[days.length - 1].date;
}

// Hour tab the card opens on for a day: the hour you are booked
// into that day, else (today) the next class still to come, else
// your automatic-booking hour when it exists that day, else the
// first class still to come, else the first hour. Only the opening
// hour: an hour picked by hand is kept across refreshes.
function wbDefaultTime(classes, isToday, nowTime, autoTime) {
  if (!classes || !classes.length) return null;
  const booked = classes.find((c) => c.booked_by_me);
  if (booked) return booked.time;
  if (isToday) {
    const next = classes.find((c) => c.time > nowTime && c.state !== "Finalizada");
    if (next) return next.time;
  }
  if (autoTime && classes.some((c) => c.time === autoTime)) return autoTime;
  const upcoming = classes.find((c) => c.state !== "Finalizada");
  return (upcoming || classes[0]).time;
}

// Accounts present in the states: one per config entry, grouped
// by the stable account_id the integration stamps on its agenda,
// plan and auto-booking entities. Entities from an older version
// without account_id count as one legacy account, so a card from
// before the selector keeps working untouched.
function wbAccounts(states) {
  const accounts = new Map();
  for (const [entityId, state] of Object.entries(states || {})) {
    const attrs = (state && state.attributes) || {};
    if (!attrs.wodbuster_day && !attrs.wodbuster_plan
        && !attrs.wodbuster_auto_switch) continue;
    const id = attrs.account_id || "";
    if (!accounts.has(id)) {
      accounts.set(id, {
        id,
        label: attrs.account_label || attrs.gym_name || attrs.box
          || "WodBuster",
        gymName: attrs.gym_name || null,
        entityIds: [],
      });
    }
    const account = accounts.get(id);
    account.entityIds.push(entityId);
    if (attrs.account_label) account.label = attrs.account_label;
    if (attrs.gym_name) account.gymName = attrs.gym_name;
  }
  return [...accounts.values()]
    .sort((a, b) => a.label.localeCompare(b.label));
}

// Which account a card shows. The editor's pick wins; a legacy
// entities: filter that names entities of exactly one account
// keeps meaning that account; a single account needs no pick.
// Several accounts and no pick is ambiguous: the card asks for a
// pick instead of mixing agendas. A pick that is not loaded is
// missing, never silently swapped for another user.
function wbResolveAccount(accounts, config) {
  const cfg = config || {};
  if (cfg.account) {
    const picked = accounts.find((a) => a.id === cfg.account);
    return picked
      ? { status: "ok", account: picked }
      : { status: "missing", account: null };
  }
  if (Array.isArray(cfg.entities) && cfg.entities.length) {
    const named = accounts.filter((a) =>
      a.entityIds.some((id) => cfg.entities.includes(id)));
    if (named.length === 1) return { status: "ok", account: named[0] };
    if (named.length > 1) return { status: "ambiguous", account: null };
  }
  if (accounts.length === 1) return { status: "ok", account: accounts[0] };
  if (!accounts.length) return { status: "none", account: null };
  return { status: "ambiguous", account: null };
}

function wbLang(hass) {
  const lang = (hass && hass.language) || "en";
  return WB_I18N[lang.slice(0, 2)] ? lang.slice(0, 2) : "en";
}

// Readable pre-booking summary beside the toggle, e.g. "L-V 14:15"
// or "L 14:15 \u00b7 X 18:30", plus the Sunday check mode. Falls back
// to building it from the raw attributes on older integrations.
function wbAutoSummary(auto, lang, t) {
  if (!auto) return "";
  let summary = lang === "es" ? auto.summaryEs : auto.summaryEn;
  if (!summary && auto.time) summary = String(auto.time).slice(0, 5);
  const sunday = auto.sundayMode === "fixed" && auto.sundayTime
    ? t.sundayFixed.replace("{time}", String(auto.sundayTime).slice(0, 5))
    : t.sundayAuto;
  return [summary, sunday].filter(Boolean).join(" \u00b7 ");
}

class WodBusterCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._selectedDate = null;
    this._userSelectedDate = null; // set only by tapping a day
    this._userSelectedTime = {}; // date -> time, set only by tapping an hour
    this._busy = new Set();
    this._autoEdit = null; // pre-booking draft while the panel is open
    this._autoError = "";
    this._autoSaved = false;
    this._lightbox = null; // {people: [{name, photo}], index} of the class
    this._onKeydown = (ev) => {
      if (!this._lightbox) return;
      if (ev.key === "Escape") {
        this._lightbox = null;
        this._render();
      } else if (ev.key === "ArrowLeft") {
        this._lightboxNav(-1);
      } else if (ev.key === "ArrowRight") {
        this._lightboxNav(1);
      }
    };
  }

  connectedCallback() {
    document.addEventListener("keydown", this._onKeydown);
  }

  disconnectedCallback() {
    document.removeEventListener("keydown", this._onKeydown);
  }

  setConfig(config) {
    this._config = config || {};
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    // While the pre-booking panel is open, state updates must not
    // re-render: rebuilding the DOM closes the native time
    // dropdown the moment it opens and drops focus. The agenda
    // below refreshes again on save or cancel.
    if (this._autoEdit) return;
    this._render();
  }

  getCardSize() {
    return 6;
  }

  static getConfigElement() {
    return document.createElement("wodbuster-card-editor");
  }

  static getStubConfig() {
    return { type: "custom:wodbuster-card" };
  }

  _t() {
    return WB_I18N[wbLang(this._hass)];
  }

  _account() {
    if (!this._hass) return { status: "none", account: null, accounts: [] };
    const accounts = wbAccounts(this._hass.states);
    return { ...wbResolveAccount(accounts, this._config), accounts };
  }

  _days() {
    if (!this._hass) return [];
    const resolved = this._account();
    if (resolved.status !== "ok") return [];
    const accountId = resolved.account.id;
    const days = [];
    for (const [entityId, state] of Object.entries(this._hass.states)) {
      const attrs = state.attributes || {};
      if (!attrs.wodbuster_day || !attrs.date) continue;
      if ((attrs.account_id || "") !== accountId) continue;
      if (!this._config.account && this._config.entities
          && !this._config.entities.includes(entityId)) continue;
      days.push({
        entityId,
        date: attrs.date,
        weekday: attrs.weekday,
        published: attrs.published !== false,
        classes: attrs.classes || [],
        waitlistAutoBook: attrs.waitlist_auto_book !== false,
        gymName: attrs.gym_name || null,
        box: attrs.box || null,
      });
      if (attrs.next_date) {
        days.push({
          entityId,
          date: attrs.next_date,
          weekday: attrs.weekday,
          published: attrs.next_published !== false,
          classes: attrs.next_classes || [],
          waitlistAutoBook: attrs.waitlist_auto_book !== false,
          gymName: attrs.gym_name || null,
          box: attrs.box || null,
          nextWeek: true,
        });
      }
    }
    days.sort((a, b) => a.date.localeCompare(b.date));
    return days;
  }

  _autoSwitch() {
    if (!this._hass) return null;
    const resolved = this._account();
    if (resolved.status !== "ok") return null;
    for (const [entityId, state] of Object.entries(this._hass.states)) {
      if (state.attributes && state.attributes.wodbuster_auto_switch
          && (state.attributes.account_id || "") === resolved.account.id) {
        return { entityId, on: state.state === "on",
                 time: state.attributes.auto_time,
                 weekdays: state.attributes.auto_weekdays,
                 mode: state.attributes.auto_mode,
                 dayTimes: state.attributes.auto_day_times,
                 dayEnabled: state.attributes.auto_day_enabled,
                 sundayMode: state.attributes.sunday_mode,
                 sundayTime: state.attributes.sunday_time,
                 summaryEs: state.attributes.auto_summary_es,
                 summaryEn: state.attributes.auto_summary_en };
      }
    }
    return null;
  }

  _plan() {
    if (!this._hass) return null;
    const resolved = this._account();
    if (resolved.status !== "ok") return null;
    for (const state of Object.values(this._hass.states)) {
      const attrs = state.attributes || {};
      if (attrs.wodbuster_plan
          && (attrs.account_id || "") === resolved.account.id) return attrs;
    }
    return null;
  }

  _gymName(days) {
    const plan = this._plan();
    if (plan && plan.gym_name) return plan.gym_name;
    const day = (days || []).find((d) => d.gymName);
    return day ? day.gymName : null;
  }

  async _toggleAuto() {
    const sw = this._autoSwitch();
    if (!sw || this._busy.has("auto")) return;
    this._busy.add("auto");
    this._render();
    try {
      await this._hass.callService("switch", sw.on ? "turn_off" : "turn_on",
        { entity_id: sw.entityId });
    } catch (err) {
      window.alert(this._t().error);
    } finally {
      this._busy.delete("auto");
      this._render();
    }
  }

  // Pre-booking panel: the draft lives on the element, so agenda
  // refreshes re-rendering the card never lose what is being edited.
  _openAutoEdit() {
    const auto = this._autoSwitch();
    if (!auto) return;
    const keys = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
    const fixedTime = auto.time ? String(auto.time).slice(0, 5) : "14:15";
    const dayTimes = {};
    for (const key of keys) {
      const value = auto.dayTimes && auto.dayTimes[key];
      // Unmarked days keep a visible hour, ready to mark again.
      dayTimes[key] = value ? String(value).slice(0, 5) : fixedTime;
    }
    const dayEnabled = Array.isArray(auto.dayEnabled)
      ? keys.filter((key) => auto.dayEnabled.includes(key))
      : keys.filter((key) => auto.dayTimes && auto.dayTimes[key]);
    this._autoEdit = {
      mode: auto.mode === "per_day" ? "per_day" : "fixed",
      time: fixedTime,
      weekdays: Array.isArray(auto.weekdays) && auto.weekdays.length
        ? [...auto.weekdays] : ["mon", "tue", "wed", "thu", "fri"],
      dayTimes,
      dayEnabled,
      sundayMode: auto.sundayMode === "fixed" ? "fixed" : "auto",
      sundayTime: auto.sundayTime
        ? String(auto.sundayTime).slice(0, 5) : "18:00",
    };
    this._autoError = "";
    this._autoSaved = false;
    this._render();
  }

  _closeAutoEdit() {
    this._autoEdit = null;
    this._autoError = "";
    this._render();
  }

  async _saveAutoEdit() {
    const draft = this._autoEdit;
    if (!draft || this._busy.has("auto-save")) return;
    this._busy.add("auto-save");
    this._autoError = "";
    this._render();
    try {
      const resolved = this._account();
      await this._hass.callService("wodbuster", "set_auto_booking", {
        ...(resolved.status === "ok" && resolved.account.id
          ? { entry_id: resolved.account.id } : {}),
        auto_mode: draft.mode,
        auto_time: draft.time,
        auto_weekdays: draft.weekdays,
        auto_day_times: draft.dayTimes,
        auto_day_enabled: draft.dayEnabled,
        sunday_mode: draft.sundayMode,
        sunday_time: draft.sundayTime,
      }, undefined, true, true);
      this._autoEdit = null;
      this._autoSaved = true;
    } catch (err) {
      const message = String((err && err.message) || err)
        .replace(/^Failed to call service [^.]+\.[^.]*\.\s*/, "");
      const raw = /NoneType|expected a dictionary|Failed to process/
        .test(message);
      this._autoError = raw || !message ? this._t().error : message;
    } finally {
      this._busy.delete("auto-save");
      this._render();
    }
  }

  // Real class hours from the agenda, for the time dropdowns.
  _agendaTimes() {
    const times = new Set();
    for (const day of this._days()) {
      for (const c of day.classes || []) {
        if (c.time) times.add(String(c.time).slice(0, 5));
      }
    }
    return [...times].sort();
  }

  _autoPanelHtml(t) {
    const draft = this._autoEdit;
    if (!draft) return "";
    const lang = wbLang(this._hass);
    const keys = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
    // 2024-01-01 was a Monday: weekday names in the card language.
    const dayName = (i) => new Date(2024, 0, 1 + i).toLocaleDateString(
      lang === "es" ? "es-ES" : "en-GB", { weekday: "long" });
    const agendaTimes = this._agendaTimes();
    const timeOptions = (value, allowOff) => {
      const options = [...agendaTimes];
      if (value && !options.includes(value)) options.push(value);
      options.sort();
      const off = allowOff
        ? `<option value="" ${value ? "" : "selected"}>${t.dayOff}</option>`
        : "";
      return off + options.map((time) =>
        `<option value="${this._esc(time)}" ${time === value ? "selected" : ""}>${this._esc(time)}</option>`
      ).join("");
    };
    const modeButtons = `
      <div class="auto-modes" role="group" aria-label="${t.autoBooking}">
        <button type="button" class="day ${draft.mode === "fixed" ? "selected" : ""}"
          data-auto-mode="fixed">${t.modeFixed}</button>
        <button type="button" class="day ${draft.mode === "per_day" ? "selected" : ""}"
          data-auto-mode="per_day">${t.modePerDay}</button>
      </div>`;
    const fixedHtml = `
      <label class="auto-field"><span>${t.fixedTime}</span>
        <select data-auto-field="time">${timeOptions(draft.time, false)}</select>
      </label>
      <div class="days auto-days">${keys.map((key, i) => `
        <button type="button" class="day ${draft.weekdays.includes(key) ? "selected" : ""}"
          data-auto-weekday="${key}" aria-pressed="${draft.weekdays.includes(key)}">${dayName(i).slice(0, 3)}</button>`).join("")}
      </div>`;
    const perDayHtml = `
      <div class="auto-hint">${t.perDayHint}</div>
      ${keys.map((key, i) => {
        const marked = draft.dayEnabled.includes(key);
        return `
      <div class="auto-field auto-day-row ${marked ? "" : "unmarked"}">
        <label class="auto-day-mark">
          <input type="checkbox" data-auto-day-enabled="${key}"
            ${marked ? "checked" : ""} aria-label="${t.bookDay}: ${dayName(i)}">
          <span>${dayName(i)}</span>
        </label>
        <select data-auto-day="${key}" ${marked ? "" : "disabled"}
          aria-label="${dayName(i)}">${timeOptions(draft.dayTimes[key], false)}</select>
      </div>`;
      }).join("")}`;
    const saving = this._busy.has("auto-save");
    return `
    <div class="auto-panel">
      ${modeButtons}
      ${draft.mode === "per_day" ? perDayHtml : fixedHtml}
      <div class="auto-section">${t.sundayCheck}</div>
      <div class="auto-modes" role="group" aria-label="${t.sundayCheck}">
        <button type="button" class="day ${draft.sundayMode === "auto" ? "selected" : ""}"
          data-auto-sunday="auto">${t.sundayAutoOpt}</button>
        <button type="button" class="day ${draft.sundayMode === "fixed" ? "selected" : ""}"
          data-auto-sunday="fixed">${t.sundayFixedOpt}</button>
      </div>
      ${draft.sundayMode === "fixed" ? `
      <label class="auto-field"><span>${t.fixedTime}</span>
        <input type="time" data-auto-field="sundayTime" value="${this._esc(draft.sundayTime)}">
      </label>
      <div class="auto-hint">${t.sundayFixedHint}</div>` : ""}
      ${this._autoError ? `<div class="auto-error">${this._esc(this._autoError)}</div>` : ""}
      <div class="auto-actions">
        <button type="button" class="action secondary" data-action="auto-cancel"
          ${saving ? "disabled" : ""}>${t.cancelEdit}</button>
        <button type="button" class="action" data-action="auto-save"
          ${saving ? "disabled" : ""}>${t.save}</button>
      </div>
    </div>`;
  }

  async _call(service, gymClass, confirm) {
    if (this._isPast(gymClass)) return;
    const key = `${gymClass.date}:${gymClass.id}`;
    if (this._busy.has(key)) return;
    this._busy.add(key);
    this._render();
    try {
      const resolved = this._account();
      const response = await this._hass.callService("wodbuster", service, {
        ...(resolved.status === "ok" && resolved.account.id
          ? { entry_id: resolved.account.id } : {}),
        class_id: gymClass.id,
        date: gymClass.date,
        // Stable identity: the class id token rotates on every
        // agenda load, so the service locates the class by
        // time + activity after refreshing.
        time: gymClass.time,
        activity: gymClass.activity,
        ...(confirm ? { confirm: true } : {}),
      }, undefined, true, true);
      const result = response && response.response;
      if (result && result.already_booked) {
        window.alert(this._t().alreadyBooked
          .replace("{time}", (result.booked && result.booked.time)
            || gymClass.time));
      } else if (result && result.moved_from && result.moved_from.length) {
        const t = this._t();
        window.alert(t.moved
          .replace("{from}", result.moved_from.map((m) => m.time).join(", "))
          .replace("{to}", result.booked.time));
      }
    } catch (err) {
      const message = String((err && err.message) || err);
      if (message.includes("confirmation_required")) {
        if (window.confirm(this._t().confirmLate)) {
          this._busy.delete(key);
          await this._call(service, gymClass, true);
          return;
        }
      } else if (message) {
        // Real state from the integration (for example booked in
        // both after a failed move, or full class keeping yours),
        // with Home Assistant's "Failed to call service ..." prefix
        // stripped so the concrete cause is what shows.
        const clean = message
          .replace(/^Failed to call service [^.]+\.[^.]*\.\s*/, "")
          .replace(/^confirmation_required:\s*/, "");
        const raw = /NoneType|expected a dictionary|Failed to process/
          .test(clean);
        window.alert(raw || !clean ? this._t().error : clean);
      } else {
        window.alert(this._t().error);
      }
    } finally {
      this._busy.delete(key);
      this._render();
    }
  }

  _sameDayBooking(gymClass) {
    const day = this._days().find((d) => d.date === gymClass.date);
    if (!day) return null;
    return day.classes.find(
      (c) => c.booked_by_me && String(c.id) !== String(gymClass.id)
        && !this._isPast(c)) || null;
  }

  _isPast(c) {
    if (c.state === "Finalizada") return true;
    const start = new Date(`${c.date}T${String(c.time || "00:00").slice(0, 5)}:00`);
    return !Number.isNaN(start.getTime()) && start <= new Date();
  }

  _onSlot(gymClass) {
    if (this._isPast(gymClass)) return;
    const t = this._t();
    if (gymClass.booked_by_me) {
      const question = gymClass.full
        ? t.confirmCancelFull
        : `${t.confirmCancel} ${gymClass.activity} ${gymClass.time}?`;
      if (window.confirm(question)) {
        this._call("cancel", gymClass, gymClass.full);
      }
    } else if (!gymClass.full && (gymClass.state === "Inscribible" || gymClass.state === "Cambiable")) {
      const other = this._sameDayBooking(gymClass);
      if (other) {
        const question = t.moveConfirm
          .replaceAll("{from}", other.time)
          .replace("{activity}", gymClass.activity)
          .replace("{to}", gymClass.time);
        if (window.confirm(question)) this._call("book", gymClass, true);
      } else if (window.confirm(`${t.confirmBook} ${gymClass.activity} ${gymClass.time}?`)) {
        this._call("book", gymClass, false);
      }
    }
  }

  // Arrows cycle through the attendees of the same class and wrap
  // around at both ends, so there is no dead end.
  _lightboxNav(step, focusAction) {
    const box = this._lightbox;
    if (!box || box.people.length < 2) return;
    box.index = (box.index + step + box.people.length) % box.people.length;
    this._render();
    if (focusAction) {
      const btn = this.shadowRoot.querySelector(`[data-action="${focusAction}"]`);
      if (btn) btn.focus();
    }
  }

  _esc(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  _render() {
    if (!this.shadowRoot) return;
    const t = this._t();
    const days = this._days();
    const today = new Date();
    const todayIso = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}-${String(today.getDate()).padStart(2, "0")}`;
    if (this._userSelectedDate && !days.some((d) => d.date === this._userSelectedDate)) {
      this._userSelectedDate = null; // picked day left the agenda (week rollover)
    }
    // Without a hand-picked day the card follows today on every
    // render, so a dashboard left open overnight, or one that first
    // rendered with only part of the week loaded, never stays stuck
    // on Monday. A hand-picked day survives refreshes.
    this._selectedDate = this._userSelectedDate || wbDefaultDate(days, todayIso);
    const selected = days.find((d) => d.date === this._selectedDate);
    const showAttendees = this._config.show_attendees !== false;
    const auto = this._config.show_auto_toggle === false ? null : this._autoSwitch();
    const autoRow = auto ? `
      <div class="auto-wrap">
      <div class="auto">
        <div class="auto-text"><span class="auto-label">${t.autoBooking}${wbAutoSummary(auto, wbLang(this._hass), t) ? ` · ${this._esc(wbAutoSummary(auto, wbLang(this._hass), t))}` : ""}</span>
        <span class="auto-hint">${this._autoSaved && !this._autoEdit ? t.saved : t.autoHint}</span></div>
        <button type="button" class="action secondary auto-configure"
          data-action="auto-configure" aria-expanded="${Boolean(this._autoEdit)}">${t.configure}</button>
        <button class="toggle ${auto.on ? "on" : ""}" data-action="auto-toggle"
          role="switch" aria-checked="${auto.on}" aria-label="${t.autoBooking}"
          ${this._busy.has("auto") ? "disabled" : ""}><span class="knob"></span></button>
      </div>
      ${this._autoPanelHtml(t)}
      </div>` : "";
    const lang = wbLang(this._hass);
    const dayLabel = (iso) => {
      const d = new Date(`${iso}T12:00:00`);
      return d.toLocaleDateString(lang === "es" ? "es-ES" : "en-GB",
        { weekday: "short", day: "numeric" });
    };
    // Header: gym label instead of a generic WodBuster title,
    // unless the user set their own title (the old default
    // "WodBuster" in stored YAML counts as no title). Below it,
    // the plan line with only what WodBuster actually returns.
    const gymName = this._gymName(days);
    const customTitle = this._config.title && this._config.title !== "WodBuster"
      ? this._config.title : null;
    const title = customTitle || gymName || t.title;
    const plan = this._plan();
    const fmtDate = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString(
      lang === "es" ? "es-ES" : "en-GB",
      { day: "numeric", month: "short", year: "numeric" });
    let planLine = "";
    if (plan) {
      const bits = [];
      if (plan.plan_name) bits.push(this._esc(plan.plan_name));
      if (plan.credits != null && plan.credits > 0) {
        bits.push(this._esc(plan.expires
          ? t.planCreditsUntil.replace("{n}", plan.credits).replace("{date}", fmtDate(plan.expires))
          : t.planCredits.replace("{n}", plan.credits)));
      } else if (plan.expires) {
        bits.push(this._esc(t.planUntil.replace("{date}", fmtDate(plan.expires))));
      }
      if (plan.next_payment) {
        bits.push(this._esc(t.planNextPayment.replace("{date}", fmtDate(plan.next_payment))));
      }
      if (plan.direct_debit) bits.push(t.planDirectDebit);
      if (plan.courtesy_days) {
        bits.push(this._esc(t.planCourtesy.replace("{n}", plan.courtesy_days)));
      }
      if (bits.length) planLine = `<div class="plan">${bits.join(" · ")}</div>`;
    }
    let body = "";
    let hourTabs = "";
    const resolved = this._account();
    if (resolved.status === "ambiguous" || resolved.status === "missing") {
      body = `<div class="empty">${resolved.status === "ambiguous"
        ? t.chooseAccount : t.accountMissing}</div>`
        + (resolved.accounts.length
          ? `<div class="empty">${resolved.accounts
              .map((a) => this._esc(a.label)).join("<br>")}</div>` : "");
    } else if (!days.length) {
      body = `<div class="empty">${t.noAgenda}</div>`;
    } else if (!selected || !selected.published) {
      body = `<div class="empty">${t.notPublished}</div>`;
    } else if (!selected.classes.length) {
      body = `<div class="empty">${t.noClasses}</div>`;
    } else {
      // Hour tabs: one hour at a time instead of the whole day
      // stacked. Opening hour per wbDefaultTime; a hand-picked
      // hour for that date survives refreshes.
      const times = [...new Set(selected.classes.map((c) => c.time))];
      const nowTime = `${String(today.getHours()).padStart(2, "0")}:${String(today.getMinutes()).padStart(2, "0")}`;
      const autoTime = (() => {
        if (!auto) return null;
        if (auto.mode === "per_day" && auto.dayTimes && selected.date) {
          const keys = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"];
          const key = keys[new Date(selected.date + "T12:00:00").getDay()];
          if (Array.isArray(auto.dayEnabled)
              && !auto.dayEnabled.includes(key)) return null;
          const value = auto.dayTimes[key];
          return value ? String(value).slice(0, 5) : null;
        }
        return auto.time ? String(auto.time).slice(0, 5) : null;
      })();
      let selectedTime = this._userSelectedTime[selected.date];
      if (!times.includes(selectedTime)) {
        selectedTime = wbDefaultTime(
          selected.classes, selected.date === todayIso, nowTime, autoTime);
      }
      this._selectedTime = selectedTime;
      hourTabs = `<div class="days hours">${times.map((time) => {
        const atHour = selected.classes.filter((c) => c.time === time);
        const booked = atHour.some((c) => c.booked_by_me);
        const past = atHour.every((c) => this._isPast(c));
        return `<button class="day hour ${time === selectedTime ? "selected" : ""} ${past ? "past" : ""}" data-time="${this._esc(time)}">${this._esc(time)}${booked ? " ●" : ""}</button>`;
      }).join("")}</div>`;
      body = selected.classes
        .filter((c) => c.time === selectedTime)
        .map((c) => this._classHtml(c, t, showAttendees, selected.waitlistAutoBook)).join("");
    }
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; }
        ha-card { padding: 12px; }
        .title { font-size: 1.1em; font-weight: 600; color: var(--primary-text-color); margin-bottom: 2px; }
        .plan { color: var(--secondary-text-color); font-size: .9em; margin-bottom: 8px; }
        .hours { padding-bottom: 10px; }
        .days { display: flex; flex-wrap: wrap; gap: 6px; padding-bottom: 8px; }
        .day { border: 1px solid var(--divider-color); background: var(--card-background-color);
               color: var(--primary-text-color); border-radius: 10px; padding: 6px 10px;
               cursor: pointer; white-space: nowrap; text-transform: capitalize; }
        .day.selected { background: var(--primary-color); color: var(--text-primary-color, #fff);
                        border-color: var(--primary-color); font-weight: 700; }
        .day.today { outline: 2px solid var(--accent-color, var(--primary-color)); }
        .class { border: 1px solid var(--divider-color); border-radius: 14px;
                 padding: 10px; margin-bottom: 10px; }
        .class.booked { border-color: var(--primary-color); }
        .class.past { opacity: .55; }
        .day.past { opacity: .55; }
        .head { display: flex; justify-content: space-between; align-items: baseline; }
        .activity { font-size: 1.25em; font-weight: 800; letter-spacing: .02em;
                    color: var(--primary-text-color); text-transform: uppercase; }
        .time { font-size: 1.25em; font-weight: 800; color: var(--primary-text-color); }
        .grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; margin: 10px 0; }
        .slot { aspect-ratio: 1; border-radius: 8px; overflow: hidden; position: relative;
                background: var(--secondary-background-color); }
        .slot img { width: 100%; height: 100%; object-fit: cover; display: block; }
        .slot .initials { display: flex; align-items: center; justify-content: center;
                          height: 100%; font-weight: 700; color: var(--secondary-text-color); }
        .slot.free { cursor: pointer; border: 1px dashed var(--divider-color); }
        .slot.free:hover { border-color: var(--primary-color); }
        .slot.free::after { content: "+"; position: absolute; inset: 0; display: flex;
                            align-items: center; justify-content: center;
                            color: var(--secondary-text-color); font-size: 1.2em; }
        .foot { display: flex; justify-content: space-between; align-items: center;
                color: var(--secondary-text-color); }
        .status.booked { color: var(--primary-color); font-weight: 700; }
        button.action { background: var(--primary-color); color: var(--text-primary-color, #fff);
                        border: none; border-radius: 10px; padding: 8px 14px; cursor: pointer;
                        font-weight: 600; }
        button.action.secondary { background: transparent; color: var(--primary-color);
                                  border: 1px solid var(--primary-color); }
        button.action:disabled { opacity: .5; cursor: wait; }
        .empty { color: var(--secondary-text-color); padding: 12px 0; }
        .auto-wrap { border: 1px solid var(--divider-color); border-radius: 14px;
                     padding: 10px; margin-bottom: 10px; }
        .auto { display: flex; justify-content: space-between; align-items: center;
                gap: 10px; flex-wrap: wrap; }
        .auto-text { display: flex; flex-direction: column; gap: 2px; flex: 1 1 180px; }
        .auto-configure { flex: none; }
        .auto-panel { display: flex; flex-direction: column; gap: 8px;
                      margin-top: 10px; padding-top: 10px;
                      border-top: 1px solid var(--divider-color); }
        .auto-modes { display: flex; flex-wrap: wrap; gap: 6px; }
        .auto-days { padding-bottom: 0; }
        .auto-field { display: flex; justify-content: space-between;
                      align-items: center; gap: 12px; text-transform: capitalize;
                      color: var(--primary-text-color); }
        .auto-field select, .auto-field input[type="time"] {
          min-width: 120px; padding: 8px; border-radius: 8px;
          border: 1px solid var(--divider-color);
          background: var(--card-background-color);
          color: var(--primary-text-color); font: inherit; }
        .auto-day-mark { display: flex; align-items: center; gap: 8px;
                         cursor: pointer; text-transform: capitalize; }
        .auto-day-mark input[type="checkbox"] { width: 20px; height: 20px;
                         accent-color: var(--primary-color); cursor: pointer; }
        .auto-day-row.unmarked { opacity: .55; }
        .auto-field select:disabled { cursor: not-allowed; }
        .auto-section { font-weight: 700; color: var(--primary-text-color);
                        margin-top: 4px; }
        .auto-error { color: var(--error-color, #db4437); font-weight: 600; }
        .auto-actions { display: flex; justify-content: flex-end; gap: 8px;
                        margin-top: 4px; }
        .auto-label { font-weight: 700; color: var(--primary-text-color); }
        .auto-hint { color: var(--secondary-text-color); font-size: .85em; }
        .toggle { flex: none; width: 52px; height: 30px; border-radius: 15px;
                  border: 1px solid var(--divider-color); cursor: pointer; position: relative;
                  background: var(--secondary-background-color); padding: 0; }
        .toggle .knob { position: absolute; top: 3px; left: 3px; width: 22px; height: 22px;
                        border-radius: 50%; background: var(--secondary-text-color);
                        transition: left .15s ease, background .15s ease; }
        .toggle.on { background: var(--primary-color); border-color: var(--primary-color); }
        .toggle.on .knob { left: 25px; background: var(--text-primary-color, #fff); }
        .toggle:disabled { opacity: .5; cursor: wait; }
        button.slot.attendee { border: none; padding: 0; cursor: zoom-in; font: inherit; }
        button.slot.attendee:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
        .lightbox { position: fixed; inset: 0; z-index: 999; display: flex;
                    align-items: center; justify-content: center;
                    background: rgba(0, 0, 0, .72); padding: 20px; box-sizing: border-box; }
        .lightbox-figure { margin: 0; max-width: min(92vw, 520px); text-align: center; }
        .lightbox-figure img { max-width: 100%; max-height: 78vh; border-radius: 16px;
                               display: block; margin: 0 auto; object-fit: contain; }
        .lightbox-initials { width: min(70vw, 320px); aspect-ratio: 1; margin: 0 auto;
                             border-radius: 16px; display: flex; align-items: center;
                             justify-content: center; font-size: 5em; font-weight: 800;
                             background: var(--card-background-color);
                             color: var(--primary-text-color); }
        .lightbox-name { color: #fff; font-size: 1.3em; font-weight: 700; margin-top: 14px; }
        .lightbox-close { position: absolute; top: 14px; right: 14px; width: 44px; height: 44px;
                          border-radius: 50%; border: none; cursor: pointer; font-size: 1.3em;
                          background: rgba(255, 255, 255, .16); color: #fff; }
        .lightbox-nav { position: absolute; top: 50%; transform: translateY(-50%);
                        width: 48px; height: 48px; border-radius: 50%; border: none;
                        cursor: pointer; font-size: 1.8em; line-height: 1;
                        background: rgba(255, 255, 255, .16); color: #fff; }
        .lightbox-prev { left: 14px; }
        .lightbox-next { right: 14px; }
        .lightbox-count { color: rgba(255, 255, 255, .8); margin-top: 6px; font-size: .95em; }
        .head-right { display: flex; align-items: baseline; gap: 10px; }
        .places { color: var(--secondary-text-color); font-weight: 600; white-space: nowrap; }
      </style>
      <ha-card>
        <div class="title">${this._esc(title)}</div>
        ${planLine}
        ${autoRow}
        <div class="days">
          ${days.map((d) => `<button class="day ${d.date === this._selectedDate ? "selected" : ""} ${d.date === todayIso ? "today" : ""} ${d.date < todayIso ? "past" : ""}" data-date="${this._esc(d.date)}">${this._esc(dayLabel(d.date))}</button>`).join("")}
        </div>
        ${hourTabs}
        ${body}
      </ha-card>
      ${this._lightbox ? (() => {
        const person = this._lightbox.people[this._lightbox.index];
        const many = this._lightbox.people.length > 1;
        return `
      <div class="lightbox" data-action="lightbox-close" role="dialog" aria-modal="true" aria-label="${this._esc(person.name)}">
        <button type="button" class="lightbox-close" data-action="lightbox-close" aria-label="${t.close}">✕</button>
        ${many ? `<button type="button" class="lightbox-nav lightbox-prev" data-action="lightbox-prev" aria-label="${t.prevPhoto}">‹</button>
        <button type="button" class="lightbox-nav lightbox-next" data-action="lightbox-next" aria-label="${t.nextPhoto}">›</button>` : ""}
        <figure class="lightbox-figure">
          ${person.photo
            ? `<img src="${this._esc(person.photo)}" alt="${this._esc(person.name)}">`
            : `<div class="lightbox-initials">${this._esc(person.name.split(/\s+/).map((w) => w[0]).slice(0, 2).join("").toUpperCase())}</div>`}
          <figcaption class="lightbox-name">${this._esc(person.name)}</figcaption>
          ${many ? `<div class="lightbox-count">${this._lightbox.index + 1}/${this._lightbox.people.length}</div>` : ""}
        </figure>
      </div>`;
      })() : ""}`;
    this.shadowRoot.querySelectorAll(".day:not(.hour)").forEach((el) => {
      el.addEventListener("click", () => {
        this._userSelectedDate = el.dataset.date;
        this._selectedDate = el.dataset.date;
        this._render();
      });
    });
    this.shadowRoot.querySelectorAll(".hour").forEach((el) => {
      el.addEventListener("click", () => {
        if (this._selectedDate) {
          this._userSelectedTime[this._selectedDate] = el.dataset.time;
        }
        this._render();
      });
    });
    // Panel controls update the draft; selects do not re-render,
    // so an agenda refresh cannot close the panel or lose edits.
    this.shadowRoot.querySelectorAll("[data-auto-mode]").forEach((el) => {
      el.addEventListener("click", () => {
        if (this._autoEdit) this._autoEdit.mode = el.dataset.autoMode;
        this._render();
      });
    });
    this.shadowRoot.querySelectorAll("[data-auto-sunday]").forEach((el) => {
      el.addEventListener("click", () => {
        if (this._autoEdit) this._autoEdit.sundayMode = el.dataset.autoSunday;
        this._render();
      });
    });
    this.shadowRoot.querySelectorAll("[data-auto-weekday]").forEach((el) => {
      el.addEventListener("click", () => {
        const draft = this._autoEdit;
        if (!draft) return;
        const key = el.dataset.autoWeekday;
        draft.weekdays = draft.weekdays.includes(key)
          ? draft.weekdays.filter((day) => day !== key)
          : [...draft.weekdays, key];
        this._render();
      });
    });
    this.shadowRoot.querySelectorAll("[data-auto-day-enabled]").forEach((el) => {
      el.addEventListener("change", () => {
        const draft = this._autoEdit;
        if (!draft) return;
        const key = el.dataset.autoDayEnabled;
        draft.dayEnabled = el.checked
          ? [...draft.dayEnabled, key]
          : draft.dayEnabled.filter((day) => day !== key);
        this._render();
      });
    });
    this.shadowRoot.querySelectorAll("[data-auto-day]").forEach((el) => {
      el.addEventListener("change", () => {
        if (this._autoEdit) {
          this._autoEdit.dayTimes[el.dataset.autoDay] = el.value;
        }
      });
    });
    this.shadowRoot.querySelectorAll("[data-auto-field]").forEach((el) => {
      el.addEventListener("change", () => {
        if (this._autoEdit) this._autoEdit[el.dataset.autoField] = el.value;
      });
    });
    this.shadowRoot.querySelectorAll("[data-action]").forEach((el) => {
      el.addEventListener("click", (ev) => {
        const action = el.dataset.action;
        if (action === "lightbox-prev" || action === "lightbox-next") {
          ev.stopPropagation();
          this._lightboxNav(action === "lightbox-prev" ? -1 : 1, action);
          return;
        }
        if (action === "auto-toggle") { this._toggleAuto(); return; }
        if (action === "auto-configure") {
          if (this._autoEdit) this._closeAutoEdit();
          else this._openAutoEdit();
          return;
        }
        if (action === "auto-cancel") { this._closeAutoEdit(); return; }
        if (action === "auto-save") { this._saveAutoEdit(); return; }
        if (action === "lightbox-close") {
          this._lightbox = null;
          this._render();
          return;
        }
        if (action === "attendee") {
          const gymClass = this._findClass(el.dataset.date, el.dataset.classId);
          const people = gymClass
            ? (gymClass.attendees || []).filter((a) => a && (a.photo || a.name))
                .map((a) => ({ name: a.name || "", photo: a.photo || null }))
            : [];
          const tappedIndex = Number(el.dataset.attendeeIndex);
          const tapped = gymClass && (gymClass.attendees || [])[tappedIndex];
          const index = tapped && (tapped.photo || tapped.name)
            ? (gymClass.attendees || []).slice(0, tappedIndex)
                .filter((a) => a && (a.photo || a.name)).length
            : -1;
          if (index >= 0) {
            this._lightbox = { people, index };
            this._render();
            const close = this.shadowRoot.querySelector(".lightbox-close");
            if (close) close.focus();
          }
          return;
        }
        const gymClass = this._findClass(el.dataset.date, el.dataset.classId);
        if (!gymClass) return;
        if (action === "slot") this._onSlot(gymClass);
        else if (action === "waitlist_join") {
          const other = this._sameDayBooking(gymClass);
          if (!other || window.confirm(
            this._t().waitlistKeep.replace("{from}", other.time))) {
            this._call("waitlist_join", gymClass, false);
          }
        }
        else if (action === "waitlist_leave") this._call("waitlist_leave", gymClass, false);
        else if (action === "cancel") this._onSlot(gymClass);
        else if (action === "book") this._onSlot(gymClass);
      });
    });
  }

  _findClass(date, classId) {
    for (const day of this._days()) {
      if (day.date !== date) continue;
      const found = day.classes.find((c) => String(c.id) === String(classId));
      if (found) return found;
    }
    return null;
  }

  _classHtml(c, t, showAttendees, waitlistAutoBook) {
    const past = this._isPast(c);
    const attendees = showAttendees ? (c.attendees || []) : [];
    const slots = [];
    for (let i = 0; i < c.capacity; i += 1) {
      const person = attendees[i];
      if (i < c.booked) {
        if (person && (person.photo || person.name)) {
          // Tapping an attendee opens the enlarged photo with
          // their name; free slots keep their booking tap.
          const label = this._esc(t.viewPhoto.replace("{name}", person.name || ""));
          const inner = person.photo
            ? `<img src="${this._esc(person.photo)}" alt="${this._esc(person.name)}" loading="lazy">`
            : `<div class="initials">${this._esc(person.name.split(/\s+/).map((w) => w[0]).slice(0, 2).join("").toUpperCase())}</div>`;
          slots.push(`<button type="button" class="slot attendee" title="${this._esc(person.name)}" aria-label="${label}" data-action="attendee" data-date="${this._esc(c.date)}" data-class-id="${this._esc(c.id)}" data-attendee-index="${i}">${inner}</button>`);
        } else {
          slots.push(`<div class="slot"><div class="initials">•</div></div>`);
        }
      } else {
        if (past) {
          slots.push(`<div class="slot empty"></div>`);
        } else {
          const clickable = (c.state === "Inscribible" || c.state === "Cambiable") && !c.booked_by_me;
          slots.push(`<div class="slot free" ${clickable ? `data-action="slot" data-date="${this._esc(c.date)}" data-class-id="${this._esc(c.id)}"` : ""}></div>`);
        }
      }
    }
    let status = "";
    let button = "";
    const busy = this._busy.has(`${c.date}:${c.id}`);
    if (past) {
      status = c.booked_by_me
        ? `<span class="status booked">${t.booked}</span> · ${t.finished}`
        : t.finished;
    } else if (c.booked_by_me) {
      status = `<span class="status booked">${t.booked}</span>`;
      button = `<button class="action secondary" data-action="cancel" data-date="${this._esc(c.date)}" data-class-id="${this._esc(c.id)}" ${busy ? "disabled" : ""}>${t.cancel}</button>`;
    } else if (c.waiting) {
      status = waitlistAutoBook === false ? t.waiting : t.waitingAuto;
      button = `<button class="action secondary" data-action="waitlist_leave" data-date="${this._esc(c.date)}" data-class-id="${this._esc(c.id)}" ${busy ? "disabled" : ""}>${t.leaveWaitlist}</button>`;
    } else if (c.full || c.state === "Avisable") {
      status = t.full;
      button = `<button class="action" data-action="waitlist_join" data-date="${this._esc(c.date)}" data-class-id="${this._esc(c.id)}" ${busy ? "disabled" : ""}>${t.notifyMe}</button>`;
    } else if (c.state === "Inscribible" || c.state === "Cambiable") {
      // "Cambiable": already booked at another hour that day, so
      // this class is a move target. With no other booking that
      // day it is a plain booking. Either way _onSlot confirms
      // with both hours; the service cancels first (WodBuster
      // rejects a second booking that day), books the new class
      // at once and re-books the previous one if that fails.
      const other = this._sameDayBooking(c);
      status = `${this._esc(c.free)} ${t.free}`;
      button = `<button class="action" data-action="book" data-date="${this._esc(c.date)}" data-class-id="${this._esc(c.id)}" ${busy ? "disabled" : ""}>${other ? t.moveTo : t.book}</button>`;
    } else if (c.state) {
      // Unknown future state with free spots: say so plainly
      // instead of silently offering no action.
      status = this._esc(t.unknownState.replace("{state}", c.state));
    } else {
      status = "";
    }
    const names = showAttendees && attendees.length
      ? `<div class="foot"><span>${t.attendees}: ${attendees.map((a) => this._esc(a.name)).join(", ")}</span></div>`
      : "";
    return `
      <div class="class ${c.booked_by_me ? "booked" : ""} ${past ? "past" : ""}">
        <div class="head"><span class="activity">${this._esc(c.activity)}</span><span class="head-right">${c.capacity ? `<span class="places">${this._esc(t.places.replace("{booked}", c.booked).replace("{capacity}", c.capacity))}</span>` : ""}<span class="time">${this._esc(c.time)}</span></span></div>
        <div class="grid">${slots.join("")}</div>
        ${names}
        <div class="foot"><span>${status}</span>${button}</div>
      </div>`;
  }
}

// Visual editor: everything the card supports is set here, with
// clear labels, so nobody has to touch YAML. Unknown stored keys
// are preserved; picking an account drops a legacy entities:
// filter, which the account pick replaces.
class WodBusterCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._accountsSignature = null;
  }

  setConfig(config) {
    this._config = config || {};
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    // Re-render only when the account list changes, so typing a
    // title is never clobbered by a state refresh.
    const signature = wbAccounts(hass.states)
      .map((a) => `${a.id}:${a.label}`).join("|");
    if (signature !== this._accountsSignature) {
      this._accountsSignature = signature;
      this._render();
    }
  }

  _changed(patch) {
    this._config = { ...this._config, ...patch };
    for (const key of Object.keys(this._config)) {
      if (this._config[key] === undefined) delete this._config[key];
    }
    this.dispatchEvent(new CustomEvent("config-changed", {
      detail: { config: this._config }, bubbles: true, composed: true,
    }));
  }

  _esc(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  _render() {
    if (!this.shadowRoot) return;
    const t = WB_I18N[wbLang(this._hass)];
    const accounts = this._hass ? wbAccounts(this._hass.states) : [];
    const picked = this._config.account || "";
    const accountOptions = [
      `<option value="" ${picked ? "" : "selected"}>${t.editorAccountAuto}</option>`,
      ...accounts.map((a) =>
        `<option value="${this._esc(a.id)}" ${a.id === picked ? "selected" : ""}>${this._esc(a.label)}</option>`),
    ].join("");
    this.shadowRoot.innerHTML = `
      <style>
        .row { display: flex; flex-direction: column; gap: 4px; margin-bottom: 14px; }
        label { color: var(--primary-text-color); font-weight: 600; }
        .hint { color: var(--secondary-text-color); font-size: .85em; }
        input[type="text"], select { padding: 8px; border-radius: 8px;
          border: 1px solid var(--divider-color);
          background: var(--card-background-color);
          color: var(--primary-text-color); font: inherit; }
        .check { flex-direction: row; align-items: flex-start; gap: 8px; }
        .check input { width: 20px; height: 20px; margin-top: 2px;
          accent-color: var(--primary-color); cursor: pointer; }
        .check .texts { display: flex; flex-direction: column; gap: 2px; }
      </style>
      <div class="row">
        <label for="account">${t.editorAccount}</label>
        <select id="account">${accountOptions}</select>
        <span class="hint">${t.editorAccountHint}</span>
      </div>
      <div class="row">
        <label for="title">${t.editorTitle}</label>
        <input id="title" type="text" value="${this._esc(this._config.title || "")}">
        <span class="hint">${t.editorTitleHint}</span>
      </div>
      <div class="row check">
        <input id="attendees" type="checkbox" ${this._config.show_attendees !== false ? "checked" : ""}>
        <span class="texts"><label for="attendees">${t.editorShowAttendees}</label>
        <span class="hint">${t.editorShowAttendeesHint}</span></span>
      </div>
      <div class="row check">
        <input id="auto" type="checkbox" ${this._config.show_auto_toggle !== false ? "checked" : ""}>
        <span class="texts"><label for="auto">${t.editorShowAuto}</label>
        <span class="hint">${t.editorShowAutoHint}</span></span>
      </div>`;
    this.shadowRoot.querySelector("#account")
      .addEventListener("change", (ev) => {
        if (ev.target.value) {
          this._changed({ account: ev.target.value, entities: undefined });
        } else {
          this._changed({ account: undefined });
        }
      });
    this.shadowRoot.querySelector("#title")
      .addEventListener("change", (ev) => {
        this._changed({ title: ev.target.value || undefined });
      });
    this.shadowRoot.querySelector("#attendees")
      .addEventListener("change", (ev) => {
        this._changed({ show_attendees: ev.target.checked });
      });
    this.shadowRoot.querySelector("#auto")
      .addEventListener("change", (ev) => {
        this._changed({ show_auto_toggle: ev.target.checked });
      });
  }
}

if (!customElements.get("wodbuster-card")) {
  customElements.define("wodbuster-card", WodBusterCard);
}
if (!customElements.get("wodbuster-card-editor")) {
  customElements.define("wodbuster-card-editor", WodBusterCardEditor);
}
window.customCards = window.customCards || [];
window.customCards.push({
  type: "wodbuster-card",
  name: "WodBuster",
  description: "Week agenda with attendees, booking and waiting list / Agenda semanal con apuntados, reserva y lista de espera",
  preview: false,
});
