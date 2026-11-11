"""Cross-field rules per content kind.

Importing this package registers the rules with the validation engine
(``kinds`` imports ``validation``, never the reverse; amendment F-08).
"""

from processkit.core.kinds import (  # noqa: F401
    common,
    decision,
    mcpserver,
    process,
    skill,
    standard,
)
