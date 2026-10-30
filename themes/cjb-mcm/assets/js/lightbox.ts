// Modal carousel for .gallery photos. Without JS, thumbnails still link to the originals.

interface Photo {
  src: string;
  original: string;
  alt: string;
  width: number;
  height: number;
  trigger: HTMLAnchorElement;
}

const SWIPE_THRESHOLD = 50;
const SVG_NS = "http://www.w3.org/2000/svg";

function el<K extends keyof HTMLElementTagNameMap>(tag: K, className: string, attrs: Record<string, string> = {}) {
  const node = document.createElement(tag);
  node.className = className;
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}

function iconButton(className: string, label: string, path: string): HTMLButtonElement {
  const button = el("button", `lightbox__btn ${className}`, { type: "button", "aria-label": label });
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", "28");
  svg.setAttribute("height", "28");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const p = document.createElementNS(SVG_NS, "path");
  p.setAttribute("d", path);
  svg.append(p);
  button.append(svg);
  return button;
}

function initGallery(gallery: HTMLElement): void {
  if (gallery.dataset.lightboxReady) return;
  gallery.dataset.lightboxReady = "true";
  const links = Array.from(gallery.querySelectorAll<HTMLAnchorElement>("a[data-lightbox]"));
  if (!links.length) return;

  const photos: Photo[] = links.map((a) => ({
    src: a.dataset.lightbox!,
    original: a.href,
    alt: a.querySelector("img")?.alt ?? "",
    width: Number(a.dataset.width),
    height: Number(a.dataset.height),
    trigger: a,
  }));

  const dialog = el("dialog", "lightbox", { "aria-label": "Photo viewer" });
  const figure = el("figure", "lightbox__figure");
  const img = el("img", "lightbox__img", { alt: "", decoding: "async" });
  const caption = el("figcaption", "lightbox__caption");
  const title = el("span", "lightbox__title");
  const count = el("span", "lightbox__count", { "aria-live": "polite" });
  const original = el("a", "lightbox__original", { target: "_blank", rel: "noopener" });
  original.textContent = "View original";
  caption.append(title, count, original);
  figure.append(img, caption);
  const prev = iconButton("lightbox__prev", "Previous photo", "M15 5l-7 7 7 7");
  const next = iconButton("lightbox__next", "Next photo", "M9 5l7 7-7 7");
  const close = iconButton("lightbox__close", "Close photo viewer", "M6 6l12 12M18 6L6 18");
  close.autofocus = true;
  dialog.append(figure, prev, next, close);
  document.body.append(dialog);

  let index = 0;

  const preload = (i: number) => {
    new Image().src = photos[(i + photos.length) % photos.length].src;
  };

  const show = (i: number) => {
    index = (i + photos.length) % photos.length;
    const p = photos[index];
    dialog.classList.add("is-loading");
    img.onload = () => dialog.classList.remove("is-loading");
    img.width = p.width;
    img.height = p.height;
    img.src = p.src;
    img.alt = p.alt;
    title.textContent = p.alt;
    count.textContent = `${index + 1} of ${photos.length}`;
    original.href = p.original;
    preload(index + 1);
    preload(index - 1);
  };

  const open = (i: number) => {
    show(i);
    document.documentElement.classList.add("lightbox-open");
    dialog.showModal();
  };

  dialog.addEventListener("close", () => {
    document.documentElement.classList.remove("lightbox-open");
    photos[index].trigger.focus();
  });

  links.forEach((a, i) =>
    a.addEventListener("click", (e) => {
      // Let modified clicks (new tab/window) open the original as a normal link.
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey || e.button !== 0) return;
      e.preventDefault();
      open(i);
    }),
  );

  prev.addEventListener("click", () => show(index - 1));
  next.addEventListener("click", () => show(index + 1));
  close.addEventListener("click", () => dialog.close());

  let swiped = false;

  // Clicking the backdrop (outside the photo and controls) closes the viewer; the click that ends a swipe doesn't.
  dialog.addEventListener("click", (e) => {
    if (e.target === dialog && !swiped) dialog.close();
    swiped = false;
  });

  dialog.addEventListener("keydown", (e) => {
    if (e.key === "ArrowLeft") show(index - 1);
    else if (e.key === "ArrowRight") show(index + 1);
    else return;
    e.preventDefault();
  });

  let startX: number | null = null;
  dialog.addEventListener("pointerdown", (e) => {
    if (e.pointerType !== "mouse") startX = e.clientX;
  });
  dialog.addEventListener("pointerup", (e) => {
    if (startX === null) return;
    const dx = e.clientX - startX;
    startX = null;
    swiped = Math.abs(dx) > SWIPE_THRESHOLD;
    if (swiped) show(dx < 0 ? index + 1 : index - 1);
  });
}

/** Attach the viewer to every .gallery under root. Safe to call more than once. */
export function initLightbox(root: ParentNode = document): void {
  root.querySelectorAll<HTMLElement>(".gallery").forEach(initGallery);
}
