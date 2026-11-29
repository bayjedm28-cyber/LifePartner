import os
import sys
import threading

_server = None

def start_server(data_dir):
    global _server
    os.makedirs(data_dir, exist_ok=True)
    sys.path.insert(0, data_dir)
    os.environ.setdefault("LIFEPARTNER_SECRET_KEY", "life-partner-local-private-key")
    import app

    if _server is None or not _server.is_alive():
        _server = threading.Thread(
            target=lambda: app.app.run(
                host="127.0.0.1",
                port=8000,
                debug=False,
                use_reloader=False,
                threaded=True
            ),
            daemon=True
        )
        _server.start()
