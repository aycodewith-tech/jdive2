#!/usr/bin/env python3
"""OCR an image with the macOS Vision framework.  usage: ocr_img.py file.png"""
import sys
import Vision
import Quartz
from Foundation import NSURL

path = sys.argv[1]
url = NSURL.fileURLWithPath_(path)
src = Quartz.CGImageSourceCreateWithURL(url, None)
img = Quartz.CGImageSourceCreateImageAtIndex(src, 0, None)
req = Vision.VNRecognizeTextRequest.alloc().init()
req.setRecognitionLevel_(Vision.VNRequestTextRecognitionLevelAccurate)
req.setUsesLanguageCorrection_(True)
handler = Vision.VNImageRequestHandler.alloc().initWithCGImage_options_(img, None)
handler.performRequests_error_([req], None)
out = []
for obs in (req.results() or []):
    try:
        out.append(str(obs.topCandidates_(1)[0].string()))
    except Exception:
        pass
print(" | ".join(out))
