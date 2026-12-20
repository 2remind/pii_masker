"""배포 파일에 함께 넣는 오픈소스 고지문(THIRD_PARTY_NOTICES.txt)을 만든다.

사용법 (저장소 최상위에서, 빌드에 쓰는 파이썬으로):  python tools/make_notices.py
파이썬이나 라이브러리 버전을 바꾸면 다시 실행해 커밋한다. 설치된 패키지의 라이선스 파일을 그대로 옮긴다.
"""
import sys
from importlib import metadata
from pathlib import Path

import pymupdf
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "THIRD_PARTY_NOTICES.txt"
PACKAGES = [
    "pymupdf", "lxml", "openpyxl", "et_xmlfile", "pillow", "customtkinter", "darkdetect",
    "packaging", "typing_extensions", "tkinterdnd2", "winrt-runtime",
    "winrt-Windows.Foundation", "winrt-Windows.Foundation.Collections",
    "winrt-Windows.Globalization", "winrt-Windows.Graphics.Imaging",
    "winrt-Windows.Media.Ocr", "winrt-Windows.Storage.Streams", "pyinstaller",
]
NAMES = ("LICENSE", "LICENCE", "COPYING", "NOTICE")

MIT = """Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE."""

BSD2 = """Redistribution and use in source and binary forms, with or without modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice, this list of conditions and the following disclaimer in the documentation and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE."""

TKDND = """This software is copyrighted by:
   Georgios Petasis, Athens, Greece.
   e-mail: petasisg@yahoo.gr, petasis@iit.demokritos.gr

   Mac portions (c) 2009-2014 Kevin Walzer/WordTech Communications LLC,
   kw@codebykevin.com

The following terms apply to all files associated with the
software unless explicitly disclaimed in individual files.

The authors hereby grant permission to use, copy, modify, distribute,
and license this software and its documentation for any purpose, provided
that existing copyright notices are retained in all copies and that this
notice is included verbatim in any distributions. No written agreement,
license, or royalty fee is required for any of the authorized uses.
Modifications to this software may be copyrighted by their authors
and need not follow the licensing terms described here, provided that
the new terms are clearly indicated on the first page of each file where
they apply.

IN NO EVENT SHALL THE AUTHORS OR DISTRIBUTORS BE LIABLE TO ANY PARTY
FOR DIRECT, INDIRECT, SPECIAL, INCIDENTAL, OR CONSEQUENTIAL DAMAGES
ARISING OUT OF THE USE OF THIS SOFTWARE, ITS DOCUMENTATION, OR ANY
DERIVATIVES THEREOF, EVEN IF THE AUTHORS HAVE BEEN ADVISED OF THE
POSSIBILITY OF SUCH DAMAGE.

THE AUTHORS AND DISTRIBUTORS SPECIFICALLY DISCLAIM ANY WARRANTIES,
INCLUDING, BUT NOT LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE, AND NON-INFRINGEMENT.  THIS SOFTWARE
IS PROVIDED ON AN "AS IS" BASIS, AND THE AUTHORS AND DISTRIBUTORS HAVE
NO OBLIGATION TO PROVIDE MAINTENANCE, SUPPORT, UPDATES, ENHANCEMENTS, OR
MODIFICATIONS.

GOVERNMENT USE: If you are acquiring this software on behalf of the
U.S. government, the Government shall have only "Restricted Rights"
in the software and related documentation as defined in the Federal
Acquisition Regulations (FARs) in Clause 52.227.19 (c) (2).  If you
are acquiring the software on behalf of the Department of Defense, the
software shall be classified as "Commercial Computer Software" and the
Government shall have only "Restricted Rights" as defined in Clause
252.227-7013 (c) (1) of DFARs.  Notwithstanding the foregoing, the
authors grant the U.S. Government and others acting in its behalf
permission to use and distribute the software in accordance with the
terms specified in this license."""


ZLIB = """Copyright (C) 1995-2024 Jean-loup Gailly and Mark Adler

This software is provided 'as-is', without any express or implied warranty. In no event will the authors be held liable for any damages arising from the use of this software.

Permission is granted to anyone to use this software for any purpose, including commercial applications, and to alter it and redistribute it freely, subject to the following restrictions:

1. The origin of this software must not be misrepresented; you must not claim that you wrote the original software. If you use this software in a product, an acknowledgment in the product documentation would be appreciated but is not required.
2. Altered source versions must be plainly marked as such, and must not be misrepresented as being the original software.
3. This notice may not be removed or altered from any source distribution."""


