// Use only app-approved, same-origin assets. Call the returned function on unmount.
export function mountEmoji(slot, file) {
  if (!/^[0-9]{1,20}\.(json|webm|webp|png)$/.test(file)) throw Error("Invalid emoji filename");
  const url = new URL("./emoji/" + file, import.meta.url).href;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let player, video, disposed = false, visible = false;
  const cancel = new AbortController();
  const timer = setTimeout(fail, 12000);
  function fail() {
    if (disposed) return;
    dispose();
    slot.dataset.state = "error";
  }
  function ready() {
    if (disposed) return;
    clearTimeout(timer);
    slot.dataset.state = "loaded";
    sync();
  }
  function sync() {
    if (disposed || slot.dataset.state !== "loaded") return;
    const run = visible && !document.hidden && !reduced.matches;
    if (player) run ? player.play() : player.pause();
    if (video) {
      if (!run) video.pause();
      else video.play().catch(err => {
        if (!disposed && err.name !== "AbortError") slot.dataset.motion = "blocked";
      });
    }
  }
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    sync();
  });
  function dispose() {
    if (disposed) return;
    disposed = true;
    clearTimeout(timer);
    cancel.abort();
    observer.disconnect();
    document.removeEventListener("visibilitychange", sync);
    reduced.removeEventListener("change", sync);
    player?.destroy();
    video?.pause();
    slot.replaceChildren();
    delete slot.dataset.state;
    delete slot.dataset.motion;
  }
  slot.dataset.state = "loading";
  observer.observe(slot);
  document.addEventListener("visibilitychange", sync);
  reduced.addEventListener("change", sync);
  if (file.endsWith(".json")) {
    fetch(url, {signal:cancel.signal}).then(r => {
      if (!r.ok) throw Error("Missing emoji");
      return r.json();
    }).then(animationData => {
      if (disposed) return;
      player = window.lottie.loadAnimation({container:slot, renderer:"svg",
        autoplay:false, loop:true, animationData});
      player.addEventListener("DOMLoaded", ready);
      player.addEventListener("data_failed", fail);
      if (player.isLoaded) ready();
    }).catch(fail);
  } else {
    const node = document.createElement(file.endsWith(".webm") ? "video" : "img");
    if (node.tagName === "VIDEO") {
      video = node;
      video.muted = video.loop = video.playsInline = true;
      video.preload = "auto";
      video.onloadeddata = ready;
    } else {
      node.alt = "";
      node.onload = ready;
    }
    node.onerror = fail;
    slot.replaceChildren(node);
    node.src = url;
  }
  return dispose;
}
