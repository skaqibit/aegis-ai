"""Run with python -m backend.app.main from the trusted checkout."""
import uvicorn

from backend.app.api.application import create_app
from backend.app.core.config import Settings

settings = Settings.from_env()
app = create_app(settings)

if __name__ == "__main__":
    uvicorn.run(app, host=settings.host, port=settings.port, access_log=False,
                proxy_headers=False, ws="none", server_header=False)
