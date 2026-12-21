export const FormCancelationReason = { UserBusy: "UserBusy", UserClosed: "UserClosed" };
export const answers = [];
export const shown = [];

class Form {
  constructor(kind) {
    this.kind = kind;
    this._title = "";
    this._body = "";
    this.buttons = [];
    this.fields = [];
  }
  title(t) {
    this._title = String(t);
    return this;
  }
  body(t) {
    this._body = String(t);
    return this;
  }
  header(t) {
    this.fields.push({ type: "header", label: String(t) });
    return this;
  }
  label(t) {
    this.fields.push({ type: "label", label: String(t) });
    return this;
  }
  divider() {
    this.fields.push({ type: "divider" });
    return this;
  }
  async show(player) {
    shown.push({ player: player.name, form: this });
    const i = answers.findIndex((a) => !a.player || a.player === player.name);
    if (i < 0) return { canceled: true, cancelationReason: FormCancelationReason.UserClosed };
    const [a] = answers.splice(i, 1);
    const r = typeof a.reply === "function" ? a.reply(this) : a.reply;
    return { canceled: false, ...r };
  }
}

export class ActionFormData extends Form {
  constructor() {
    super("action");
  }
  button(text, icon) {
    this.buttons.push({ text: String(text), icon });
    return this;
  }
}

export class ModalFormData extends Form {
  constructor() {
    super("modal");
  }
  dropdown(label, items, opts = {}) {
    if (!Array.isArray(items) || !items.length) throw new Error(`dropdown ${label} has no items`);
    this.fields.push({ type: "dropdown", label: String(label), items, value: opts.defaultValueIndex ?? 0 });
    return this;
  }
  slider(label, min, max, opts = {}) {
    if (!(max > min)) throw new Error(`slider ${label} range ${min}..${max}`);
    const v = opts.defaultValue ?? min;
    if (v < min || v > max) throw new Error(`slider ${label} default ${v} outside ${min}..${max}`);
    this.fields.push({ type: "slider", label: String(label), min, max, value: v, step: opts.valueStep ?? 1 });
    return this;
  }
  toggle(label, opts = {}) {
    this.fields.push({ type: "toggle", label: String(label), value: !!opts.defaultValue });
    return this;
  }
  textField(label, placeholder, opts = {}) {
    this.fields.push({ type: "text", label: String(label), value: opts.defaultValue ?? "" });
    return this;
  }
  submitButton(t) {
    this._submit = t;
    return this;
  }
}
