import base64
import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from urllib.error import HTTPError, URLError

import pytest

from eed_mistral_sandbox.open_webui_input_tools import (
    Tools,
    _call_mistral_vision,
    _read_image_bytes,
    _resolve_path,
)


def test_resolve_path_allows_files_under_root(tmp_path: Path) -> None:
    text_file = tmp_path / "note.txt"
    text_file.write_text("hello", encoding="utf-8")

    assert _resolve_path("note.txt", tmp_path) == text_file.resolve()


def test_resolve_path_rejects_traversal(tmp_path: Path) -> None:
    outside_file = tmp_path.parent / "outside.txt"
    outside_file.write_text("private", encoding="utf-8")

    try:
        _resolve_path("../outside.txt", tmp_path)
    except ValueError as error:
        assert "relative path" in str(error)
    else:
        raise AssertionError("Path traversal should be rejected.")


def test_resolve_path_rejects_symlink_outside_root(tmp_path: Path) -> None:
    outside_file = tmp_path.parent / "outside.txt"
    outside_file.write_text("private", encoding="utf-8")
    link = tmp_path / "outside-link.txt"
    try:
        link.symlink_to(outside_file)
    except OSError:
        return

    try:
        _resolve_path("outside-link.txt", tmp_path)
    except ValueError:
        pass
    else:
        raise AssertionError("A symlink outside the root should be rejected.")


def test_read_text_file_reads_only_supported_files(
    tmp_path: Path, monkeypatch
) -> None:
    text_file = tmp_path / "note.md"
    text_file.write_text("hello", encoding="utf-8")
    unsupported_file = tmp_path / "image.png"
    unsupported_file.write_bytes(b"not an image")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    tools = Tools()

    assert tools.read_text_file("note.md") == "hello"
    assert "Choose a" in tools.read_text_file("image.png")


def test_list_files_lists_only_entries_inside_read_root(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "note.txt").write_text("hello", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert Tools().list_files("") == "docs (folder)\nnote.txt (file)"


def test_read_pdf_rejects_non_pdf_files(tmp_path: Path, monkeypatch) -> None:
    text_file = tmp_path / "note.txt"
    text_file.write_text("hello", encoding="utf-8")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert Tools().read_pdf("note.txt") == "Choose a PDF file."


def test_read_pdf_extracts_requested_page_range(
    tmp_path: Path, monkeypatch
) -> None:
    pdf_file = tmp_path / "report.pdf"
    pdf_file.write_bytes(b"placeholder")

    class FakePage:
        def extract_text(self) -> str:
            return "Page text"

    class FakePdfReader:
        pages = [FakePage(), FakePage()]

        def __init__(self, path: str) -> None:
            assert path == str(pdf_file)

    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    monkeypatch.setitem(
        sys.modules, "pypdf", SimpleNamespace(PdfReader=FakePdfReader)
    )

    assert (
        Tools().read_pdf("report.pdf", start_page=2, page_count=1)
        == "Page 2:\nPage text"
    )


def test_read_image_rejects_non_image_files(
    tmp_path: Path, monkeypatch
) -> None:
    text_file = tmp_path / "note.txt"
    text_file.write_text("hello", encoding="utf-8")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert "Choose a JPEG" in Tools().read_image("note.txt")


def test_read_image_runs_local_ocr_and_vision(
    tmp_path: Path, monkeypatch
) -> None:
    from PIL import Image

    image_path = tmp_path / "sample.png"
    Image.new("RGB", (4, 4), "white").save(image_path)
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    monkeypatch.setitem(
        sys.modules,
        "pytesseract",
        SimpleNamespace(
            image_to_string=lambda image, lang: f"OCR words ({lang})"
        ),
    )
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools._call_mistral_vision",
        lambda image_bytes, question, api_key: "Visual answer",
    )
    monkeypatch.setenv("OPENAI_API_KEYS", "test-key")

    result = Tools().read_image("sample.png", "What is shown?")

    assert "OCR words (deu+eng)" in result
    assert "Visual answer" in result


def test_read_image_bytes_encodes_a_bounded_jpeg(tmp_path: Path) -> None:
    from PIL import Image

    image_path = tmp_path / "sample.png"
    Image.new("RGBA", (4, 4), (255, 0, 0, 128)).save(image_path)

    encoded, content_type = _read_image_bytes(image_path)

    assert encoded.startswith(b"\xff\xd8")
    assert content_type == "image/jpeg"


def test_call_mistral_vision_sends_image_and_reads_answer(monkeypatch) -> None:
    from PIL import Image

    image = Image.new("RGB", (1, 1), "white")
    output = io.BytesIO()
    image.save(output, format="JPEG")
    image_bytes = output.getvalue()
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self) -> bytes:
            return json.dumps(
                {"choices": [{"message": {"content": "A test image."}}]}
            ).encode()

    def fake_urlopen(request, timeout):
        captured["request"] = request
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.urlopen", fake_urlopen
    )

    assert (
        _call_mistral_vision(image_bytes, "Describe it", "test-key")
        == "A test image."
    )
    payload = json.loads(captured["request"].data)
    assert payload["messages"][0]["content"][0]["text"] == "Describe it"
    assert (
        base64.b64decode(
            payload["messages"][0]["content"][1]["image_url"].split(",", 1)[1]
        )
        == image_bytes
    )
    assert captured["timeout"] == 90


