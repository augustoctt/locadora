from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, call, patch
from urllib.error import HTTPError
from urllib.request import Request

from PIL import Image

from desktop.covers import CoverArtService


class CoverArtTests(unittest.TestCase):
    @staticmethod
    def _image_bytes(image_format: str = "PNG") -> bytes:
        image = Image.new("RGB", (4, 4), color=(90, 40, 160))
        output = BytesIO()
        image.save(output, format=image_format)
        return output.getvalue()

    def test_only_small_jpeg_and_png_images_are_accepted(self) -> None:
        self.assertTrue(CoverArtService._as_jpeg(self._image_bytes()).startswith(b"\xff\xd8"))
        with self.assertRaises(ValueError):
            CoverArtService._as_jpeg(b"not an image")

        output = BytesIO()
        Image.new("RGB", (4, 4)).save(output, format="GIF")
        with self.assertRaises(ValueError):
            CoverArtService._as_jpeg(output.getvalue())

    def test_cached_path_rejects_paths_outside_the_desktop_cache(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = CoverArtService(Path(directory) / "covers")
            self.assertIsNone(
                service.cached_path({"id": 7, "capa_url": "../../covers/cover-7.jpg"})
            )
            target = Path(directory) / "covers" / "disco-7.jpg"
            target.parent.mkdir()
            target.write_bytes(self._image_bytes("JPEG"))
            self.assertEqual(service.cached_path({"id": 7}), target)

    def test_fetch_cover_queries_metadata_and_persists_a_local_jpeg(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            service = CoverArtService(Path(directory) / "covers")
            image = self._image_bytes("PNG")
            release = b'{"releases":[{"id":"12345678-1234-1234-1234-123456789012"}]}'
            class Response(BytesIO):
                def __enter__(self):
                    return self

                def __exit__(self, _kind, _value, _traceback):
                    self.close()

            response_contexts = [Response(release), Response(image)]
            database = Mock()
            with patch("desktop.covers.urlopen", side_effect=response_contexts) as urlopen:
                path = service.fetch_cover(
                    {"id": 23, "titulo": "Disco teste", "artista": "Artista"},
                    database,
                )

            self.assertIsNotNone(path)
            self.assertEqual(Path(path).name, "disco-23.jpg")
            with Image.open(path) as stored:
                self.assertEqual(stored.format, "JPEG")
            database.save_disc_cover.assert_called_once_with(
                23, "covers/disco-23.jpg"
            )
            self.assertIn("musicbrainz.org/ws/2/release/", urlopen.call_args_list[0].args[0].full_url)
            self.assertIn("coverartarchive.org/release/", urlopen.call_args_list[1].args[0].full_url)

    def test_temporary_service_errors_are_retried_once(self) -> None:
        request = Request("https://musicbrainz.org/test")
        unavailable = HTTPError(request.full_url, 503, "busy", {}, None)
        success = BytesIO(b"ok")
        with (
            patch("desktop.covers.urlopen", side_effect=[unavailable, success]) as urlopen,
            patch("desktop.covers.time.sleep") as sleep,
        ):
            response = CoverArtService._open(request, timeout=1)

        self.assertIs(response, success)
        self.assertEqual(urlopen.call_args_list, [call(request, timeout=1)] * 2)
        sleep.assert_called_once_with(2)


if __name__ == "__main__":
    unittest.main()
