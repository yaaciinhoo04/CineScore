(() => {
  const o = OPTIONS, root = document.documentElement;
  const saved = () => { try { return localStorage.getItem("cs-theme"); } catch (e) { return null; } };
  if (!root.dataset.theme) root.dataset.theme = saved() === "light" ? "light" : "dark";
  let button = document.getElementById("cs-theme");
  if (!button) {
    button = document.createElement("button");
    button.id = "cs-theme";
    button.type = "button";
    button.append(document.createElement("span"));
    document.body.append(button);
  }
  button.title = o.label;
  button.setAttribute("aria-label", o.label);
  button.classList.toggle("rtl", o.rtl);
  button.onclick = () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    const apply = () => {
      root.dataset.theme = next;
      try { localStorage.setItem("cs-theme", next); } catch (e) {}
    };
    if (!document.startViewTransition || matchMedia("(prefers-reduced-motion: reduce)").matches) return apply();
    const box = button.getBoundingClientRect(), x = box.left + box.width / 2, y = box.top + box.height / 2;
    const radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
    const closed = `circle(0px at ${x}px ${y}px)`, open = `circle(${radius}px at ${x}px ${y}px)`;
    const toDay = next === "light";
    root.classList.toggle("cs-shrink", toDay);
    // to day: the night screen shrinks into the button. To night: it grows out of it.
    document.startViewTransition(apply).ready.then(() => root.animate(
      { clipPath: toDay ? [open, closed] : [closed, open] },
      { duration: 750, easing: "cubic-bezier(.65,0,.35,1)", fill: "forwards",
        pseudoElement: `::view-transition-${toDay ? "old" : "new"}(root)` }));
  };
})();
