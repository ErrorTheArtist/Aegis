import { system } from "@minecraft/server";

const wait = (ticks) => new Promise((resolve) => system.runTimeout(resolve, ticks));

export async function showForm(player, form, tries = 60) {
  for (let i = 0; ; i++) {
    let r;
    try {
      r = await form.show(player);
    } catch {
      return { canceled: true };
    }
    if (!r.canceled || r.cancelationReason !== "UserBusy" || i >= tries) return r;
    await wait(10);
  }
}
