export const FormCancelationReason = { UserBusy: "UserBusy", UserClosed: "UserClosed" };
export const forms = [];
export const answers = [];

export class ActionFormData {
  constructor() {
    this.items = [];
    this.buttons = [];
  }
  title(t) {
    this.heading = String(t);
    return this;
  }
  body(t) {
    this.words = String(t);
    return this;
  }
  button(text, icon) {
    if (typeof text !== "string" || !text) throw new Error("a button needs text");
    const b = { kind: "button", text, icon };
    this.items.push(b);
    this.buttons.push(b);
    return this;
  }
  label(text) {
    if (typeof text !== "string" || !text) throw new Error("a label needs text");
    this.items.push({ kind: "label", text });
    return this;
  }
  async show(player) {
    forms.push({ player, form: this });
    let pick = answers.shift();
    if (typeof pick?.then === "function") pick = await pick;
    if (pick === undefined) return { canceled: true, cancelationReason: FormCancelationReason.UserClosed };
    if (pick === "busy") return { canceled: true, cancelationReason: FormCancelationReason.UserBusy };
    if (Number.isInteger(pick)) return { canceled: false, selection: pick };
    const i = this.buttons.findIndex((b) => pick.test(b.text.replace(/\u00a7./g, "")));
    if (i < 0) throw new Error(`no button ${pick} in ${this.heading}`);
    return { canceled: false, selection: i };
  }
}