def read(path):
    raw = Path(path).read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    return text.replace("\r\n", "\n").strip()


def package_texts(name):
    dist = metadata.distribution(name)
    texts = [read(dist.locate_file(f)) for f in dist.files or []
             if f.parts[0].endswith(".dist-info") and f.suffix != ".py"
             and ("licenses" in f.parts or any(f.name.upper().startswith(n) for n in NAMES))]
    if not texts:
        sys.exit(f"{name}: 라이선스 파일을 찾지 못했습니다.")
    return f"{dist.metadata['Name']} {dist.version}", texts


def mit(copyright_line):
    return copyright_line + "\n\n" + MIT


def sections():
    base = Path(sys.base_prefix)
    result = [package_texts(name) for name in PACKAGES]
    mupdf = pymupdf.mupdf_version
    result.append((
        f"MuPDF {mupdf} - AGPL-3.0 (Artifex Software, Inc.)",
        ["MuPDF는 AGPL-3.0 으로 사용합니다(LICENSE 파일). 소스와, 함께 들어 있는 제3자 라이브러리\n"
         "(FreeType, HarfBuzz, jbig2dec, OpenJPEG, libjpeg, zlib, Little CMS, MuJS, Gumbo, Brotli,\n"
         "Tesseract, Leptonica, Noto 글꼴 등)의 라이선스는 아래에서 볼 수 있습니다.\n"
         f"https://github.com/ArtifexSoftware/mupdf/tree/{mupdf}\n"
         "This software is based in part on the work of the Independent JPEG Group.\n"
         "Portions of this software are copyright The FreeType Project (www.freetype.org). "
         "All rights reserved."]))
    xml = ".".join(map(str, etree.LIBXML_VERSION))
    xslt = ".".join(map(str, etree.LIBXSLT_VERSION))
    result += [
        (f"libxml2 {xml} (lxml에 포함)",
         [mit("Copyright (C) 1998-2012 Daniel Veillard. All Rights Reserved.")]),
        (f"libxslt {xslt} (lxml에 포함)",
         [mit("Copyright (C) 2001-2002 Daniel Veillard. All Rights Reserved.\n"
              "Copyright (C) 2001-2002 Thomas Broyer, Charlie Bozeman and Daniel Veillard.")]),
        (f"Python {sys.version.split()[0]} (bzip2, libffi, Zstandard, Microsoft runtime 고지 포함)",
         [read(base / "LICENSE.txt")]),
        ("iconv (lxml에 포함, GNU LGPL 2.1)", [read(ROOT / "tools" / "licenses" / "LGPL-2.1.txt")]),
        ("Leptonica (MuPDF에 포함)",
         ["Copyright (C) 2001-2020 Leptonica. All rights reserved.\n\n" + BSD2]),
        ("Noto 글꼴 (MuPDF에 포함, SIL Open Font License 1.1)",
         ["Copyright 2022 The Noto Project Authors (https://github.com/notofonts)",
          read(ROOT / "tools" / "licenses" / "OFL-1.1.txt")]),
        ("Tcl/Tk", [read(next((base / "tcl").glob("tk8*/license.terms")))]),
        ("tkdnd (tkinterdnd2에 포함)", [TKDND]),
        ("zlib (zlib-ng)", [ZLIB]),
        ("Expat", [mit("Copyright (c) 1998-2000 Thai Open Source Software Center Ltd and Clark Cooper\n"
                       "Copyright (c) 2001-2025 Expat maintainers")]),
        ("libmpdec", ["Copyright (c) 2008-2024 Stefan Krah. All rights reserved.\n\n" + BSD2]),
        ("OpenSSL 3, CustomTkinter에 포함된 Roboto 글꼴 (Apache License 2.0)",
         [t for t in package_texts("packaging")[1] if "Apache License" in t[:200]]),
    ]
    return result


def main():
    head = ("개인정보 비식별화 도우미에 함께 들어 있는 오픈소스 소프트웨어의 고지입니다.\n"
            "개인정보 비식별화 도우미 자체는 GNU AGPL-3.0 으로 배포합니다(LICENSE 파일).\n"
            "Third-party software notices.\n")
    body = [f"{'=' * 78}\n{title}\n{'=' * 78}\n\n" + "\n\n".join(texts)
            for title, texts in sections()]
    OUT.write_text(head + "\n" + "\n\n".join(body) + "\n", encoding="utf-8", newline="\n")
    print(f"완료: {OUT} ({len(body)}개 항목)")


if __name__ == "__main__":
    main()
