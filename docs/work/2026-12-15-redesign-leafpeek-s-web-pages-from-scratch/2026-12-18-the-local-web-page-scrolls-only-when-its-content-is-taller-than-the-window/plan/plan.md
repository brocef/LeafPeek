# Plan: the local web page scrolls only when its content is taller than the window

1. **Measure before**, in a headless Chrome of its own, with a host started from this branch on temporary data: the Overview and
   Settings, in windows taller and shorter than the content.
2. **A test** in `tests/test_built_app.py`, seen to fail: a stylesheet the built page links has a `body` rule with no margin, and
   the library's stylesheet has no `body` rule.
3. **The change**: `web/local-app/src/page.css`, imported by `main.tsx`. Add it to Git before building, since the build takes only
   tracked files. Then `npm run build:app`.
4. **Measure after**, in the same way.
5. **Checks**: `npm test`, `tests/test_built_app.py` and `tests/test_web_page.py`, `leafpeek check-rules leafpeek/`, `tcw validate`.
6. **Documents**: implement round 1 and a release note.
