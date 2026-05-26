from __future__ import annotations

import json
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parents[2]
WEB_ROOT = ROOT / "apps" / "web"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from workflows.investment_research.workflow import InvestmentResearchWorkflow


workflow = InvestmentResearchWorkflow(ROOT)


class AlphaForgeHandler(SimpleHTTPRequestHandler):
    server_version = "AlphaForgeLocal/0.1"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB_ROOT), **kwargs)

    def end_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        super().end_headers()

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            self._write_json(200, {"ok": True, "service": "AlphaForge Local"})
            return
        if parsed.path == "/api/symbols":
            self._write_json(200, {"symbols": workflow.symbols()})
            return
        if parsed.path == "/api/config":
            self._write_json(200, workflow.config())
            return
        if parsed.path == "/api/research":
            params = parse_qs(parsed.query)
            query = params.get("query", ["分析 TSLA 未来半年走势"])[0]
            symbol = params.get("symbol", [None])[0]
            self._write_json(200, workflow.run(query=query, symbol=symbol))
            return
        if parsed.path == "/api/audit":
            params = parse_qs(parsed.query)
            query = params.get("query", ["分析 TSLA 未来半年走势"])[0]
            symbol = params.get("symbol", [None])[0]
            self._write_json(200, workflow.audit(query=query, symbol=symbol))
            return
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path != "/api/research":
            self._write_json(404, {"error": "not_found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            result = workflow.run(
                query=str(payload.get("query") or "分析 TSLA 未来半年走势"),
                symbol=payload.get("symbol"),
                horizon=str(payload.get("horizon") or "未来半年"),
            )
            self._write_json(200, result)
        except Exception as exc:
            self._write_json(500, {"error": "research_failed", "detail": str(exc)})

    def _write_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run(host: str = "127.0.0.1", port: int = 8765) -> None:
    httpd = ThreadingHTTPServer((host, port), AlphaForgeHandler)
    print(f"AlphaForge Local running at http://{host}:{port}")
    httpd.serve_forever()


if __name__ == "__main__":
    run()
