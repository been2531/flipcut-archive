#!/usr/bin/env python3
"""upload_scheduled.py <meta.json> [--go] [--replace]

GlobeFlip episode upload step. Thin wrapper:
  1. Channel preflight via ytupload with this channel's token and
     UCnHLNv3MZ3WuPRThbD5q8gA (never Hidden Systems).
  2. Delegates to rz_youtube_upload.py so Routinizer approval, QC, and the
     private-first publish gate stay in force. Same CLI as before.
Never calls thumbnails.set.
"""
import os, sys
sys.path.insert(0, "/workspace/next6")
import gf_ytupload as gf

if __name__ == "__main__":
    sys.exit(gf.upload_scheduled_main(sys.argv[1:]))
