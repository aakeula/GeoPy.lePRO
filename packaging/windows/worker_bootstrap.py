"""Frozen runtime hook: dispatch workers before the desktop Qt runtime hook."""

import multiprocessing

# The spec places this after PyInstaller's multiprocessing compatibility hook.
# In the desktop parent this is a no-op; spawned workers exit through their target
# before the following Qt hook imports QtCore to register its embedded qt.conf.
multiprocessing.freeze_support()
