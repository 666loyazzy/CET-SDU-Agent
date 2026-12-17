"""Run macOS Vision in a worker process so OCR cannot interrupt essay review."""

import sys
from statistics import median


def recognize(image: bytes) -> str:
    import Vision
    import objc
    from Foundation import NSData

    lines: list[tuple[float, float, float, str]] = []
    with objc.autorelease_pool():
        request = Vision.VNRecognizeTextRequest.alloc().init()
        request.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
        # Preserve spelling in the submitted essay for the writing evaluation.
        request.setUsesLanguageCorrection_(False)
        languages, _ = request.supportedRecognitionLanguagesAndReturnError_(None)
        request.setRecognitionLanguages_([lang for lang in ("en-US", "zh-Hans") if lang in (languages or [])])
        data = NSData.dataWithBytes_length_(image, len(image))
        handler = Vision.VNImageRequestHandler.alloc().initWithData_options_(data, {})
        success, _ = handler.performRequests_error_([request], None)
        if not success:
            raise RuntimeError("Vision text recognition failed")
        for observation in request.results() or []:
            candidates = observation.topCandidates_(1)
            if candidates:
                box = observation.boundingBox()
                lines.append((1 - box.origin.y - box.size.height, box.origin.x,
                              box.size.height, str(candidates[0].string())))

    if not lines:
        return ""
    height = median(line[2] for line in lines)
    # Align fragments on the same baseline before reading across the page.
    rows: list[list[tuple[float, float, float, str]]] = []
    for line in sorted(lines):
        if not rows or line[0] - rows[-1][0][0] > height * 0.45:
            rows.append([])
        rows[-1].append(line)
    text: list[str] = []
    previous_bottom = rows[0][0][0]
    for row in rows:
        if row[0][0] - previous_bottom > height * 0.8:
            text.append("")
        text.append(" ".join(line[3] for line in sorted(row, key=lambda line: line[1])))
        previous_bottom = max(line[0] + line[2] for line in row)
    return "\n".join(text)


if __name__ == "__main__":
    sys.stdout.buffer.write(recognize(sys.stdin.buffer.read()).encode("utf-8"))
