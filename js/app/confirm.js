// A confirmation dialog in the page (docs/ui-design.md, U35): the About dialog's look, a title
// band with its close button, one paragraph, Cancel and the action. Never the browser's own
// confirm(), which blocks the page. Cancel has the focus, so Enter does not clear by accident.

import { t } from "../l10n/l10n.js";
import { el, icon, setTip } from "../ui/components.js";

/**
 * Ask before an action that cannot be undone.
 * @param {{ title: string; text: string; action: string }} keys message keys
 * @returns {Promise<boolean>} true if the reader chose the action
 */
export function confirmAction(keys) {
  return new Promise((resolve) => {
    let chosen = false;
    const close = el("button", { class: "btn icon-only dialog-close", type: "button" }, [icon("close")]);
    setTip(close, t("confirm.cancel"));
    const cancel = el("button", { class: "btn tonal", type: "button" }, [t("confirm.cancel")]);
    const ok = el("button", { class: "btn filled", type: "button" }, [t(keys.action)]);
    const dialog = /** @type {HTMLDialogElement} */ (
      el("dialog", { class: "confirm", "aria-labelledby": "confirmTitle" }, [
        el("div", { class: "dialog-head" }, [el("h2", { class: "dialog-title", id: "confirmTitle", text: t(keys.title) }), close]),
        el("div", { class: "dialog-body" }, [el("p", { text: t(keys.text) }), el("div", { class: "dialog-actions" }, [cancel, ok])]),
      ])
    );
    close.addEventListener("click", () => dialog.close());
    cancel.addEventListener("click", () => dialog.close());
    ok.addEventListener("click", () => {
      chosen = true;
      dialog.close();
    });
    // a press and release both on the dimmed backdrop cancel, as in About
    let pressedOut = false;
    dialog.onpointerdown = (e) => {
      pressedOut = e.target === dialog;
    };
    dialog.onclick = (e) => {
      if (pressedOut && e.target === dialog) dialog.close();
      pressedOut = false;
    };
    dialog.addEventListener("close", () => {
      dialog.remove();
      resolve(chosen);
    });
    document.body.append(dialog);
    dialog.showModal();
    cancel.focus();
  });
}
