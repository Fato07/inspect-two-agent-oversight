import os

# The tests only use the scripted models, so the unsandboxed local fallback is safe here.
os.environ.setdefault("OVERSIGHT_ALLOW_UNSAFE_LOCAL", "1")
