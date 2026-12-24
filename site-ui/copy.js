// Copying a box's text from the website's pages: to the clipboard where the browser lets the page, else the box's text
// selected, to copy by hand. Returns whether it was copied.
export async function copyText(value, box) {
  try {
    await navigator.clipboard.writeText(value);
    return true;
  } catch (e) {
    if (box) box.select();
    return false;
  }
}
