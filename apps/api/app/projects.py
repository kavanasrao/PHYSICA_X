from json import dumps, loads
from os import getenv
from typing import Annotated
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, JsonValue

router = APIRouter(prefix="/projects")
bearer = HTTPBearer(auto_error=False)


class ProjectInput(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    snapshot: dict[str, JsonValue]


class Supabase:
    def __init__(self, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
        if credentials is None:
            raise HTTPException(401, "Sign in to access private projects")
        self.url = getenv("SUPABASE_URL", "").rstrip("/")
        self.key = getenv("SUPABASE_ANON_KEY", "")
        self.token = credentials.credentials
        if not self.url or not self.key:
            raise HTTPException(503, "Private storage is not configured")
        self.owner = UUID(self.request("/auth/v1/user")["id"])

    def request(self, path, method="GET", body=None):
        data = dumps(body, allow_nan=False).encode() if body is not None else None
        if data is not None and len(data) > 512_000:
            raise HTTPException(413, "Project snapshot exceeds 512 kB")
        request = Request(self.url + path, data, {
            "Authorization": f"Bearer {self.token}", "apikey": self.key,
            "Content-Type": "application/json", "Prefer": "return=representation",
        }, method=method)
        try:
            with urlopen(request, timeout=8) as response:
                return loads(response.read())
        except HTTPError as exc:
            if exc.code in (401, 403):
                raise HTTPException(401 if path.startswith("/auth/") else exc.code,
                                    "Session or project permission rejected") from exc
            raise HTTPException(502, "Private storage request failed") from exc
        except (URLError, TimeoutError) as exc:
            raise HTTPException(503, "Private storage is unavailable") from exc


Database = Annotated[Supabase, Depends()]


@router.get("")
def list_projects(db: Database, offset: Annotated[int, Field(ge=0)] = 0):
    return db.request(f"/rest/v1/projects?owner_id=eq.{db.owner}&select=id,name,created_at"
                      f"&order=created_at.desc,id&limit=50&offset={offset}")


@router.post("", status_code=201)
def create_project(project: ProjectInput, db: Database):
    return db.request("/rest/v1/projects", "POST", {**project.model_dump(), "owner_id": str(db.owner)})[0]


@router.get("/{project_id}")
def read_project(project_id: UUID, db: Database):
    rows = db.request(f"/rest/v1/projects?id=eq.{project_id}&owner_id=eq.{db.owner}")
    if not rows:
        raise HTTPException(404, "Project not found")
    return rows[0]
