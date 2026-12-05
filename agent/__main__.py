"""Work every waiting claim, or one claim: uv run -m agent [CLAIM_ID]"""

import sys

from agent.cli import main

main(sys.argv[1:])
