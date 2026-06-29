(() => {
  "use strict";

  const exprLine = document.getElementById("exprLine");
  const resultLine = document.getElementById("resultLine");
  const errorLine = document.getElementById("errorLine");
  const tapeInner = document.getElementById("tapeInner");
  const tape = document.getElementById("tape");

  let expression = "";      // raw expression being built, e.g. "12+3*"
  let lastCommitted = null; // last successfully computed value, for chaining
  let previewTimer = null;
  let tapeHasEntries = false;

  const OP_DISPLAY = { "*": "×", "/": "÷", "-": "−" };

  function toDisplay(str) {
    return str.replace(/[*/\-]/g, (m) => OP_DISPLAY[m] || m);
  }

  function setError(message) {
    errorLine.textContent = message || "";
  }

  function render({ preview = false } = {}) {
    exprLine.innerHTML = expression ? toDisplay(expression) : "&nbsp;";
    if (!preview) setError("");
  }

  function flashKey(btn) {
    btn.classList.add("key-flash");
    setTimeout(() => btn.classList.remove("key-flash"), 90);
  }

  async function evaluate(expr) {
    const res = await fetch("/api/calculate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ expression: expr }),
    });
    let data;
    try {
      data = await res.json();
    } catch {
      throw new Error("The server sent back something unreadable.");
    }
    if (!res.ok) {
      throw new Error(data.error || "Couldn't calculate that.");
    }
    return data.result;
  }

  function schedulePreview() {
    clearTimeout(previewTimer);
    if (!expression || /[+\-*/.]$/.test(expression) || /\($/.test(expression)) {
      // Expression ends mid-operator / open paren — nothing sensible to preview yet
      return;
    }
    previewTimer = setTimeout(async () => {
      try {
        const result = await evaluate(expression);
        resultLine.textContent = formatNumber(result);
        setError("");
      } catch (err) {
        // Stay quiet during live typing — only equals surfaces hard errors
      }
    }, 250);
  }

  function formatNumber(n) {
    if (typeof n !== "number") return String(n);
    if (Math.abs(n) >= 1e15 || (Math.abs(n) < 1e-9 && n !== 0)) {
      return n.toExponential(6);
    }
    const rounded = Math.round(n * 1e10) / 1e10;
    return String(rounded);
  }

  function addToTape(expr, result, isError) {
    if (!tapeHasEntries) {
      tapeInner.innerHTML = "";
      tapeHasEntries = true;
    }
    const line = document.createElement("p");
    line.className = "tape-line" + (isError ? " error-line" : "");
    const exprSpan = document.createElement("span");
    exprSpan.className = "expr";
    exprSpan.textContent = toDisplay(expr);
    const valSpan = document.createElement("span");
    valSpan.className = "val";
    valSpan.textContent = isError ? "ERR" : formatNumber(result);
    line.append(exprSpan, valSpan);
    tapeInner.appendChild(line);
    requestAnimationFrame(() => {
      tape.scrollTop = tape.scrollHeight;
    });
  }

  async function commit() {
    if (!expression) return;
    try {
      const result = await evaluate(expression);
      addToTape(expression, result, false);
      lastCommitted = result;
      resultLine.textContent = formatNumber(result);
      expression = String(result);
      render();
    } catch (err) {
      addToTape(expression, null, true);
      setError(err.message);
    }
  }

  function appendValue(val) {
    // Guard against two operators in a row (replace the previous one)
    const isOperator = ["+", "-", "*", "/"].includes(val);
    if (isOperator && /[+\-*/]$/.test(expression)) {
      expression = expression.slice(0, -1) + val;
    } else {
      expression += val;
    }
    setError("");
    render({ preview: true });
    schedulePreview();
  }

  function clearAll() {
    expression = "";
    lastCommitted = null;
    resultLine.textContent = "0";
    render();
  }

  function backspace() {
    expression = expression.slice(0, -1);
    render({ preview: true });
    if (expression) {
      schedulePreview();
    } else {
      resultLine.textContent = "0";
    }
  }

  function applyPercent() {
    const match = expression.match(/(\d+\.?\d*)$/);
    if (!match) return;
    const num = parseFloat(match[1]);
    const replaced = String(num / 100);
    expression = expression.slice(0, match.index) + replaced;
    render({ preview: true });
    schedulePreview();
  }

  // ---- Button wiring ----
  document.querySelectorAll(".key").forEach((btn) => {
    btn.addEventListener("click", () => {
      flashKey(btn);
      const action = btn.dataset.action;
      const value = btn.dataset.value;
      if (action === "clear") return clearAll();
      if (action === "backspace") return backspace();
      if (action === "percent") return applyPercent();
      if (action === "equals") return commit();
      if (value !== undefined) return appendValue(value);
    });
  });

  // ---- Keyboard support ----
  window.addEventListener("keydown", (e) => {
    const key = e.key;
    if (/^[0-9.]$/.test(key)) { appendValue(key); return; }
    if (["+", "-", "*", "/", "(", ")"].includes(key)) { appendValue(key); return; }
    if (key === "Enter" || key === "=") { e.preventDefault(); commit(); return; }
    if (key === "Backspace") { backspace(); return; }
    if (key === "Escape") { clearAll(); return; }
    if (key === "%") { applyPercent(); return; }
  });

  render();
})();
