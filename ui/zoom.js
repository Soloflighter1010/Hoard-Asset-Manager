// The page's zoom (Settings' text size, on the html element: hoard/web/shared.js's pageZoom). What the page reads of where
// things are (getBoundingClientRect, a click's clientX) is in the window's pixels, but a fixed element's left, top and
// width are in the page's zoomed ones: divide by this as they're set.
export const pageZoom = () => parseFloat(document.documentElement.style.zoom) || 1;
