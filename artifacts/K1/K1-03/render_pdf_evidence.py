"""Render a source-checked PDF rectangle using the isolated K1 native environment."""
import math
import sys

import pymupdf


def main():
    page_no = int(sys.argv[1])
    width, height, *bbox = map(float, sys.argv[2:])
    with pymupdf.open(stream=sys.stdin.buffer.read(), filetype="pdf") as document:
        page = document[page_no - 1]
        if page.rotation or not (math.isclose(width, page.rect.width, abs_tol=0.01)
                                 and math.isclose(height, page.rect.height, abs_tol=0.01)):
            raise ValueError("source page and Docling coordinate system do not align")
        clip = pymupdf.Rect(bbox) & page.rect
        if clip.is_empty:
            raise ValueError("empty figure crop")
        sys.stdout.buffer.write(page.get_pixmap(clip=clip, dpi=144, alpha=False).tobytes("png"))


if __name__ == "__main__":
    main()
