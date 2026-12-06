import test from "node:test";
import assert from "node:assert/strict";
import { renderMarkdown, escapeHtml } from "../js/markdown.js";

test("renders paragraphs, bold and italic", () => {
  assert.equal(renderMarkdown("Hello **big** and *small* world"), "<p>Hello <strong>big</strong> and <em>small</em> world</p>");
});

test("headings start at h2 because the page title is h1", () => {
  assert.equal(renderMarkdown("# One\n\n## Two"), "<h2>One</h2>\n<h3>Two</h3>");
});

test("renders bullet and numbered lists", () => {
  assert.equal(renderMarkdown("- a\n- b"), "<ul><li>a</li><li>b</li></ul>");
  assert.equal(renderMarkdown("1. a\n2. b"), "<ol><li>a</li><li>b</li></ol>");
});

test("single newlines become line breaks, blank lines split paragraphs", () => {
  assert.equal(renderMarkdown("a\nb\n\nc"), "<p>a<br>b</p>\n<p>c</p>");
});

test("fenced code is escaped and not formatted", () => {
  assert.equal(renderMarkdown("```\n<b>**x**</b>\n```"), "<pre><code>&lt;b&gt;**x**&lt;/b&gt;</code></pre>");
});

test("inline code is not formatted inside", () => {
  assert.equal(renderMarkdown("use `**raw**` here"), "<p>use <code>**raw**</code> here</p>");
});

test("raw HTML is escaped (no XSS)", () => {
  const html = renderMarkdown('<script>alert(1)</script> <img src=x onerror=alert(1)>');
  assert.ok(!html.includes("<script"));
  assert.ok(!html.includes("<img"));
  assert.ok(html.includes("&lt;script&gt;"));
});

test("only http(s) links become anchors", () => {
  assert.ok(renderMarkdown("[ok](https://example.com)").includes('<a href="https://example.com"'));
  assert.ok(renderMarkdown("[ok](https://example.com)").includes('rel="noopener noreferrer nofollow"'));
  const bad = renderMarkdown("[x](javascript:alert(1))");
  assert.ok(!bad.includes("<a "));
});

test("quotes in link URLs cannot break out of the attribute", () => {
  const html = renderMarkdown('[x](https://a.com/"onmouseover="alert(1))');
  assert.ok(!html.includes('"onmouseover'));
});

test("handles empty and null input", () => {
  assert.equal(renderMarkdown(""), "");
  assert.equal(renderMarkdown(null), "");
});

test("escapeHtml escapes all five characters", () => {
  assert.equal(escapeHtml(`<>&"'`), "&lt;&gt;&amp;&quot;&#39;");
});
