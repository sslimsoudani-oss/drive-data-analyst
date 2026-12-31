import json

from apex_aerospace.scenarios import run_all_scenarios


if __name__ == "__main__":
    print(json.dumps(run_all_scenarios(), indent=2, sort_keys=True))
