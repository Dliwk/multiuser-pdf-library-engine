const pending = Array.from(document.querySelectorAll(".status")).some((el) => {
  const s = el.textContent.trim();
  return s === "queued" || s === "processing";
});

if (pending) {
  setTimeout(() => location.reload(), 2000);
}
