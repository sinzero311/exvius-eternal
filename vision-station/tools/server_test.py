#!/usr/bin/env python3
"""Test copy of the helper: same server, but pack exports go to test-exports/ (never exports/).  python3 tools/server_test.py [--port 8778]"""
import sys, argparse
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); import server
server.EXPORTS = ROOT / 'test-exports'; server.EXPORTS.mkdir(exist_ok=True)
from http.server import ThreadingHTTPServer
ap = argparse.ArgumentParser(); ap.add_argument('--port', type=int, default=8778); a = ap.parse_args()
print('TEST helper (writes to test-exports/): http://127.0.0.1:%d/' % a.port, flush=True)
ThreadingHTTPServer(('127.0.0.1', a.port), server.H).serve_forever()
