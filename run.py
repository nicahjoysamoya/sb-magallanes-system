"""Start the web system:  python run.py   then open http://127.0.0.1:5000"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    host = os.environ.get("SBM_HOST", "127.0.0.1")
    port = int(os.environ.get("SBM_PORT", "5000"))
    print(f"\nSB Magallanes Ordinance Tracking System running at http://{host}:{port}\n")
    try:
        from waitress import serve  # production-grade server, used when installed
        serve(app, host=host, port=port)
    except ImportError:
        app.run(host=host, port=port, debug=False)
