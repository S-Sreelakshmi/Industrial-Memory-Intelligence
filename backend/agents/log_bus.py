import time

trace_log = []
MAX_LOG = 200

def log(msg: str):
    ts = time.strftime("%H:%M:%S")
    line = f"[{ts}] {msg}"
    trace_log.append(line)
    if len(trace_log) > MAX_LOG:
        trace_log.pop(0)
    print(line)
