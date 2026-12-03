"""Browser-only editing, copying, and downloading of prepared review comments.

The component has no network requests or persistent storage. User text is
transported as UTF-8 JSON encoded in base64 and is assigned only to DOM values.
"""

from __future__ import annotations

import base64
import json


def comments_copy_html(comments: str, prompt: str) -> str:
    """Return a self-contained document suitable for a Streamlit iframe.

    Clipboard and download actions use the current textarea values, including
    the user's edits. The generated document never changes the saved records.
    """
    if not isinstance(comments, str) or not isinstance(prompt, str):
        raise TypeError("Comments and analysis instructions must be text.")
    payload = base64.b64encode(
        json.dumps({"comments": comments, "prompt": prompt}, ensure_ascii=False).encode("utf-8")
    ).decode("ascii")
    return _DOCUMENT.replace("__COMMENTS_PAYLOAD_BASE64__", payload)


_DOCUMENT = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Comments for AI analysis</title>
  <style>
    :root { color-scheme: light; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; color: #172B3A; }
    body { margin: 0; padding: 4px; background: transparent; font-size: 15px; line-height: 1.45; }
    main { max-width: 100%; }
    label, summary { font-weight: 600; }
    .field-label { display: block; margin: 0 0 7px; }
    textarea { box-sizing: border-box; display: block; width: 100%; padding: 12px; border: 1px solid #AABCCB; border-radius: 7px; background: #FFFFFF; color: #172B3A; font: inherit; line-height: 1.5; resize: vertical; overflow-wrap: anywhere; }
    #review-comments { height: 280px; min-height: 180px; }
    #analysis-prompt { height: 190px; min-height: 120px; margin-top: 8px; }
    #ready-text { height: 160px; min-height: 100px; }
    textarea:focus, button:focus-visible, summary:focus-visible, input:focus-visible { outline: 3px solid #82B8DF; outline-offset: 2px; }
    .note { color: #516372; font-size: 13px; margin: 7px 0 13px; }
    .check-label { display: flex; align-items: flex-start; gap: 8px; margin: 12px 0 9px; font-size: 14px; font-weight: 400; cursor: pointer; }
    input[type="checkbox"] { width: 17px; height: 17px; margin: 2px 0 0; accent-color: #153E60; flex: 0 0 auto; }
    details { margin: 0 0 14px; }
    summary { cursor: pointer; color: #153E60; font-size: 14px; padding: 3px 0; }
    .prompt-label { display: block; margin-top: 10px; font-size: 14px; }
    .actions { display: flex; flex-wrap: wrap; gap: 9px; margin: 12px 0 0; }
    button { box-sizing: border-box; border: 1px solid #153E60; border-radius: 7px; padding: 10px 16px; font: inherit; font-weight: 600; cursor: pointer; white-space: normal; overflow-wrap: anywhere; }
    #copy-button { color: #FFFFFF; background: #153E60; }
    #copy-button:hover { background: #0E2D47; }
    #download-button { color: #153E60; background: #FFFFFF; }
    #download-button:hover { background: #EEF4F8; }
    button:disabled { opacity: 0.7; cursor: wait; }
    #copy-status { margin: 11px 0 0; font-size: 14px; overflow-wrap: anywhere; }
    #copy-status:empty { display: none; }
    #manual-copy { margin-top: 14px; }
    #manual-copy[hidden] { display: none; }
    @media (max-width: 400px) { .actions { flex-direction: column; } button { width: 100%; } }
  </style>
</head>
<body>
  <main aria-label="Prepare comments for AI analysis">
    <label class="field-label" for="review-comments">Review comments</label>
    <textarea id="review-comments" aria-describedby="edit-note" spellcheck="false"></textarea>
    <p class="note" id="edit-note">Edits apply to the copied or downloaded text only.</p>
    <label class="check-label" for="include-prompt">
      <input type="checkbox" id="include-prompt" checked>
      <span>Include analysis instructions</span>
    </label>
    <details>
      <summary>Edit analysis instructions</summary>
      <label class="prompt-label" for="analysis-prompt">Analysis instructions</label>
      <textarea id="analysis-prompt" spellcheck="false"></textarea>
    </details>
    <div class="actions">
      <button id="copy-button" type="button">Copy for ChatGPT</button>
      <button id="download-button" type="button">Download text</button>
    </div>
    <p id="copy-status" role="status" aria-live="polite" aria-atomic="true"></p>
    <section id="manual-copy" hidden>
      <label class="field-label" for="ready-text">Ready to copy</label>
      <textarea id="ready-text" readonly aria-describedby="manual-instructions" spellcheck="false"></textarea>
      <p class="note" id="manual-instructions">Press Ctrl+C or Command+C to copy the selected text, then paste it into ChatGPT.</p>
    </section>
  </main>
  <script type="application/json" id="comments-payload">"__COMMENTS_PAYLOAD_BASE64__"</script>
  <script>
    (() => {
      "use strict"

      const encoded = JSON.parse(document.getElementById("comments-payload").textContent)
      const bytes = Uint8Array.from(atob(encoded), character => character.charCodeAt(0))
      const payload = JSON.parse(new TextDecoder().decode(bytes))
      const comments = document.getElementById("review-comments")
      const prompt = document.getElementById("analysis-prompt")
      const includePrompt = document.getElementById("include-prompt")
      const copyButton = document.getElementById("copy-button")
      const downloadButton = document.getElementById("download-button")
      const status = document.getElementById("copy-status")
      const manualCopy = document.getElementById("manual-copy")
      const readyText = document.getElementById("ready-text")

      comments.value = payload.comments
      prompt.value = payload.prompt

      function preparedText() {
        if (!comments.value.trim()) return ""
        if (includePrompt.checked && prompt.value.trim()) {
          return prompt.value + "\\n\\n" + comments.value
        }
        return comments.value
      }

      function clearResult() {
        status.textContent = ""
        manualCopy.hidden = true
        readyText.value = ""
      }

      function legacyCopy(text) {
        const temporary = document.createElement("textarea")
        temporary.value = text
        temporary.readOnly = true
        temporary.setAttribute("aria-hidden", "true")
        temporary.style.cssText = "position:fixed;top:0;left:0;width:1px;height:1px;padding:0;border:0;opacity:0;"
        document.body.appendChild(temporary)
        try {
          temporary.focus({ preventScroll: true })
          temporary.select()
          temporary.setSelectionRange(0, temporary.value.length)
          return document.execCommand("copy") === true
        } catch (_) {
          return false
        } finally {
          temporary.remove()
        }
      }

      copyButton.addEventListener("click", async () => {
        clearResult()
        const text = preparedText()
        if (!text) {
          status.textContent = "Enter comments before copying."
          comments.focus()
          return
        }
        copyButton.disabled = true
        copyButton.textContent = "Copying..."
        let copied = false
        try {
          if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
            try {
              await navigator.clipboard.writeText(text)
              copied = true
            } catch (_) {
              copied = false
            }
          }
          if (!copied) copied = legacyCopy(text)
          if (copied) {
            status.textContent = "Copied. Paste into ChatGPT."
          } else {
            readyText.value = text
            manualCopy.hidden = false
            status.textContent = "Automatic copying is blocked in this browser. Press Ctrl+C or Command+C to copy the selected text."
            readyText.focus()
            readyText.select()
            readyText.setSelectionRange(0, readyText.value.length)
          }
        } finally {
          copyButton.disabled = false
          copyButton.textContent = "Copy for ChatGPT"
          if (copied) copyButton.focus({ preventScroll: true })
        }
      })

      downloadButton.addEventListener("click", () => {
        clearResult()
        const text = preparedText()
        if (!text) {
          status.textContent = "Enter comments before downloading."
          comments.focus()
          return
        }
        const blob = new Blob([text], { type: "text/plain;charset=utf-8" })
        const url = URL.createObjectURL(blob)
        const link = document.createElement("a")
        link.href = url
        link.download = "med_peds_comments_for_ai.txt"
        document.body.appendChild(link)
        try {
          link.click()
          status.textContent = "Download started."
        } finally {
          link.remove()
          setTimeout(() => URL.revokeObjectURL(url), 1000)
        }
      })

      comments.addEventListener("input", clearResult)
      prompt.addEventListener("input", clearResult)
      includePrompt.addEventListener("change", clearResult)
    })()
  </script>
</body>
</html>
"""
