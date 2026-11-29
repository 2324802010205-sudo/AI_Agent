"""Identify the fixed sales-format probe when a launcher explicitly invokes it."""

import json
import os

if __name__ == "__main__":
    print(json.dumps({"probe": "sales-format-v1", "pid": os.getpid()}))
