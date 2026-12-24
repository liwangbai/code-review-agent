"""
Pytest fixtures for unit and integration tests.
"""

from __future__ import annotations

import pytest


@pytest.fixture
def sample_diff_text() -> str:
    """A minimal unified diff for testing the diff parser."""
    return """diff --git a/src/main.py b/src/main.py
index abc123..def456 100644
--- a/src/main.py
+++ b/src/main.py
@@ -1,5 +1,6 @@
 def hello():
-    print("Hello")
+    print("Hello, World!")
+    return True

 def goodbye():
     print("Goodbye")
"""


@pytest.fixture
def multi_file_diff_text() -> str:
    """A multi-file diff for testing."""
    return """diff --git a/src/utils.py b/src/utils.py
new file mode 100644
index 0000000..1234567
--- /dev/null
+++ b/src/utils.py
@@ -0,0 +1,3 @@
+def add(a, b):
+    return a + b
+
diff --git a/src/main.py b/src/main.py
index abc123..def456 100644
--- a/src/main.py
+++ b/src/main.py
@@ -10,5 +10,5 @@ def process(data):
-    result = data.strip()
+    result = data.strip().lower()
     return result
"""
