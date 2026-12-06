"""Launch the existing loopback application with the scientific evaluator."""

from alea.evaluation.campaign import prepare
from alea.web import main

if __name__ == "__main__":
    raise SystemExit(main(prepare_campaign=prepare, default_profile="gateway"))
