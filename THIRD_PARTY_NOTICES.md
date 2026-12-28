# Third-party notices

The project-authored code is licensed under the MIT License; see `LICENSE`.
The images also contain separately licensed third-party software. Each
component remains subject to its own license and terms.

## AI development image

- **DuckDB**: The version selected by `.devcontainer/shared-linux-tools.env`
  is licensed under MIT. Its license is copied to
  `/usr/share/licenses/eed-mistral-sandbox/third-party/duckdb/LICENSE`.
- **eza 0.23.5**: Licensed under EUPL-1.2. Its license and bundled license
  notices are copied to
  `/usr/share/licenses/eed-mistral-sandbox/third-party/eza/LICENSE.txt`.
  The corresponding source is available at
  <https://github.com/eza-community/eza/tree/v0.23.5>.
- **Starship**: Licensed under ISC. The license for the installed version is
  copied to `/usr/share/licenses/eed-mistral-sandbox/third-party/starship/LICENSE`.
- **uv**: Licensed under MIT or Apache-2.0. Both license texts for the
  version in the base image are copied to
  `/usr/share/licenses/eed-mistral-sandbox/third-party/uv/`.
- **Claude Code**: Proprietary software subject to Anthropic's applicable
  terms. See <https://code.claude.com/docs/en/legal-and-compliance>.
- **Mistral Vibe and Python packages**: License files are retained in the
  installed Python distribution metadata (`*.dist-info` directories), including
  the Mistral Vibe tool environment and the input-processing environment under
  `/opt/input-processing/.venv/`.
- **MS Office and related Python packages**: **python-docx 1.2.0**,
  **python-pptx 1.0.2**, **openpyxl 3.1.5**, **python-calamine 0.11.0** and
  **et-xmlfile 2.0.0** (MIT); **XlsxWriter 3.3.7** (BSD-2-Clause); and
  **lxml 6.2.1** (BSD-3-Clause). License files are retained in the installed
  Python distribution metadata under `/opt/input-processing/.venv/`
  (`*.dist-info/`).
- **Debian packages**: Package copyright and license notices are retained at
  `/usr/share/doc/<package>/copyright`.
- **Playwright Chromium**: Browser license and credits files are retained with
  the installed browser under `/ms-playwright/`.

## Open WebUI image

- **DuckDB**: Its license is copied to
  `/usr/share/licenses/eed-mistral-sandbox/third-party/duckdb/LICENSE`.
- **Open WebUI 0.14.3**: The upstream license is copied to
  `/usr/share/licenses/eed-mistral-sandbox/third-party/open-webui/LICENSE`.
- **uv**: Its MIT and Apache-2.0 license texts are copied to
  `/usr/share/licenses/eed-mistral-sandbox/third-party/uv/`.
- **Python packages and Debian packages**: Their distribution metadata and
  `/usr/share/doc/<package>/copyright` files retain the corresponding notices.
- **MS Office and related Python packages**: **python-docx 1.2.0**,
  **python-pptx 1.0.2**, **openpyxl 3.1.5**, **python-calamine 0.11.0** and
  **et-xmlfile 2.0.0** (MIT); **XlsxWriter 3.3.7** (BSD-2-Clause); and
  **lxml 6.2.1** (BSD-3-Clause). License files are retained in the installed
  Python distribution metadata (`*.dist-info/`).

This file is an index to notices included with the images, not a complete
software bill of materials. See the paths above and the package metadata for
the full notices of bundled dependencies.