def _vision_response(monkeypatch, payload: dict) -> None:
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self) -> bytes:
            return json.dumps(payload).encode()

    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.urlopen",
        lambda request, timeout: FakeResponse(),
    )


def _fake_ocr_environment(
    monkeypatch, width: int = 4, height: int = 4
) -> None:
    class FakeSource:
        def __init__(self) -> None:
            self.width = width
            self.height = height

        def __enter__(self) -> "FakeSource":
            return self

        def __exit__(self, *args: object) -> None:
            pass

    fake_pil = SimpleNamespace(
        Image=SimpleNamespace(open=lambda path: FakeSource()),
        ImageOps=SimpleNamespace(exif_transpose=lambda image: image),
    )
    fake_tesseract = SimpleNamespace(
        image_to_string=lambda image, lang: "ocr words"
    )
    monkeypatch.setitem(sys.modules, "PIL", fake_pil)
    monkeypatch.setitem(sys.modules, "pytesseract", fake_tesseract)


def test_read_image_bytes_rejects_excessive_dimensions(monkeypatch) -> None:
    _fake_ocr_environment(monkeypatch, width=100, height=100)
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.MAX_IMAGE_PIXELS", 50
    )

    with pytest.raises(ValueError, match="dimensions exceed"):
        _read_image_bytes(Path("photo.png"))


def test_call_mistral_vision_rejects_empty_choices(monkeypatch) -> None:
    _vision_response(monkeypatch, {"choices": []})

    with pytest.raises(ValueError, match="no image-analysis response"):
        _call_mistral_vision(b"image", "question", "key")


def test_call_mistral_vision_joins_text_content_lists(monkeypatch) -> None:
    _vision_response(
        monkeypatch,
        {
            "choices": [
                {
                    "message": {
                        "content": [
                            {"type": "text", "text": "Hello"},
                            "not-a-dict",
                            {"type": "image", "data": "opaque"},
                            {"type": "text", "text": 42},
                            {"type": "text", "text": "World"},
                        ]
                    }
                }
            ]
        },
    )

    assert _call_mistral_vision(b"image", "question", "key") == "Hello\nWorld"


def test_call_mistral_vision_rejects_unsupported_content(monkeypatch) -> None:
    _vision_response(
        monkeypatch,
        {"choices": [{"message": {"content": {"unexpected": "shape"}}}]},
    )

    with pytest.raises(ValueError, match="unsupported image-analysis"):
        _call_mistral_vision(b"image", "question", "key")


def test_list_files_rejects_non_folder(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "note.txt").write_text("hello", encoding="utf-8")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert Tools().list_files("note.txt") == (
        "The requested path is not a folder."
    )


def test_list_files_ignores_symlinks_outside_root(
    tmp_path: Path, monkeypatch
) -> None:
    outside_file = tmp_path.parent / "outside.txt"
    outside_file.write_text("private", encoding="utf-8")
    try:
        (tmp_path / "outside-link.txt").symlink_to(outside_file)
    except OSError:
        return
    (tmp_path / "note.txt").write_text("hello", encoding="utf-8")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert Tools().list_files("") == "note.txt (file)"


def test_list_files_truncates_at_max_items(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "a.txt").write_text("a", encoding="utf-8")
    (tmp_path / "b.txt").write_text("b", encoding="utf-8")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.MAX_LIST_ITEMS", 1
    )

    assert Tools().list_files("") == (
        "a.txt (file)\nList truncated at 200 items."
    )


def test_list_files_reports_resolution_errors(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert (
        Tools()
        .list_files("../outside")
        .startswith("Could not list that folder:")
    )


def test_read_text_file_rejects_oversized_files(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "note.txt").write_text("abcdef", encoding="utf-8")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.MAX_FILE_BYTES", 3
    )

    assert Tools().read_text_file("note.txt") == (
        "File exceeds the 20 MiB reading limit."
    )


def test_read_text_file_truncates_long_output(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "note.txt").write_text("abcdef", encoding="utf-8")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.MAX_OUTPUT_CHARS", 3
    )

    assert Tools().read_text_file("note.txt") == "abc\n[Output truncated.]"


def test_read_text_file_reports_resolution_errors(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert (
        Tools()
        .read_text_file("../outside.txt")
        .startswith("Could not read that text file:")
    )


def test_read_pdf_rejects_oversized_pdfs(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "report.pdf").write_bytes(b"placeholder")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.MAX_FILE_BYTES", 3
    )

    assert Tools().read_pdf("report.pdf") == (
        "PDF exceeds the 20 MiB reading limit."
    )


def test_read_pdf_rejects_non_positive_page_arguments(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "report.pdf").write_bytes(b"placeholder")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert Tools().read_pdf("report.pdf", start_page=0) == (
        "start_page and page_count must be positive numbers."
    )


