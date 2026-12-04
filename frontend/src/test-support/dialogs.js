// JSDOM does not implement native dialog methods. Keep this test-only shim
// out of production; real browsers retain their native modal/focus behavior.
export function installDialogSupport(window) {
  const prototype = window.HTMLDialogElement.prototype;
  prototype.showModal = function () { this.open = true; };
  prototype.close = function () {
    this.open = false;
    this.dispatchEvent(new window.Event('close'));
  };
}
