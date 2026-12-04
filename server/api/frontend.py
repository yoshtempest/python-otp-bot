"""Serviço de arquivos do frontend React."""

from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse, HTMLResponse

ROOT = Path(__file__).resolve().parent.parent.parent
WEB_DIST = ROOT / "web" / "dist"
INDEX_HTML = WEB_DIST / "index.html"

_FALLBACK_HTML = """<!doctype html>
<html lang="pt-BR">
<head><meta charset="utf-8"><title>OTP Bot — API</title>
<style>
  body { font-family: system-ui, sans-serif; background:#0d1117; color:#e6edf3;
         display:grid; place-items:center; min-height:100vh; margin:0; }
  main { max-width:640px; padding:32px; border:1px solid #30363d; border-radius:16px;
         background:#161b22; }
  code { background:#21262d; padding:2px 6px; border-radius:6px; }
  li { margin:8px 0; }
</style></head>
<body><main>
  <h1>OTP Bot — API online</h1>
  <p>A interface React ainda não foi compilada.</p>
  <ol>
    <li>Abra a pasta <code>web</code>.</li>
    <li>Rode <code>npm install</code> uma vez.</li>
    <li>Rode <code>npm run build</code>.</li>
    <li>Recarregue esta página.</li>
  </ol>
  <p>Para desenvolver com recarga automática, rode <code>npm run dev</code> em
  <code>web</code> e acesse <code>http://127.0.0.1:5173</code>.</p>
</main></body></html>"""


def index_response():
    if INDEX_HTML.is_file():
        return FileResponse(INDEX_HTML)
    return HTMLResponse(_FALLBACK_HTML)


def spa_response(full_path: str):
    candidate = (WEB_DIST / full_path).resolve()
    try:
        candidate.relative_to(WEB_DIST.resolve())
    except ValueError:
        raise HTTPException(status_code=404, detail="Arquivo não encontrado.")
    if candidate.is_file():
        return FileResponse(candidate)
    if INDEX_HTML.is_file():
        return FileResponse(INDEX_HTML)
    return HTMLResponse(_FALLBACK_HTML)