def test_read_pdf_rejects_page_counts_above_limit(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "report.pdf").write_bytes(b"placeholder")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert Tools().read_pdf("report.pdf", page_count=21) == (
        "Read at most 20 pages per call."
    )


def test_read_pdf_rejects_start_page_out_of_range(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "report.pdf").write_bytes(b"placeholder")

    class FakePdfReader:
        pages = [object()]

        def __init__(self, path: str) -> None:
            pass

    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    monkeypatch.setitem(
        sys.modules, "pypdf", SimpleNamespace(PdfReader=FakePdfReader)
    )

    assert Tools().read_pdf("report.pdf", start_page=2) == (
        "PDF has 1 pages; start_page is out of range."
    )


def test_read_pdf_truncates_long_output(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "report.pdf").write_bytes(b"placeholder")

    class FakePage:
        def extract_text(self) -> str:
            return "A" * 100

    class FakePdfReader:
        pages = [FakePage(), FakePage()]

        def __init__(self, path: str) -> None:
            pass

    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    monkeypatch.setitem(
        sys.modules, "pypdf", SimpleNamespace(PdfReader=FakePdfReader)
    )
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.MAX_OUTPUT_CHARS", 10
    )

    assert "[Output truncated.]" in Tools().read_pdf("report.pdf")


def test_read_pdf_reports_resolution_errors(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert (
        Tools()
        .read_pdf("../outside.pdf")
        .startswith("Could not read that PDF:")
    )


def test_read_pdf_reports_unexpected_extraction_errors(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "report.pdf").write_bytes(b"placeholder")

    class FailingPdfReader:
        def __init__(self, path: str) -> None:
            raise RuntimeError("boom")

    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    monkeypatch.setitem(
        sys.modules, "pypdf", SimpleNamespace(PdfReader=FailingPdfReader)
    )

    assert Tools().read_pdf("report.pdf") == "PDF extraction failed: boom"


def test_read_image_rejects_oversized_images(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "photo.png").write_bytes(b"placeholder")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.MAX_FILE_BYTES", 3
    )

    assert Tools().read_image("photo.png") == (
        "Image exceeds the 20 MiB processing limit."
    )


def test_read_image_rejects_empty_questions(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "photo.png").write_bytes(b"placeholder")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert Tools().read_image("photo.png", "   ") == (
        "Provide a non-empty image question of at most 2,000 characters."
    )


def test_read_image_rejects_excessive_dimensions(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "photo.png").write_bytes(b"placeholder")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    _fake_ocr_environment(monkeypatch, width=100, height=100)
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.MAX_IMAGE_PIXELS", 50
    )

    assert Tools().read_image("photo.png") == (
        "Image dimensions exceed the supported limit."
    )


def test_read_image_without_api_key_reports_ocr_only(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "photo.png").write_bytes(b"placeholder")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    _fake_ocr_environment(monkeypatch)
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools._read_image_bytes",
        lambda path: (b"jpeg", "image/jpeg"),
    )
    monkeypatch.delenv("OPENAI_API_KEYS", raising=False)

    result = Tools().read_image("photo.png")

    assert "Local OCR:\nocr words" in result
    assert "API key is not configured" in result


def test_read_image_reports_http_errors(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "photo.png").write_bytes(b"placeholder")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    _fake_ocr_environment(monkeypatch)
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools._read_image_bytes",
        lambda path: (b"jpeg", "image/jpeg"),
    )
    monkeypatch.setenv("OPENAI_API_KEYS", "test-key")

    def failing_vision(image_bytes, question, api_key):
        raise HTTPError(
            "https://api.mistral.ai", 500, "Server Error", None, None
        )

    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools._call_mistral_vision",
        failing_vision,
    )

    result = Tools().read_image("photo.png")

    assert "Unavailable (Mistral API returned HTTP 500)." in result


def test_read_image_reports_connection_errors(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "photo.png").write_bytes(b"placeholder")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    _fake_ocr_environment(monkeypatch)
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools._read_image_bytes",
        lambda path: (b"jpeg", "image/jpeg"),
    )
    monkeypatch.setenv("OPENAI_API_KEYS", "test-key")

    def failing_vision(image_bytes, question, api_key):
        raise URLError("no route to host")

    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools._call_mistral_vision",
        failing_vision,
    )

    result = Tools().read_image("photo.png")

    assert "Unavailable (could not connect to Mistral)." in result


def test_read_image_reports_resolution_errors(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )

    assert (
        Tools()
        .read_image("../outside.png")
        .startswith("Could not process that image:")
    )


def test_read_image_reports_unexpected_errors(
    tmp_path: Path, monkeypatch
) -> None:
    (tmp_path / "photo.png").write_bytes(b"placeholder")
    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools.READ_ROOT", tmp_path
    )
    _fake_ocr_environment(monkeypatch)

    def failing_read(image_path):
        raise RuntimeError("boom")

    monkeypatch.setattr(
        "eed_mistral_sandbox.open_webui_input_tools._read_image_bytes",
        failing_read,
    )

    assert Tools().read_image("photo.png") == "Image processing failed: boom"
