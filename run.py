"""Application entry point for development and Waitress production serving."""
import os
import sys
from app import create_app

app = create_app()


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))

    if "--dev" in sys.argv:
        app.run(host=host, port=port, debug=False)
    else:
        from waitress import serve
        print(f"Starting AI Career Companion on http://{host}:{port} (Waitress)")
        serve(app, host=host, port=port, threads=6)
