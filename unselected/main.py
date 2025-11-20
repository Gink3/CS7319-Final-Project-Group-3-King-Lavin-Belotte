"""
Main entry point for the Presentation Service preview.

This script only launches the presentation layer so designers and stakeholders
can preview the microservices UI while the backend services are developed
by other teams.
"""

import os

from presentation_service.app import app


def main() -> None:
    port = int(os.getenv("PRESENTATION_PORT", "8000"))
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    print(f"Starting Presentation Service on http://localhost:{port}")
    app.run(host="0.0.0.0", port=port, debug=debug)


if __name__ == "__main__":
    main()

