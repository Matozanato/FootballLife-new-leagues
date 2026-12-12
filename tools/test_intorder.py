"""Test the native selector sorter and Ready hook without launching Football Life."""
import os

import nativetest

if os.name == "nt":
    result = nativetest.run("test_intorder.c")
    assert result.returncode == 0, result.stderr
else:
    print("SKIPPED: the selector hook harness uses Windows executable memory")
