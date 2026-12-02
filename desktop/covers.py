"""Consulta e cache de capas do MusicBrainz e Cover Art Archive."""

from io import BytesIO
import json
from pathlib import Path
import re
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from typing import Any

from PIL import Image, UnidentifiedImageError


class CoverArtService:
    """Busca a capa de um disco e a armazena em cache sem alterar covers/."""

    MAX_IMAGE_BYTES = 5 * 1024 * 1024
    MUSICBRAINZ_INTERVAL = 1.1

    def __init__(self, cache_directory: Path | None = None) -> None:
        self.cache_directory = cache_directory or Path(__file__).parent / "covers"
        self._last_musicbrainz_request = 0.0

    def cached_path(self, disc: dict[str, Any]) -> Path | None:
        disc_id = int(disc["id"])
        configured_path = disc.get("capa_url")
        if configured_path:
            path = Path(str(configured_path))
            if (
                not path.is_absolute()
                and len(path.parts) == 2
                and path.parts[0] == "covers"
                and path.name == f"disco-{disc_id}.jpg"
            ):
                existing = Path(__file__).parent / path
                if existing.is_file():
                    return existing
        path = self.cache_directory / f"disco-{disc_id}.jpg"
        return path if path.is_file() else None

    def fetch_cover(
        self, disc: dict[str, Any], database: Any
    ) -> Path | None:
        cached = self.cached_path(disc)
        if cached:
            return cached

        release_id = self._find_release(
            str(disc["titulo"]), str(disc["artista"])
        )
        if not release_id or not re.fullmatch(
            r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",
            release_id,
        ):
            return None

        cover_url = f"https://coverartarchive.org/release/{release_id}/front-500"
        request = Request(
            cover_url,
            headers={"User-Agent": "GrooveDesktop/1.0 (local music catalog)"},
        )
        try:
            with self._open(request, timeout=12) as response:
                body = response.read(self.MAX_IMAGE_BYTES + 1)
        except HTTPError as error:
            if error.code == 404:
                return None
            raise
        except URLError:
            raise

        if not body or len(body) > self.MAX_IMAGE_BYTES:
            raise ValueError("A imagem da capa está vazia ou excede 5 MB.")
        jpeg_body = self._as_jpeg(body)

        self.cache_directory.mkdir(parents=True, exist_ok=True)
        target = self.cache_directory / f"disco-{int(disc['id'])}.jpg"
        temporary = target.with_suffix(".tmp")
        try:
            temporary.write_bytes(jpeg_body)
            temporary.replace(target)
            database.save_disc_cover(int(disc["id"]), f"covers/{target.name}")
        except Exception:
            temporary.unlink(missing_ok=True)
            target.unlink(missing_ok=True)
            raise
        return target

    def _find_release(self, title: str, artist: str) -> str | None:
        query = urlencode({
            "query": f'release:"{title}" AND artist:"{artist}"',
            "fmt": "json",
            "limit": "1",
        })
        request = Request(
            f"https://musicbrainz.org/ws/2/release/?{query}",
            headers={"User-Agent": "GrooveDesktop/1.0 (local music catalog)"},
        )
        elapsed = time.monotonic() - self._last_musicbrainz_request
        if elapsed < self.MUSICBRAINZ_INTERVAL:
            time.sleep(self.MUSICBRAINZ_INTERVAL - elapsed)
        self._last_musicbrainz_request = time.monotonic()
        try:
            with self._open(request, timeout=8) as response:
                payload = json.load(response)
        except HTTPError as error:
            if error.code == 404:
                return None
            raise
        releases = payload.get("releases", [])
        if not releases:
            return None
        release_id = releases[0].get("id")
        return release_id if isinstance(release_id, str) and release_id else None

    @staticmethod
    def _open(request: Request, timeout: int) -> Any:
        for attempt in range(2):
            try:
                return urlopen(request, timeout=timeout)
            except HTTPError as error:
                if error.code not in {502, 503, 504} or attempt == 1:
                    raise
                time.sleep(2)
        raise RuntimeError("Não foi possível consultar o serviço de capas.")

    @classmethod
    def _as_jpeg(cls, content: bytes) -> bytes:
        try:
            with Image.open(BytesIO(content)) as image:
                if image.format not in {"JPEG", "PNG"}:
                    raise ValueError("Formato de capa não suportado.")
                if image.width * image.height > 25_000_000:
                    raise ValueError("A resolução da imagem de capa é muito grande.")
                image.verify()
            with Image.open(BytesIO(content)) as image:
                output = BytesIO()
                image.convert("RGB").save(output, format="JPEG", quality=90)
                return output.getvalue()
        except (UnidentifiedImageError, OSError) as error:
            raise ValueError("A resposta do serviço não contém uma imagem válida.") from error
