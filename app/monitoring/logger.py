import json
import logging

log = logging.getLogger("lab")
log.setLevel(logging.INFO)
if not log.handlers:
    log.addHandler(logging.StreamHandler())


def event(**data):
    log.info(
        json.dumps(
            {
                k: v
                for k, v in data.items()
                if k
                in "id router model cache input_tokens output_tokens cost latency_ms error".split()
            }
        )
    )
