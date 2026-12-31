import json

from apex_continuity.simulator import run_campaign_suite


if __name__ == "__main__":
    print(json.dumps(run_campaign_suite(), indent=2, sort_keys=True))
