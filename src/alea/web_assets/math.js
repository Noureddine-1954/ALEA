"use strict";

function mathSpan(value, display = false) {
  const result = document.createElement(display ? "div" : "span");
  if (display) {
    result.className = "equation-block";
    result.tabIndex = 0;
    result.setAttribute("role", "group");
    result.setAttribute("aria-label", document.documentElement.lang === "fr" ? "Équation" : "Equation");
  }
  if (window.katex && value.length <= 2000) {
    try {
      window.katex.render(value, result, {displayMode: display, throwOnError: true, trust: false, maxExpand: 150, maxSize: 9});
      return result;
    } catch {
      // Keep the original expression readable when KaTeX cannot parse it.
    }
  }
  result.textContent = value;
  return result;
}

function inlineMath(parent, text) {
  const tokens = /\\\[([\s\S]+?)\\\]|\\\(([\s\S]+?)\\\)|\$\$([\s\S]+?)\$\$|(?<!\\)\$([^\n$]+?)\$|\*\*([^*]+?)\*\*|`([^`\n]+)`/g;
  let i = 0;
  for (const match of text.matchAll(tokens)) {
    parent.append(text.slice(i, match.index));
    const [, block, inline, dollarBlock, dollar, bold, code] = match;
    if (bold || code) {
      const node = document.createElement(bold ? "strong" : "code");
      node.textContent = bold || code;
      parent.append(node);
    } else if (dollar && (!dollar.trim() || /^\s|\s$/.test(dollar))) {
      parent.append(match[0]);
    } else {
      parent.append(mathSpan(block ?? inline ?? dollarBlock ?? dollar, Boolean(block || dollarBlock)));
    }
    i = match.index + match[0].length;
  }
  parent.append(text.slice(i));
}

function mathTable(headings, rows, inline = false) {
  const table = document.createElement("table");
  const header = table.createTHead().insertRow();
  for (const heading of headings) {
    const cell = document.createElement("th");
    cell.scope = "col";
    if (inline) inlineMath(cell, String(heading)); else cell.textContent = heading;
    header.append(cell);
  }
  const body = table.createTBody();
  for (const values of rows) {
    const row = body.insertRow();
    for (const value of values) {
      const cell = row.insertCell();
      if (inline) inlineMath(cell, String(value)); else cell.textContent = value;
    }
  }
  return table;
}

function renderMathText(parent, text) {
  if (!text) return;
  const lines = text.trim().split(/\r?\n/);
  const cells = (line) => line.trim().replace(/^\||\|$/g, "").split("|").map((v) => v.trim());
  const tableRule = /^\s*\|?\s*:?-{3,}:?(?:\s*\|\s*:?-{3,}:?)+\s*\|?\s*$/;
  const start = (line = "") => /^(\s*[-*] |\s*\d+\. |#{1,4} |```)/.test(line);
  for (let i = 0; i < lines.length;) {
    let line = lines[i++];
    if (!line.trim()) continue;
    if (line.startsWith("```")) {
      const block = [];
      while (i < lines.length && !lines[i].startsWith("```")) block.push(lines[i++]);
      i++;
      const pre = document.createElement("pre");
      pre.textContent = block.join("\n");
      parent.append(pre);
    } else if (tableRule.test(lines[i] ?? "")) {
      i++;
      const rows = [];
      while (i < lines.length && lines[i].includes("|") && lines[i].trim()) rows.push(cells(lines[i++]));
      parent.append(mathTable(cells(line), rows, true));
    } else if (/^#{1,4} /.test(line)) {
      const title = document.createElement("h3");
      inlineMath(title, line.replace(/^#{1,4} /, ""));
      parent.append(title);
    } else if (/^\s*(?:[-*]|\d+\.) /.test(line)) {
      const ordered = /^\s*\d+\./.test(line);
      const list = document.createElement(ordered ? "ol" : "ul");
      const marker = ordered ? /^\s*\d+\. / : /^\s*[-*] /;
      while (marker.test(line)) {
        const item = document.createElement("li");
        inlineMath(item, line.replace(marker, ""));
        list.append(item);
        if (!marker.test(lines[i] ?? "")) break;
        line = lines[i++];
      }
      parent.append(list);
    } else {
      const paragraph = document.createElement("p");
      while (i < lines.length && lines[i].trim() && !start(lines[i]) && !tableRule.test(lines[i + 1] ?? "")) {
        line += "\n" + lines[i++];
      }
      inlineMath(paragraph, line);
      parent.append(paragraph);
    }
  }
}

function exactValue(text) {
  const fraction = /^(-?\d+)\/(\d+)$/.exec(text);
  return fraction && text.length < 160
    ? mathSpan(`\\frac{${fraction[1]}}{${fraction[2]}}`)
    : document.createTextNode(text);
}
