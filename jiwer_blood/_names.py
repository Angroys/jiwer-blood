"""Class and function names as users see them."""
import sys
from importlib.util import spec_from_file_location

# When `import jiwer` gives this package, its classes say they are from jiwer, so that pickles, printed types
# and the original library agree. Otherwise they say jiwer_blood.
_replaces = any(type(finder).__module__ == "_jiwer_blood_dropin" for finder in sys.meta_path)


def settle(module):
    name = module["__name__"]
    if _replaces and name.startswith("jiwer_blood"):
        for value in list(module.values()):
            if getattr(value, "__module__", None) == name and hasattr(value, "__qualname__"):
                value.__module__ = "jiwer" + name[len("jiwer_blood"):]


def runnable(module):
    """Lets `python -m jiwer.cli` find the module under that name."""
    name = module["__name__"]
    if _replaces and name.startswith("jiwer_blood"):
        module["__spec__"] = spec_from_file_location("jiwer" + name[len("jiwer_blood"):], module["__file__"])
