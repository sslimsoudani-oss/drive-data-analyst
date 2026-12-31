import json

from apex.demo import run_demo


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2, sort_keys=True))
